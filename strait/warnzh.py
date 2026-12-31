"""航行警告的中文說明：做什麼、在哪裡、哪一國。

公告是英文且多半只寫地點與活動。哪一國只在原文明寫某國軍隊時才填，
不從海域位置猜，猜錯比不寫更糟。
"""
import math
import re

_ACTIVITIES = (
    ("射擊", r"GUNNERY|FIRING"),
    ("轟炸", r"BOMBING"),
    ("飛彈試射", r"MISSILE"),
    ("火箭／太空殘骸落下", r"SPACE\s+DEBRIS|ROCKET"),
    ("軍事演習", r"EXERCISE|MILITARY"),
)
_COUNTRIES = (
    ("美國", r"\bU\.?S\.?\s+(?:NAVY|NAVAL|AIR\s+FORCE|MILITARY|FORCES?)\b"),
    ("中國", r"\bCHINESE\s+(?:NAVY|NAVAL|AIR\s+FORCE|MILITARY|FORCES?)\b|\bPLA\b"),
    ("日本", r"SELF[-\s]+DEFEN[CS]E\s+FORCE"),
    ("南韓", r"\b(?:ROK|KOREAN)\s+(?:NAVY|NAVAL|AIR\s+FORCE)\b"),
    ("俄羅斯", r"\bRUSSIAN\s+(?:NAVY|NAVAL|AIR\s+FORCE|MILITARY|FORCES?)\b"),
)
_PLACES = (
    ("基隆", 25.13, 121.74), ("花蓮", 23.98, 121.60), ("台東", 22.75, 121.15),
    ("鵝鑾鼻", 21.90, 120.85), ("高雄", 22.62, 120.28), ("台中", 24.27, 120.52),
    ("澎湖", 23.57, 119.57), ("廈門", 24.48, 118.09), ("香港", 22.30, 114.17),
    ("上海", 31.23, 121.47), ("舟山", 30.00, 122.20), ("海南島", 19.20, 109.70),
    ("呂宋島北端", 18.60, 120.90), ("與那國島", 24.45, 123.00), ("石垣島", 24.34, 124.16),
    ("沖繩那霸", 26.21, 127.68), ("奄美大島", 28.38, 129.50), ("鹿兒島", 31.60, 130.56),
    ("宮崎", 31.91, 131.42), ("五島列島", 32.70, 128.84), ("福岡", 33.59, 130.40),
    ("濟州島", 33.36, 126.55), ("釜山", 35.10, 129.04), ("高知", 33.56, 133.53),
)
_DIRECTIONS = ("北", "東北", "東", "東南", "南", "西南", "西", "西北")


def _place(shapes):
    points = [p for shape in shapes or [] for p in shape["points"]]
    if not points:
        return None
    lat = sum(p[0] for p in points) / len(points)
    lon = sum(p[1] for p in points) / len(points)

    def offset(place):
        _, plat, plon = place
        return (lon - plon) * 111.32 * math.cos(math.radians(plat)), (lat - plat) * 110.57

    place = min(_PLACES, key=lambda p: math.hypot(*offset(p)))
    east, north = offset(place)
    distance = math.hypot(east, north)
    if distance < 30:
        return f"{place[0]}附近"
    bearing = math.degrees(math.atan2(east, north)) % 360
    return f"{place[0]}{_DIRECTIONS[round(bearing / 45) % 8]}方約 {round(distance / 10) * 10} 公里"


def describe(text, shapes):
    text = (text or "").upper()
    return {
        "activity": "、".join(name for name, pattern in _ACTIVITIES if re.search(pattern, text)) or None,
        "place": _place(shapes),
        "country": next((name for name, pattern in _COUNTRIES if re.search(pattern, text)), None),
    }
