"""事件來源：官方公告、新聞、研析。只存標題、連結、日期；內容一律只當資料。"""
import html
import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

from .collect import FEEDS, read_feed
from .parse import TAIPEI

CGA = "https://www.cga.gov.tw/GipOpen/wSite/rss?ctNode=650&mp=999"
JSO = "https://www.mod.go.jp/js/press/index.html"
# GDELT DOC API：免費、不用金鑰，每 5 秒最多 1 次；引用須註明並連回
GDELT = ("https://api.gdeltproject.org/api/v2/doc/doc?query=%22Taiwan%20Strait%22"
         "&mode=artlist&maxrecords=50&format=json&timespan=3d")

_STRAIT = re.compile(
    r"共機|共艦|解放軍|中共|中國軍|陸軍艦|海警|中線|台海|臺海|軍演|海纜|滾裝|防空識別區|陸船|大陸船|越界|"
    r"Taiwan Strait|PLA\b|Chinese (military|navy|coast guard|warship|aircraft)|undersea cable", re.I)
# 新聞只看標題：導言常順帶提到「中共」，整篇其實和台海無關
_NEWS = re.compile(
    r"共機|共艦|共軍|解放軍|中共軍|中國軍|陸軍艦|海警|中線|台海|臺海|軍演|海纜|滾裝|防空識別區|陸船|大陸船|越界|"
    r"侵台|侵臺|武統|Taiwan Strait")
_PLA = re.compile(r"Taiwan|Eastern Theater", re.I)
_RESEARCH = re.compile(r"Taiwan|China|Chinese|PLA\b|East China Sea|South China Sea|Philippine Sea")
# 中共新武器消息：標題要同時有「中國的」、「哪種武器」、「下水／服役／亮相這類動作」
_ARMS = (
    re.compile(r"共軍|解放軍|中共|中國|陸|PLA|China|Chinese"),
    re.compile(r"航母|航艦|軍艦|戰艦|驅逐艦|護衛艦|兩棲|潛艦|核潛|戰機|轰|轟|無人機|預警機|運輸機|直升機|"
               r"飛彈|導彈|福建艦|[東风風]-?\d|殲-?\d|鷹擊|巨浪|長劍|\b0(?:54|55|52|75|76)|"
               r"carrier|destroyer|frigate|submarine|warship|assault ship|fighter|bomber|drone|missile", re.I),
    re.compile(r"下水|服役|入列|列裝|亮相|首飛|試飛|試射|海試|曝光|"
               r"launches|launched|commission|unveil|debut|enters? service|maiden|test[- ]fire", re.I),
)
# 台灣自己的、美國軍售的不算
_NOT_ARMS = re.compile(r"國造|軍售|對台|向台|抵台|中科院|海鯤|雄風|天弓|北韓|US Navy|U\.S\.", re.I)
# 我國軍隊的動態不收
_OWN = re.compile(r"國軍|我軍|我艦|我機|漢光")


def parse_japan_staff(page, now):
    page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    items = []
    for href, day, title in re.findall(
            r'<a href="([^"]+\.pdf)"[^>]*>\s*<time datetime="([\d-]+)".*?<h5>(.*?)</h5>', page, re.S):
        if "中国" in title or "台湾" in title or "ロシア" in title:
            items.append((title.strip(), urljoin(JSO, href), day))
    return items


def parse_links(page):
    """解放軍官網首頁沒有 RSS，只取與台灣有關的連結文字。"""
    found = {}
    for url, inner in re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', page, re.S):
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", inner))).strip()
        if _PLA.search(title):
            found.setdefault(url, title)
    return [(title, url) for url, title in found.items()]


def is_strait_news(title):
    return bool(_NEWS.search(title)) and not _OWN.search(title)


def is_arms(title):
    return (all(pattern.search(title) for pattern in _ARMS)
            and not _NOT_ARMS.search(title) and not _OWN.search(title))


def _news(raw, now):
    return [(title, link, published.astimezone(TAIPEI).date().isoformat())
            for title, link, _, published in read_feed(raw) if is_strait_news(title) or is_arms(title)]


def _rss(keywords):
    def parse(raw, now):
        return [(title, link, published.astimezone(TAIPEI).date().isoformat())
                for title, link, description, published in read_feed(raw)
                if keywords.search(f"{title} {description}") and not _OWN.search(title)]
    return parse


def parse_gdelt(raw, now):
    """查詢比對的是全文，所以標題也要和台灣有關才收。"""
    items = []
    for a in json.loads(raw.decode("utf-8", "replace")).get("articles", []):
        title, url = " ".join(a["title"].split()), a["url"]
        if not url.startswith(("https://", "http://")) or _OWN.search(title):
            continue
        if not (is_strait_news(title) or "Taiwan" in title):
            continue
        seen = datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        items.append((title, url, seen.astimezone(TAIPEI).date().isoformat()))
    return items


def _japan(raw, now):
    page = raw.decode("utf-8", "replace")
    if "<h5>" not in page:
        raise ValueError("找不到發布清單，版面可能改了")
    return parse_japan_staff(page, now)


def _homepage(raw, now):
    page = raw.decode("utf-8", "replace")
    if "<a" not in page:
        raise ValueError("找不到連結，版面可能改了")
    # 首頁沒有日期，用第一次看到的日期
    today = now.astimezone(TAIPEI).date().isoformat()
    return [(title, url, today) for title, url in parse_links(page)]


SOURCES = [
    ("海巡署新聞", CGA, "官方聲明", _rss(_STRAIT)),
    ("日本統合幕僚監部", JSO, "官方聲明", _japan),
    ("中國國防部（英文）", "http://eng.mod.gov.cn/", "官方聲明", _homepage),
    ("中國軍網（英文）", "http://eng.chinamil.com.cn/", "官方聲明", _homepage),
    ("USNI News 艦隊追蹤", "https://news.usni.org/category/fleet-tracker/feed", "研析", _rss(_RESEARCH)),
    ("CSIS AMTI", "https://amti.csis.org/feed/", "研析", _rss(_RESEARCH)),
    ("CSIS ChinaPower", "https://chinapower.csis.org/feed/", "研析", _rss(_RESEARCH)),
    ("GDELT", GDELT, "報導", parse_gdelt),
] + [(f"{name} 事件", url, "報導", _news) for name, url in FEEDS.items()]


def collect_events(store, fetch, now=None):
    now = now or datetime.now(TAIPEI)
    oldest = (now.astimezone(TAIPEI) - timedelta(days=90)).date().isoformat()
    for name, url, category, parse in SOURCES:
        try:
            # 有些清單附多年舊資料，只收最近 90 天
            items = [i for i in parse(fetch(url, None), now) if i[2] >= oldest]
            for title, link, day in items:
                store.add_event(name.removesuffix(" 事件"), link, title, category, day)
            store.record_health(name, items=len(items), matched=len(items))
        except Exception as error:  # 單一來源失敗不可讓其他來源停掉
            store.record_health(name, error=f"{type(error).__name__}: {error}")
