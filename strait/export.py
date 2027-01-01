"""給 KUNKO 讀的兩個匯出檔。摘要檔只有彙總數字、標題與連結；位置與船名只在地圖檔。"""
import json
import os
from datetime import datetime, timedelta

from .analysis import OBSERVED, anomalies, series
from .dashboard import CHARTS
from .events import is_arms
from .forces import latest_forces
from .mapview import _gfw, _gps_cells, _positions, _warning_items
from .parse import TAIPEI
from .tracks import CIVIL

VERSION = 1


def build_export(store, now=None):
    now = (now or datetime.now(TAIPEI)).astimezone(TAIPEI)
    daily_from = (now.date() - timedelta(days=89)).isoformat()
    events_from = (now.date() - timedelta(days=30)).isoformat()
    arms_from = (now.date() - timedelta(days=90)).isoformat()
    fields = [field for field, _ in CHARTS]
    daily = [{"day": r["day"], **{f: r[f] for f in fields}, "official_source": r["official_source"],
              "corrected": r["corrected"],
              "sources": [{"name": l["source"], "url": l["url"], "fetched_at": l["fetched_at"]}
                          for l in r["links"]]}
             for r in store.daily() if r["day"] >= daily_from]
    counts = store.counts_latest()
    since = now.date().isoformat()
    return {
        "version": VERSION,
        "generated_at": now.isoformat(timespec="seconds"),
        "missing": store.misses((now.date() - timedelta(days=2)).isoformat()),
        "labels": dict(CHARTS),
        "daily": daily,
        "alerts": [a for a in anomalies(series(store))
                   if a["alert"] and a["day"] >= (now.date() - timedelta(days=1)).isoformat()],
        "active_warnings": sum(1 for w in store.warnings()
                               if w["listed"] and (not w["end"] or w["end"][:10] >= since)),
        "observed": {name: counts.get(name, 0) for name in OBSERVED} if counts else None,
        "events": [{k: e[k] for k in ("day", "source", "title", "url", "category", "fetched_at")}
                   for e in store.events(events_from)],
        "arms": [{k: e[k] for k in ("day", "source", "title", "url")}
                 for e in store.events(arms_from) if is_arms(e["title"])][:40],
        "forces": latest_forces(),
        "health": [{"name": h["name"], "ok": not h["error"]} for h in store.health()],
        "limits": ["軍機與軍艦常關閉訊號，沒看到不代表不存在。",
                   "「公告沒寫」是官方公告沒提到、「缺資料」是沒抓到，都不代表零。",
                   "航行警告只含日本發布者。"],
    }


def build_map_export(store, now=None):
    """地圖用：軍方與公務目標軌跡、航行警告區域、GPS 干擾。不放民用目標與公告全文。
    船位授權不可轉給他人，讀這個檔的一方只能給本人看。"""
    now = (now or datetime.now(TAIPEI)).astimezone(TAIPEI)
    return {
        "version": VERSION,
        "generated_at": now.isoformat(timespec="seconds"),
        "tracks": [t for t in _positions(store)["tracks"] if t["category"] not in CIVIL],
        "warnings": [{k: w[k] for k in ("kind", "title", "url", "shapes", "start", "end",
                                       "activity", "place", "country", "hours")}
                     for w in _warning_items(store)],
        "gps": _gps_cells(store),
        **_gfw(store),
        "limits": ["沒看到不代表沒有，軍艦和軍機常關掉定位。",
                   "位置每小時更新一次，不是即時的。"],
    }


def _write(path, data):
    """整份寫到暫存檔再換名，讀的一方不會看到寫一半的內容。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def write_export(store, path, now=None):
    _write(path, build_export(store, now=now))


def write_map_export(store, path, now=None):
    _write(path, build_map_export(store, now=now))
