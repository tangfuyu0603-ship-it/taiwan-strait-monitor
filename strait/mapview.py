"""產生地圖頁。公告文字放在 JSON 資料區塊，由 map.js 以純文字顯示。"""
import json
from datetime import datetime, timedelta
from pathlib import Path

from . import features
from .warnzh import describe
from .gpsjam import level
from .h3cells import CELLS
from .parse import TAIPEI
from .theme import STYLE, nav
from .tracks import CIVIL

SCRIPT = Path(__file__).with_name("map.js")

_PLANE = "M12 2l2 7 8 5v2l-8-2.500-.5 5 2.500 2v1.500L12 21l-4 1v-1.500l2.500-2-.5-5-8 2.500v-2l8-5z"
_SHIP = "M12 2l5 7v11l-5 2-5-2V9z"


def _icon(path, color):
    return (f'<svg class="sym" viewBox="0 0 24 24"><path d="{path}" fill="{color}" stroke="#fff" '
            'stroke-width="1.400"/></svg>')


def _swatch(style):
    return f'<i class="sw" style="{style}"></i>'


_WARNING_KEYS = (
    (_swatch("border:2px solid #d1495b;background:#d1495b33"), "演訓射擊警告區"),
    (_swatch("border:2px dashed #7b4fc9;background:#7b4fc933"), "火箭／太空殘骸落區"),
)
_WARNING_SOURCE = """<p><span class="tag">已確認</span> 官方公布的航行警告。出典：<a href="https://www1.kaiho.mlit.go.jp/TUHO/keiho/navarea11_en.html">海上保安庁ホームページ</a>（座標與期間由本程式解析，非原始政府圖資）。</p>
"""
_WARNING_LIMIT = "<p>航行警告只有日本發布的警告，<b>不含中國海事局大部分公告</b>；地圖上沒有不代表沒有演訓。多數公告沒寫是哪一國，不排除是我國的。期間內不一定每天每時段都在進行，請看原文。</p>"
_NO_WARNINGS = "<p>這個版本<b>沒有演訓警告區</b>；地圖上沒有不代表沒有演訓。</p>"


def _legend():
    rows = [
        (_icon(_PLANE, "#e8590c") + _icon(_SHIP, "#e8590c"), "中國軍機／軍艦、公務船"),
        (_icon(_PLANE, "#1c7ed6") + _icon(_SHIP, "#1c7ed6"), "其他外國軍機／軍艦、公務船"),
        (_icon(_PLANE, "#5b5f66"), "飛機（圖示朝向＝航向）"),
        (_icon(_SHIP, "#5b5f66"), "船舶（圖示朝向＝航向）"),
        (_swatch("border-top:3px solid #5b5f66;height:0"), "當天軌跡"),
        (_swatch("width:8px;height:8px;border-radius:50%;background:#2b8a3e"), "民用船舶（預設不顯示）"),
        (_swatch("width:8px;height:8px;border-radius:50%;background:#868e96"), "民用航空（預設不顯示）"),
        *(_WARNING_KEYS if features.WARNINGS else ()),
        (_swatch("background:#d03b3b88"), "GPS 干擾：高（超過 10%）"),
        (_swatch("background:#e0a10088"), "GPS 干擾：中（2–10%）"),
        (_swatch("background:#0ca678;border-radius:50%"), "沒報身分的船（衛星看到的）"),
        (_swatch("background:#343a40;border-radius:50%"), "突然沒訊號的船"),
    ]
    body = "".join(f'<li><span class="key">{key}</span>{text}</li>' for key, text in rows)
    return f'<details id="legend" open><summary>圖例</summary><ul>{body}</ul></details>'


_PAGE = """<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' https://unpkg.com;
 style-src 'unsafe-inline' https://unpkg.com; img-src https://tile.openstreetmap.org https://unpkg.com data:">
<title>台海公開情勢地圖</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
 integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<style>__STYLE__
html,body{height:100%}body{display:flex;flex-direction:column}
.stage{flex:1;position:relative;min-height:340px}
#map{position:absolute;inset:0}
.bar-row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:10px 20px;background:var(--card);
 border-bottom:1px solid var(--line)}
#day{width:min(460px,55vw)}
.bar-row button{font:inherit;border:1px solid var(--line);background:var(--page);color:var(--ink);
 border-radius:999px;padding:3px 14px;cursor:pointer}
#legend,#about{position:absolute;z-index:1000;background:var(--card);color:var(--ink);border:1px solid var(--line);
 border-radius:12px;padding:8px 12px;font-size:13px;box-shadow:0 4px 18px #0003}
#legend{left:12px;bottom:24px}#about{left:56px;top:12px;max-width:min(520px,70vw)}
#legend ul{list-style:none;margin:6px 0 0;padding:0}#legend li{display:flex;align-items:center;gap:8px;padding:2px 0}
.key{display:inline-flex;justify-content:center;align-items:center;width:42px;gap:2px}
.sym{width:18px;height:18px;display:block}.sw{display:inline-block;width:18px;height:12px}
.mark{background:none;border:0}.mark .sym{width:24px;height:24px}
.leaflet-popup-content pre{white-space:pre-wrap;margin:6px 0;max-height:220px;overflow:auto}
#count{padding:6px 20px;font-size:13px;color:var(--ink2)}
</style></head><body>
__NAV__
<div class="bar-row"><button id="play">▶ 回放</button> <input type="range" id="day"> <b id="label"></b>
 <label><input type="checkbox" id="all"> 顯示全部期間</label></div>
<div class="stage"><div id="map"></div>
<details id="about"><summary>資料來源與限制</summary>
__WARNING_SOURCE__<p><span class="tag">觀測</span> 飛機與船舶自己廣播的位置（<a href="https://adsb.lol">adsb.lol</a> ODbL、<a href="https://adsb.fi">adsb.fi</a>、<a href="https://openwaters.io/ais/">Open Waters AIS</a>／<a href="https://www.aishub.net">AISHub</a>）。
 <span class="tag">推測</span> 軍方／公務分類是依旗籍、類型、船名判斷。盡量排除我國軍機軍艦，無法保證完全沒有。</p>
<p><span class="tag">推測</span> GPS 干擾格點來自 <a href="https://gpsjam.org">GPSJam</a>，由飛機自報的導航精度推估，每日一份、晚一天；沒有飛機經過的地方看不出來。</p>
<p><span class="tag">推測</span> 船平常會廣播自己是誰、在哪裡。「沒報身分」是衛星看到了、卻沒收到廣播，多半是小漁船。資料晚幾天，台灣近岸不顯示。<a href="https://globalfishingwatch.org">Powered by Global Fishing Watch</a></p>
<p>軍機與軍艦常關閉訊號，<b>沒看到不代表不存在</b>；每小時取樣一次，軌跡很粗。民用圖層只顯示最近一次。<b>不可用於航行或飛航。</b></p>
__WARNING_LIMIT__
</details>
__LEGEND__
</div>
<div id="count"></div>
<script type="application/json" data-warnings="__HAS_WARNINGS__" id="data">__DATA__</script>
<script type="application/json" id="positions">__POSITIONS__</script>
<script type="application/json" id="gps">__GPS__</script>
<script type="application/json" id="gfw">__GFW__</script>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
 integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<script src="map.js"></script>
</body></html>
"""


