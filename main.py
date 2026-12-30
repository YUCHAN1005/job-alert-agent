"""사람인 신입·인턴 공고를 모아 GitHub 프로필과 매칭하고 Notion DB에 올린다.

환경변수
    SARAMIN_ACCESS_KEY  사람인 오픈 API 키 (필수)
    NOTION_TOKEN        Notion 내부 통합 토큰 (DRY_RUN이 아니면 필수)
    DRY_RUN=1           Notion에 쓰지 않고 결과만 출력
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import config

KST = dt.timezone(dt.timedelta(hours=9))
SARAMIN_URL = "https://oapi.saramin.co.kr/job-search"
NOTION_API = "https://api.notion.com/v1"
NOTION_VERSION = "2025-09-03"


# ---------- 공통 ----------
def http_json(url, method="GET", headers=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"{method} {url.split('?')[0]} -> {e.code}: {e.read().decode('utf-8', 'ignore')[:300]}")


# ---------- 매칭 ----------
def load_profile():
    with open(os.path.join(os.path.dirname(__file__), "profile.json"), encoding="utf-8") as f:
        return json.load(f)["skills"]


def term_regex(term):
    # 영문 짧은 단어(ROS, AI 등)는 단어 경계로, 한글은 부분 일치로
    if re.fullmatch(r"[A-Za-z0-9+/ #.]+", term):
        return re.compile(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", re.I)
    return re.compile(re.escape(term))


PATTERNS = {name: [term_regex(t) for t in s["posting"]] for name, s in config.SKILLS.items()}


def score_job(text, profile):
    """공고 텍스트에서 맞는 스킬과 0~100 점수를 돌려준다."""
    matched = [name for name, pats in PATTERNS.items() if any(p.search(text) for p in pats)]
    if not any(config.SKILLS[m]["core"] for m in matched):
        return 0, matched
    got = sum(profile.get(m, {}).get("weight", 0.5) for m in matched)
    # 가중치 상위 4개 스킬을 다 맞추면 100점
    best = sum(sorted((v["weight"] for v in profile.values()), reverse=True)[:4]) or 1
    return min(100, round(100 * got / best)), matched


# ---------- 사람인 ----------
def fetch_saramin(keyword, key):
    since = int((dt.datetime.now(KST) - dt.timedelta(days=config.PUBLISHED_WITHIN_DAYS)).timestamp())
    params = {
        "access-key": key,
        "keywords": keyword,
        "published_min": since,
        "count": 110,
        "sort": "pd",
        "fields": "expiration-date",
    }
    data = http_json(SARAMIN_URL + "?" + urllib.parse.urlencode(params), headers={"Accept": "application/json"})
    if "jobs" not in data:
        raise RuntimeError(f"사람인 오류 ({keyword}): {data}")
    return data["jobs"].get("job", []) or []


def codes(obj):
    return {c.strip() for c in str((obj or {}).get("code", "")).split(",") if c.strip()}


def normalize(job):
    pos = job.get("position", {})
    job_types = codes(pos.get("job-type"))
    exp = pos.get("experience-level", {}) or {}
    is_intern = bool(job_types & config.INTERN_JOB_TYPES)
    is_new = str(exp.get("code", "")) in config.EXPERIENCE_CODES
    if not (is_intern or is_new) or str(job.get("active", "1")) != "1":
        return None
    exp_ts = job.get("expiration-timestamp")
    close = (job.get("close-type") or {}).get("code")
    deadline = None
    if exp_ts and str(close) == "1":
        deadline = dt.datetime.fromtimestamp(int(exp_ts), KST).date().isoformat()
    text = " ".join([
        pos.get("title", ""),
        job.get("keyword", "") or "",
        (pos.get("job-code") or {}).get("name", "") or "",
        (pos.get("job-mid-code") or {}).get("name", "") or "",
        (pos.get("industry") or {}).get("name", "") or "",
    ])
    return {
        "id": str(job["id"]),
        "title": pos.get("title", "(제목 없음)"),
        "company": ((job.get("company") or {}).get("detail") or {}).get("name", ""),
        "url": job.get("url"),
        "kind": "인턴" if is_intern else "신입",
        "experience": exp.get("name", ""),
        "location": ((pos.get("location") or {}).get("name", "") or "").replace("&gt;", ">"),
        "deadline": deadline,
        "close_name": (job.get("close-type") or {}).get("name", ""),
        "text": text,
    }


# ---------- Notion ----------
def notion_headers():
    return {
        "Authorization": f"Bearer {os.environ['NOTION_TOKEN']}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def existing_ids():
    """최근 120일 동안 넣은 공고ID 목록 (중복 방지)."""
    since = (dt.date.today() - dt.timedelta(days=120)).isoformat()
    ids, cursor = set(), None
    while True:
        body = {"page_size": 100, "filter": {"property": "수집일", "date": {"on_or_after": since}}}
        if cursor:
            body["start_cursor"] = cursor
        res = http_json(f"{NOTION_API}/data_sources/{config.NOTION_DATA_SOURCE_ID}/query", "POST", notion_headers(), body)
        for page in res["results"]:
            rt = page["properties"].get("공고ID", {}).get("rich_text", [])
            if rt:
                ids.add(rt[0]["plain_text"])
        if not res.get("has_more"):
            return ids
        cursor = res["next_cursor"]


def rich(text):
    return {"rich_text": [{"text": {"content": (text or "")[:1900]}}]}


def add_to_notion(job):
    props = {
        "공고명": {"title": [{"text": {"content": job["title"][:1900]}}]},
        "회사": rich(job["company"]),
        "매칭점수": {"number": job["score"]},
        "매칭키워드": {"multi_select": [{"name": m} for m in job["matched"]]},
        "고용형태": {"select": {"name": job["kind"]}},
        "경력": rich(job["experience"]),
        "지역": rich(job["location"]),
        "링크": {"url": job["url"]},
        "공고ID": rich(job["id"]),
        "수집일": {"date": {"start": dt.datetime.now(KST).date().isoformat()}},
    }
    if job["deadline"]:
        props["마감일"] = {"date": {"start": job["deadline"]}}
    body = {"parent": {"type": "data_source_id", "data_source_id": config.NOTION_DATA_SOURCE_ID}, "properties": props}
    return http_json(f"{NOTION_API}/pages", "POST", notion_headers(), body)


def check_notion():
    """Notion 연결만 점검: DB 읽기 → 테스트 행 추가 → 바로 휴지통으로."""
    if not os.environ.get("NOTION_TOKEN"):
        sys.exit("NOTION_TOKEN 환경변수가 없습니다.")
    ids = existing_ids()
    print(f"[1/3] DB 읽기 성공 (기존 공고 {len(ids)}건)")
    page = add_to_notion({
        "id": "TEST", "title": "[연결 테스트] 곧 삭제됩니다", "company": "job-alert-agent", "url": "https://github.com",
        "kind": "신입", "experience": "신입", "location": "", "deadline": None, "score": 0, "matched": ["ROS"],
    })
    print("[2/3] 테스트 행 추가 성공")
    http_json(f"{NOTION_API}/pages/{page['id']}", "PATCH", notion_headers(), {"in_trash": True})
    print("[3/3] 테스트 행 휴지통 이동 성공 → Notion 연결 정상")


# ---------- 실행 ----------
def main():
    if os.environ.get("CHECK_NOTION") == "1":
        return check_notion()
    key = os.environ.get("SARAMIN_ACCESS_KEY")
    if not key:
        sys.exit("SARAMIN_ACCESS_KEY 환경변수가 없습니다.")
    dry = os.environ.get("DRY_RUN") == "1"
    profile = load_profile()

    # 프로필 가중치가 높은 스킬 순으로 검색
    searches = sorted(
        ((n, s["search"]) for n, s in config.SKILLS.items() if s["search"] and n in profile),
        key=lambda x: -profile[x[0]]["weight"],
    )

    jobs = {}
    for name, kw in searches:
        try:
            raw = fetch_saramin(kw, key)
        except RuntimeError as e:
            print(f"[경고] {e}")
            continue
        kept = 0
        for j in raw:
            n = normalize(j)
            if not n or n["id"] in jobs:
                continue
            n["score"], n["matched"] = score_job(n["text"], profile)
            if n["score"] >= config.MIN_SCORE:
                jobs[n["id"]] = n
                kept += 1
        print(f"'{kw}': {len(raw)}건 중 {kept}건 통과")

    seen = set() if dry else existing_ids()
    new = sorted((j for j in jobs.values() if j["id"] not in seen), key=lambda j: -j["score"])
    print(f"\n새 공고 {len(new)}건 (이미 있는 {len(jobs) - len(new)}건 제외)")
    for j in new:
        print(f"  [{j['score']:3d}] {j['company']} - {j['title']} ({j['kind']}, {', '.join(j['matched'])})")
        if not dry:
            add_to_notion(j)


if __name__ == "__main__":
    main()
