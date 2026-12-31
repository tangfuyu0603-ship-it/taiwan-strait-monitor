"""飛機（ADS-B）與船舶（AIS）公開訊號。

界線：盡量排除我國軍隊的位置。過濾在寫入資料庫「之前」做，而且寧可多丟：
只要無法確定是民用目標或可辨識的外國軍方／公務目標，就不存。
位置屬於「觀測」（目標自己廣播）；分類依旗籍、類型、船名判斷，屬於「推測」。
"""
import json
import re
from datetime import datetime, timedelta, timezone

LOL = "https://api.adsb.lol/v2/point/24/120.5/250"
FI = "https://opendata.adsb.fi/api/v2/lat/24/lon/120.5/dist/250"
AIS = "https://ais.openwaters.io/v1/vessels?bbox=20,116,28,124"

CIVIL = frozenset({"民用航空", "漁船", "貨輪", "油輪", "客船", "其他船舶"})

_TAIWAN_BLOCK = range(0x899000, 0x89A000)
_FOREIGN_MILITARY = (
    ("美國軍機", 0xA00000, 0xAFFFFF), ("日本軍機", 0x840000, 0x87FFFF),
    ("中國軍機", 0x780000, 0x7BFFFF), ("南韓軍機", 0x718000, 0x71FFFF),
    ("菲律賓軍機", 0x758000, 0x75FFFF), ("澳洲軍機", 0x7C0000, 0x7FFFFF),
    ("加拿大軍機", 0xC00000, 0xC3FFFF), ("英國軍機", 0x400000, 0x43FFFF),
    ("法國軍機", 0x380000, 0x3BFFFF),
)
_CHINA_MID = {"412", "413", "414"}
# 軍艦／公務船只收這些旗籍（中、日、美、菲、韓、澳、英、法、加）
_FOREIGN_MID = _CHINA_MID | {"431", "432", "338", "366", "367", "368", "369", "548",
                             "440", "441", "503", "232", "233", "234", "235", "226", "227", "228", "316"}
_OWN_NAME = re.compile(r"COAST ?GUARD|NAVY|\bROCS?\b|\bCG[- ]?\d|PATROL|巡|海軍|艦")
_CHINA_GOV = re.compile(r"COAST ?GUARD|HAIJING|HAI ?XUN")
_CHINA_RESEARCH = re.compile(
    r"^(XIANG ?YANG ?HONG|SHI ?YAN|DONG ?FANG ?HONG|TAN ?SUO|KE ?XUE|HAI ?YANG ?DI ?ZHI|ZHANG ?JIAN)\b")


def classify_aircraft(a):
    """回傳類別；None 表示不可儲存。"""
    try:
        address = int(a["hex"], 16)
    except (KeyError, ValueError):  # 含 "~" 開頭的非 ICAO 位址
        return None
    registration = a.get("r", "")
    military = bool(a.get("dbFlags", 0) & 1)
    if address in _TAIWAN_BLOCK:
        civil = not military and re.fullmatch(r"B-\d{5}", registration)
        return "民用航空" if civil else None
    if military:
        return next((name for name, low, high in _FOREIGN_MILITARY if low <= address <= high), None)
    return "民用航空" if registration else None


def classify_vessel(p):
    mmsi = str(p.get("mmsi", ""))
    if not re.fullmatch(r"[2-7]\d{8}", mmsi):
        return None
    mid, kind = mmsi[:3], p.get("type") or 0
    name = str(p.get("name") or "").upper().strip()
    if mid == "416":
        civil_type = kind in (30, 31, 32, 36, 37) or 40 <= kind <= 49 or 60 <= kind <= 89
        if not civil_type or _OWN_NAME.search(name):
            return None
    elif mid in _CHINA_MID:
        if _CHINA_GOV.search(name) or kind == 55:
            return "中國海警／公務船"
        if kind == 35:
            return "中國軍艦"
        if _CHINA_RESEARCH.search(name):
            return "中國調查研究船"
    if kind in (35, 55):
        return "其他外國軍艦／公務船" if mid in _FOREIGN_MID else None
    if kind == 30:
        return "漁船"
    if 60 <= kind <= 69:
        return "客船"
    if 70 <= kind <= 79:
        return "貨輪"
    if 80 <= kind <= 89:
        return "油輪"
    return "其他船舶"


def _aircraft_rows(raw, now):
    data = json.loads(raw)
    for a in data.get("ac") or data.get("aircraft") or []:
        category = classify_aircraft(a)
        if not category or "lat" not in a or "lon" not in a or a.get("seen_pos", 0) > 120:
            continue
        seen = now - timedelta(seconds=a.get("seen_pos", 0))
        yield {"id": a["hex"], "name": str(a.get("flight") or a.get("r") or a["hex"]).strip(),
               "category": category, "lat": a["lat"], "lon": a["lon"], "speed": a.get("gs"),
               "course": a.get("track"), "seen": seen.isoformat(timespec="seconds")}


def _vessel_rows(raw, now):
    for feature in json.loads(raw)["features"]:
        p = feature["properties"]
        category = classify_vessel(p)
        if p.get("kind") != "vessel" or not category:
            continue
        seen = datetime.fromisoformat(p["seen"].replace("Z", "+00:00"))
        if now - seen > timedelta(hours=2):
            continue
        lon, lat = feature["geometry"]["coordinates"][:2]
        yield {"id": str(p["mmsi"]), "name": str(p.get("name") or p["mmsi"]).strip(),
               "category": category, "lat": lat, "lon": lon, "speed": p.get("sog"),
               "course": p.get("cog"), "seen": seen.isoformat(timespec="seconds")}


def _collect_one(store, fetch, source, url, kind, parse, now):
    try:
        rows = list(parse(fetch(url, None), now))
        store.add_positions(kind, rows, now, CIVIL, url)
        store.record_health(source, items=len(rows), matched=sum(r["category"] not in CIVIL for r in rows))
        return True
    except Exception as error:  # 單一來源失敗不可讓其他來源停掉
        store.record_health(source, error=f"{type(error).__name__}: {error}")
        return False


def collect_tracks(store, fetch, now=None):
    now = now or datetime.now(timezone.utc)
    if not _collect_one(store, fetch, "adsb.lol 航空", LOL, "air", _aircraft_rows, now):
        _collect_one(store, fetch, "adsb.fi 航空", FI, "air", _aircraft_rows, now)
    _collect_one(store, fetch, "Open Waters 船舶", AIS, "sea", _vessel_rows, now)
