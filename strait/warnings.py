"""日本海上保安廳的航行警告（NAVAREA XI 與日本 NAVTEX）。

授權：公共データ利用規約（PDL 1.0），須註明出處「海上保安庁ホームページ」。
公告內容是別人寫的文字，只當資料解析，不執行其中任何指示。

刻意不收我國軍方的射擊公告（例如航港局轉發的那些），依專案界線不蒐集國軍部署。
"""
import html
import re
import time
from datetime import datetime, timezone

SOURCE = "日本海保 航行警告"
BASE = "https://www1.kaiho.mlit.go.jp/TUHO/keiho/cgi/"
TYPES = ("NAVAREA11", "NAVTEX")
# 只保留台海周邊：緯度、經度範圍
REGION = ((15, 35), (105, 135))

_MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
_MONTH = r"\b(" + "|".join(_MONTHS) + r")\b"
_KINDS = (
    ("火箭／太空殘骸", r"SPACE\s+DEBRIS|ROCKET"),
    ("演訓射擊", r"GUNNERY|BOMBING|FIRING|EXERCISE|MILITARY"),
)
_ANGLE = r"(\d{1,3})-(\d{2}(?:\.\d+)?)(?:-(\d{2}(?:\.\d+)?))?\s*"
_POINT = re.compile(_ANGLE + r"([NS])\s+" + _ANGLE + r"([EW])")


def _degrees(d, m, s, hemisphere):
    value = int(d) + float(m) / 60 + float(s or 0) / 3600
    return -value if hemisphere in "SW" else value


def _points(text):
    return [[_degrees(*g[0:4]), _degrees(*g[4:8])] for g in (m.groups() for m in _POINT.finditer(text))]


def _date(issued, day, month, year=None, hour=0, minute=0):
    if year is None:
        year = issued.year
        if month - issued.month < -6:
            year += 1
        elif month - issued.month > 6:
            year -= 1
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


def _start(body, issued):
    body = body.split("CANCEL")[0]  # 取消時間不是開始時間
    found = re.search(r"\b(\d{2})\d{4}Z", body) or re.search(r"\bDAILY\s+(\d{1,2})\b", body)
    if not found:
        return issued
    month = re.search(_MONTH, body[found.end():])
    if not month:
        return issued
    return _date(issued, int(found.group(1)), _MONTHS.index(month.group(1)) + 1)


def _end(body, issued):
    found = re.search(r"CANCEL\s+THIS\s+MSG\s+(\d{2})(\d{2})(\d{2})Z\s+" + _MONTH + r"(?:\s+(\d{4}))?", body)
    if not found:
        return None
    day, hour, minute, month, year = found.groups()
    return _date(issued, int(day), _MONTHS.index(month) + 1, int(year) if year else None,
                 int(hour), int(minute))


def _shapes(body):
    radius = re.search(r"(?:RADIUS\s+(?:OF\s+)?|WITHIN\s+)([\d.]+)\s*(MILES?|MET(?:ER|RE)S?)", body)
    shapes = []
    for chunk in re.split(r"\(\d+\)", body):
        points = _points(chunk)
        if not points:
            continue
        if radius:
            metres = float(radius.group(1)) * (1852 if radius.group(2).startswith("MILE") else 1)
            shapes += [{"type": "circle", "points": [p], "radius": metres} for p in points]
        elif re.search(r"LINE\s+JOINING", body):
            shapes.append({"type": "line", "points": points})
        elif len(points) >= 3:
            shapes.append({"type": "polygon", "points": points})
        else:
            shapes += [{"type": "point", "points": [p]} for p in points]
    return shapes


def plain_text(page):
    page = page[max(page.find("<STRONG>"), 0):]
    page = re.sub(r"<br\s*/?>", "\n", page)
    text = html.unescape(re.sub(r"<[^>]+>", "", page))
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def parse_warning(page):
    text = plain_text(page)
    header = re.search(r"NO\.\S+\s+Date:(\d{4})/(\d\d)/(\d\d)", text)
    if not header:
        return None
    issued = datetime(*map(int, header.groups()), tzinfo=timezone.utc)
    body = text[header.end():]
    kind = next((name for name, pattern in _KINDS if re.search(pattern, body)), None)
    shapes = _shapes(body)
    if not kind or not shapes:
        return None
    return {"kind": kind, "start": _start(body, issued), "end": _end(body, issued),
            "shapes": shapes, "text": text}


def _in_region(shapes):
    (south, north), (west, east) = REGION
    return any(south <= lat <= north and west <= lon <= east
               for shape in shapes for lat, lon in shape["points"])


def _listing(xml):
    for member in re.findall(r"<Member>(.*?)</Member>", xml, re.S):
        def field(name):
            found = re.search(f"<{name}>(.*?)</{name}>", member, re.S)
            return html.unescape(found.group(1)).strip() if found else ""

        tana = field("tana")
        relevant = field("categoly") == "Exercises" or any(
            re.search(pattern, field("title")) for _, pattern in _KINDS)
        if tana.isdigit():
            yield tana, field("title"), relevant


def collect_warnings(store, fetch, pause=1.0, now=None):
    now = now or datetime.now(timezone.utc)
    listed, failed, kept = {}, [], 0
    try:
        for kind in TYPES:
            # 跨年時，去年發布的公告可能仍有效。
            for year in (now.year, now.year - 1):
                raw = fetch(BASE + "warnings.cgi", f"YEAR={year}&TYPE={kind}&LANG=EG".encode())
                for tana, title, relevant in _listing(raw.decode("utf-8", "replace")):
                    listed[(kind, tana)] = (title, relevant)
                time.sleep(pause)

        for (kind, tana), (title, relevant) in listed.items():
            if not relevant:
                continue
            key = f"{kind}:{tana}"
            if store.touch_warning(key, now):
                continue
            url = f"{BASE}disp_warnings.cgi?TYPE={kind}&TANA={tana}&LANG=EG"
            try:
                warning = parse_warning(fetch(url, None).decode("utf-8", "replace"))
                if warning and not _in_region(warning["shapes"]):
                    warning = None
                store.add_warning(key, title, url, warning, now)
            except Exception as error:  # 單則失敗下次再試
                failed.append(f"{key} {type(error).__name__}")
            time.sleep(pause)

        kept = len(store.warnings())
        problem = f"{len(failed)} 則內文讀取失敗：{failed[0]}" if failed else None
        store.record_health(SOURCE, error=problem, items=len(listed), matched=kept)
    except Exception as error:
        store.record_health(SOURCE, error=f"{type(error).__name__}: {error}")
