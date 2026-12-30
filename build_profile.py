"""GitHub 레포를 읽어서 스킬별 가중치(profile.json)를 만든다.

비공개 레포도 읽어야 하므로 로컬에서 `gh` 로그인 상태로 실행하거나
GH_TOKEN 환경변수에 레포 읽기 권한이 있는 토큰을 넣고 실행하세요.

    python3 build_profile.py
"""
import base64
import json
import math
import os
import subprocess
import urllib.request

from config import GITHUB_USER, SKILLS

API = "https://api.github.com"


def token():
    if os.environ.get("GH_TOKEN"):
        return os.environ["GH_TOKEN"]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def gh(path, tok):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def list_repos(tok):
    repos, page = [], 1
    while True:
        # 인증된 본인이면 비공개 레포까지 포함
        path = f"/user/repos?per_page=100&page={page}&affiliation=owner" if tok else f"/users/{GITHUB_USER}/repos?per_page=100&page={page}"
        batch = gh(path, tok)
        repos += [r for r in batch if r["owner"]["login"].lower() == GITHUB_USER.lower() and not r["fork"]]
        if len(batch) < 100:
            return repos
        page += 1


def readme(full_name, tok):
    try:
        data = gh(f"/repos/{full_name}/readme", tok)
        return base64.b64decode(data["content"]).decode("utf-8", "ignore")
    except Exception:
        return ""


def main():
    tok = token()
    repos = list_repos(tok)
    counts = {name: [] for name in SKILLS}
    for r in repos:
        text = " ".join([r["name"].replace("-", " "), r.get("description") or "", " ".join(r.get("topics") or []), readme(r["full_name"], tok)]).lower()
        for name, s in SKILLS.items():
            hit = any(p in text for p in s.get("profile", [])) or (r.get("language") in s.get("langs", []))
            if hit:
                counts[name].append(r["name"])

    skills = {}
    for name, rs in counts.items():
        if rs:
            # 레포 1개=1.0, 3개≈2.0, 7개=3.0 … 많이 쓴 스킬일수록 가중치 높게
            skills[name] = {"weight": round(min(3.0, 1 + math.log2(len(rs) + 1) - 1), 2), "repo_count": len(rs)}

    out = {"user": GITHUB_USER, "repo_count": len(repos), "skills": skills}
    with open(os.path.join(os.path.dirname(__file__), "profile.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"레포 {len(repos)}개 분석")
    # 레포 이름은 profile.json에 저장하지 않고(공개 레포에 노출 방지) 터미널에만 출력
    for name, v in sorted(skills.items(), key=lambda kv: -kv[1]["weight"]):
        print(f"  {name:12s} 가중치 {v['weight']:.2f}  ({v['repo_count']}개: {', '.join(counts[name][:5])})")


if __name__ == "__main__":
    main()
