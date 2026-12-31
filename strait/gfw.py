"""Global Fishing Watch（非商業使用，須標示 Powered by Global Fishing Watch）。

衛星雷達偵測到、但對不上 AIS 的船，以及船隻關閉訊號的事件。資料晚幾天，一天抓一次。
界線：雷達可能掃到我國軍艦，台灣本島與離島近岸的點一律丟掉；我國旗籍船隻也不收。
"""
import json
import math
from datetime import datetime, timedelta

from .parse import TAIPEI

BASE = "https://gateway.api.globalfishingwatch.org/v3/"
NAME = "Global Fishing Watch"
REGION = {"type": "Polygon", "coordinates": [[[117, 21], [123, 21], [123, 27], [117, 27], [117, 21]]]}
NEAR_KM = 45  # 約 24 浬
# 本島海岸一圈，加澎湖、金門、馬祖、東引、烏坵、蘭嶼、綠島、小琉球、彭佳嶼
_TAIWAN = (
    (25.30, 121.54), (25.15, 121.78), (25.01, 122.00), (24.60, 121.87), (24.30, 121.76),
    (23.98, 121.63), (23.50, 121.51), (23.10, 121.37), (22.75, 121.16), (22.35, 120.90),
    (21.90, 120.85), (22.10, 120.70), (22.37, 120.58), (22.62, 120.26), (23.00, 120.10),
    (23.40, 120.14), (23.75, 120.17), (24.10, 120.40), (24.45, 120.62), (24.83, 120.92),
    (25.08, 121.13), (23.57, 119.60), (23.21, 119.43), (24.45, 118.35), (26.16, 119.93),
    (26.37, 120.49), (24.99, 119.45), (22.05, 121.55), (22.66, 121.49), (22.34, 120.37),
    (25.63, 122.07),
)


def near_taiwan(lat, lon):
    for coast_lat, coast_lon in _TAIWAN:
        north = (lat - coast_lat) * 111
        east = (lon - coast_lon) * 111 * math.cos(math.radians(coast_lat))
        if math.hypot(north, east) <= NEAR_KM:
            return True
    return False


def _day(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(TAIPEI)


def _radar_rows(fetch, token, since, today):
    url = (f"{BASE}4wings/report?datasets[0]=public-global-sar-presence:latest"
           f"&date-range={since},{today}&temporal-resolution=DAILY&spatial-resolution=LOW"
           "&format=JSON&filters[0]=matched%3D%27false%27")
    body = json.loads(fetch(url, json.dumps({"geojson": REGION}).encode(), token=token))
    cells = [cell for entry in body["entries"] for found in entry.values() for cell in found or []]
    return [(c["date"], c["lat"], c["lon"], c["detections"]) for c in cells
            if not near_taiwan(c["lat"], c["lon"])]


def _gap_rows(fetch, token, since, today):
    query = {"datasets": ["public-global-gaps-events:latest"], "startDate": since,
             "endDate": today, "geometry": REGION}
    body = json.loads(fetch(f"{BASE}events?limit=200&offset=0", json.dumps(query).encode(),
                            token=token))
    rows = []
    for event in body["entries"]:
        start, end = _day(event["start"]), _day(event["end"])
        lat, lon = event["position"]["lat"], event["position"]["lon"]
        flag = event["vessel"].get("flag") or ""
        # 持續超過 30 天的多半是資料殘缺，不是真的一直關著
        if flag == "TWN" or near_taiwan(lat, lon) or end - start > timedelta(days=30):
            continue
        rows.append((event["id"], start.date().isoformat(), end.date().isoformat(), lat, lon,
                     event["vessel"].get("name") or "未知", flag))
    return rows


def collect_gfw(store, fetch, token, now=None):
    if not token:
        return
    now = now or datetime.now(TAIPEI)
    today = now.astimezone(TAIPEI).date()
    last = next((h["last_success"] for h in store.health() if h["name"] == NAME), None)
    if last and datetime.fromisoformat(last).astimezone(TAIPEI).date() >= today:
        return
    try:
        since = (today - timedelta(days=30)).isoformat()
        radar = _radar_rows(fetch, token, since, today.isoformat())
        gaps = _gap_rows(fetch, token, (today - timedelta(days=90)).isoformat(), today.isoformat())
        store.set_sar(since, radar)
        store.set_gaps(gaps)
        store.record_health(NAME, items=len(radar) + len(gaps), matched=len(radar) + len(gaps))
    except Exception as error:  # 單一來源失敗不可讓其他來源停掉
        store.record_health(NAME, error=f"{type(error).__name__}: {error}")
