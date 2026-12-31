"""GPSJam（https://gpsjam.org）：由飛機自報的導航精度推估的每日 GPS 干擾格點。
一天一個檔，已經抓到昨天（UTC）的就不再下載。"""
import csv
import gzip
import io
from datetime import datetime, timedelta, timezone

from .h3cells import CELLS
from .parse import TAIPEI

BASE = "https://gpsjam.org/data/"


def level(good, bad):
    """GPSJam 的分級：扣掉一架不良訊號後，超過 10% 為高、2% 以上為中。"""
    total = good + bad
    if not total:
        return None
    percent = 100 * (bad - 1) / total
    return "高" if percent > 10 else "中" if percent >= 2 else None


def _rows(raw):
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return csv.DictReader(io.StringIO(raw.decode("utf-8")))


def collect_gpsjam(store, fetch, now=None):
    now = (now or datetime.now(TAIPEI)).astimezone(timezone.utc)
    yesterday = (now.date() - timedelta(days=1)).isoformat()
    have = store.gps_day()
    if have and have >= yesterday:
        return
    try:
        day = max(r["date"] for r in _rows(fetch(BASE + "manifest.csv", None)))
        datetime.strptime(day, "%Y-%m-%d")  # 要組進網址，先確認是日期
        if day != have:
            rows = [(r["hex"], int(r["count_good_aircraft"]), int(r["count_bad_aircraft"]))
                    for r in _rows(fetch(f"{BASE}{day}-h3_4.csv", None)) if r["hex"] in CELLS]
            store.set_gps(day, rows)
            levels = [level(good, bad) for _, good, bad in rows]
            store.set_metric(day, "GPS 干擾高度格數", levels.count("高"))
            store.set_metric(day, "GPS 干擾中度格數", levels.count("中"))
        store.record_health("GPSJam", items=1, matched=1)
    except Exception as error:  # 單一來源失敗不可讓其他來源停掉
        store.record_health("GPSJam", error=f"{type(error).__name__}: {error}")
