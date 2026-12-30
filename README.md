# job-alert-agent

GitHub 프로필(YUCHAN1005)을 분석해 강점 스킬을 뽑고, 사람인 **신입·인턴** 공고 중 관련도 높은 것을
하루 두 번(09:00, 18:00 KST) Notion DB "채용공고 알림 (사람인 · GitHub 매칭)"에 올립니다.

## 구성
- `build_profile.py` — 내 레포(비공개 포함)의 설명·README·언어를 읽어 스킬 가중치를 `profile.json`에 저장
- `main.py` — 사람인 API 검색 → 신입/인턴 필터 → 매칭 점수 → 중복 제외 후 Notion에 추가
- `config.py` — 검색어, 스킬 사전, 최소 점수 등 설정
- `.github/workflows/job-alert.yml` — 하루 두 번 자동 실행

## 필요한 Secret (Settings → Secrets and variables → Actions)
| 이름 | 얻는 곳 |
|---|---|
| `SARAMIN_ACCESS_KEY` | https://oapi.saramin.co.kr 에서 앱 등록 후 발급 |
| `NOTION_TOKEN` | https://www.notion.so/profile/integrations 에서 내부 통합 생성 → DB 페이지 `···` → 연결에 그 통합 추가 |

## 자주 하는 작업
- 새 프로젝트를 올린 뒤 프로필 갱신: `python3 build_profile.py` → `profile.json` 커밋
- 로컬 테스트(Notion에 안 씀): `SARAMIN_ACCESS_KEY=... DRY_RUN=1 python3 main.py`
- 너무 많이/적게 올라오면 `config.py`의 `MIN_SCORE` 조정
