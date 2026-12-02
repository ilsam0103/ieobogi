# 이어보기

관심이 식어도 이슈가 어떻게 흘러가는지 계속 추적하는 개인용 사이트.

- `index.html` 사이트 화면
- `data.json` 이슈별 진행 기록 (Claude가 매일 아침 갱신)
- `trend.json` 네이버 검색어 트렌드 (GitHub Actions가 매일 06:10 KST 갱신)
- `scripts/fetch_trend.py` 검색량 수집 스크립트
- `.github/workflows/trend.yml` 매일 자동 실행 설정

필요한 GitHub Secrets: `NAVER_API_KEY_ID`, `NAVER_API_KEY`