def _day(value):
    return datetime.fromisoformat(value).astimezone(TAIPEI).date().isoformat()


def _fetched(value):
    return datetime.fromisoformat(value).astimezone(TAIPEI).strftime("%m/%d %H:%M") if value else ""


def _positions(store):
    days = {}
    rows = store.tracks()
    # 以最新一筆為基準往回 30 天，避免久未抓取時地圖整個變空。
    newest = max((datetime.fromisoformat(p["seen"]) for p in rows), default=datetime.now(TAIPEI))
    since = (newest.astimezone(TAIPEI) - timedelta(days=30)).date().isoformat()
    for p in rows:
        local = datetime.fromisoformat(p["seen"]).astimezone(TAIPEI)
        day = local.date().isoformat()
        if day < since:
            continue
        track = days.setdefault((p["type"], p["id"], day), {
            "type": p["type"], "name": p["name"], "category": p["category"], "day": day, "points": []})
        track["source"], track["fetched"] = p["source"] or "", _fetched(p["fetched_at"])
        track["points"].append([p["lat"], p["lon"], local.strftime("%H:%M")])
        track["course"] = p["course"]
    civil = [{"source": p["source"] or "", "fetched": _fetched(p["fetched_at"]), "type": p["type"], "name": p["name"], "category": p["category"], "lat": p["lat"],
              "lon": p["lon"], "time": datetime.fromisoformat(p["seen"]).astimezone(TAIPEI).strftime("%m/%d %H:%M")}
             for p in store.latest() if p["category"] in CIVIL]
    return {"tracks": list(days.values()), "latest": civil}


def _embed(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def _gps_cells(store):
    """只放有干擾的格子。"""
    cells = []
    for r in store.gps():
        found = level(r["good"], r["bad"])
        if found:
            cells.append({"day": r["day"], "level": found, "bad": r["bad"],
                          "total": r["good"] + r["bad"], "edge": CELLS[r["cell"]]})
    return cells


def _warning_items(store):
    items = []
    for w in store.warnings():
        # 沒寫取消時間的公告：只要還在清單上就視為有效，下架後停在最後看到的那天。
        end = w["end"] or (None if w["listed"] else w["last_seen"])
        items.append({
            "kind": w["kind"], "title": w["title"], "text": w["text"], "url": w["url"],
            "shapes": w["shapes"], "start": _day(w["start"]), "end": _day(end) if end else None,
            "fetched": datetime.fromisoformat(w["fetched_at"]).astimezone(TAIPEI).strftime("%m/%d %H:%M"),
            **describe(f'{w["title"]} {w["text"]}', w["shapes"]),
        })
    return items


def _gfw(store):
    return {"sar": store.sar(),
            "gaps": [{k: g[k] for k in ("start", "end", "lat", "lon", "name", "flag")}
                     for g in store.gaps()]}


def render_map(store):
    shown = features.WARNINGS
    items = _warning_items(store) if shown else []
    page = _PAGE.replace("__STYLE__", STYLE).replace("__NAV__", nav("map.html")).replace("__LEGEND__", _legend())
    page = (page.replace("__WARNING_SOURCE__", _WARNING_SOURCE if shown else "")
            .replace("__WARNING_LIMIT__", _WARNING_LIMIT if shown else _NO_WARNINGS)
            .replace("__HAS_WARNINGS__", "1" if shown else "0"))
    gps = json.dumps(_gps_cells(store), ensure_ascii=False).replace("<", "\\u003c")
    return page.replace("__GFW__", _embed(_gfw(store))).replace("__GPS__", gps).replace("__POSITIONS__", _embed(_positions(store))).replace("__DATA__", _embed(items))
