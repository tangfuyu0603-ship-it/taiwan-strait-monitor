"""Cloudflare Radar（CC BY-NC 4.0）：台灣網路流量與中斷事件。"""
import json
from datetime import datetime, timezone

from .parse import TAIPEI

BASE = "https://api.cloudflare.com/client/v4/radar/"
NAME = "Cloudflare Radar"
METRIC = "網路流量（相對值）"
PAGE = "https://radar.cloudflare.com/outage-center"


def collect_radar(store, fetch, token, now=None):
    if not token:
        return
    now = now or datetime.now(TAIPEI)
    try:
        url = f"{BASE}netflows/timeseries?location=TW&dateRange=90d&aggInterval=1d&format=json"
        series = json.loads(fetch(url, token=token))["result"]["serie_0"]
        # 數值是「這次查詢期間的最大值 = 100」，所以每次整段覆寫；今天還沒過完，不存
        today = now.astimezone(timezone.utc).date().isoformat()
        stored = 0
        for stamp, value in zip(series["timestamps"], series["values"]):
            if stamp[:10] < today:
                store.set_metric(stamp[:10], METRIC, round(float(value) * 100, 1))
                stored += 1
        url = f"{BASE}annotations/outages?location=TW&dateRange=90d&limit=50&format=json"
        outages = json.loads(fetch(url, token=token))["result"]["annotations"]
        for item in outages:
            start = datetime.fromisoformat(item["startDate"].replace("Z", "+00:00"))
            cause = (item.get("outage") or {}).get("outageCause") or "原因不明"
            store.add_event(NAME, f"{PAGE}?id={int(item['id'])}", f"網路中斷（原因代碼 {cause}）",
                            "網路中斷", start.astimezone(TAIPEI).date().isoformat())
        store.record_health(NAME, items=stored + len(outages), matched=stored + len(outages))
    except Exception as error:
        store.record_health(NAME, error=f"{type(error).__name__}: {error}")
