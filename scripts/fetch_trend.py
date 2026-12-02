"""네이버 데이터랩 검색어 트렌드를 이슈별로 받아 trend.json에 저장한다.

GitHub Actions에서 매일 실행된다. 필요한 비밀값(GitHub Secrets):
  NAVER_API_KEY_ID  - NAVER API HUB에서 발급받은 키 ID
  NAVER_API_KEY     - NAVER API HUB에서 발급받은 키
선택:
  NAVER_TREND_URL   - 호출 주소 (기본값은 아래 DEFAULT_URL)
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "https://naverapihub.apigw.ntruss.com/search-trend/v1/search"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def call(url, key_id, key, body):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-NCP-APIGW-API-KEY-ID": key_id,
            "X-NCP-APIGW-API-KEY": key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    key_id = os.environ.get("NAVER_API_KEY_ID", "").strip()
    key = os.environ.get("NAVER_API_KEY", "").strip()
    url = os.environ.get("NAVER_TREND_URL", "").strip() or DEFAULT_URL
    if not key_id or not key:
        print("NAVER_API_KEY_ID / NAVER_API_KEY 비밀값이 없어 건너뜀")
        return 0

    with open(os.path.join(ROOT, "data.json"), encoding="utf-8") as f:
        data = json.load(f)
    out_path = os.path.join(ROOT, "trend.json")
    try:
        with open(out_path, encoding="utf-8") as f:
            out = json.load(f)
    except (OSError, ValueError):
        out = {"series": {}}
    out.setdefault("series", {})

    today = dt.date.today()
    end = today.isoformat()
    failed = 0
    for issue in data.get("issues", []):
        kws = issue.get("trendKeywords") or []
        if not kws:
            continue
        body = {
            "startDate": issue.get("trendStart") or (today - dt.timedelta(days=365)).isoformat(),
            "endDate": end,
            "timeUnit": "week",
            "keywordGroups": [{"groupName": issue["id"], "keywords": kws[:20]}],
        }
        try:
            res = call(url, key_id, key, body)
            rows = res["results"][0]["data"]
            pts = [[r["period"], float(r["ratio"])] for r in rows]
            peak = max((p[1] for p in pts), default=0) or 1
            # 일 단위: 1주·1개월·3개월 보기용. 전체 기간 최고치를 100으로 맞춰
            # 짧은 기간을 볼 때도 '정점 대비 지금'이 유지되게 한다.
            body_d = dict(body, timeUnit="date")
            rows_d = call(url, key_id, key, body_d)["results"][0]["data"]
            dpts = [[r["period"], float(r["ratio"])] for r in rows_d]
            dpeak = max((p[1] for p in dpts), default=0) or 1
            out["series"][issue["id"]] = {
                "keywords": kws,
                "points": [[p[0], round(p[1] / peak * 100, 1)] for p in pts],
                "daily": [[p[0], round(p[1] / dpeak * 100, 1)] for p in dpts],
            }
            print(f"{issue['id']}: 주 {len(pts)}개, 일 {len(dpts)}개")
        except urllib.error.HTTPError as e:
            failed += 1
            print(f"{issue['id']}: HTTP {e.code} {e.read().decode('utf-8', 'ignore')[:300]}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"{issue['id']}: 오류 {e}")

    out["updated"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if failed and not out["series"] else 0


if __name__ == "__main__":
    sys.exit(main())
