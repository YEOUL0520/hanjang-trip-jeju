"""Check one real TMAP public-transit route using the verified Jeju endpoints."""
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def read_key():
    key = os.environ.get("TMAP_APP_KEY", "").strip()
    if key:
        return key
    file = ROOT / ".env"
    if file.is_file():
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "TMAP_APP_KEY":
                return value.strip().strip('"').strip("'")
    return ""


def main():
    key = read_key()
    if not key:
        print("TMAP_APP_KEY가 필요합니다. 이 폴더의 .env 또는 환경변수에 설정하세요.")
        return 2
    points = json.loads((ROOT / "jeju-course.json").read_text(encoding="utf-8"))["points"]
    start = next(p for p in points if p["name"] == "관덕정 정류장")
    end = next(p for p in points if p["name"] == "탑동광장")
    query = {"startX": str(start["lon"]), "startY": str(start["lat"]),
             "endX": str(end["lon"]), "endY": str(end["lat"]), "count": 1, "format": "json"}
    request = Request("https://apis.openapi.sk.com/transit/routes",
                      data=json.dumps(query).encode(), method="POST",
                      headers={"Content-Type": "application/json", "Accept": "application/json", "appKey": key})
    try:
        with urlopen(request, timeout=20) as response:
            result = json.load(response)
    except HTTPError as error:
        print(f"TMAP HTTP {error.code}. 키, 상품 활성화 및 호출 한도를 확인하세요.")
        return 1
    except (URLError, TimeoutError, ValueError):
        print("TMAP 연결 또는 응답 읽기에 실패했습니다.")
        return 1
    routes = result.get("metaData", {}).get("plan", {}).get("itineraries") or []
    if not routes:
        print("관덕정 정류장 → 탑동광장 대중교통 후보를 확인할 수 없습니다.")
        return 1
    for route in routes:
        print("관덕정 정류장 → 탑동광장")
        print("총 소요시간(초)", route.get("totalTime"), "환승 횟수", route.get("transferCount"))
        for leg in route.get("legs", []):
            print(leg.get("mode", ""), leg.get("route", ""), leg.get("start", {}).get("name", ""),
                  "→", leg.get("end", {}).get("name", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
