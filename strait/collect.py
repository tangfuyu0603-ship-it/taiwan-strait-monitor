"""抓取新聞 RSS。抓回來的文字一律只當資料，只取數字、標題與連結。"""
import html
import re
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from .parse import TAIPEI, parse_report

FEEDS = {
    "中央社 政治": "https://feeds.feedburner.com/rsscna/politics",
    "中央社 兩岸": "https://feeds.feedburner.com/rsscna/mainland",
    "中央社 英文": "https://feeds.feedburner.com/rsscna/engnews",
    "自由時報 政治": "https://news.ltn.com.tw/rss/politics.xml",
    "自由時報 即時": "https://news.ltn.com.tw/rss/all.xml",
}
MAX_BYTES = 5_000_000
# Open Waters 要求寫明程式名稱、版本與聯絡網址，2027-02-01 起會拒絕沒寫的請求。
USER_AGENT = "taiwan-strait-monitor/0.3.0 (https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor)"


def tls_context(url):
    context = ssl.create_default_context()
    if urllib.parse.urlsplit(url).hostname in ("www.cga.gov.tw", "mna.mnd.gov.tw"):
        # 這兩個政府網站的憑證缺少 Subject Key Identifier，只放寬 Python 3.13 起的格式檢查；
        # 憑證鏈與主機名稱照常驗證。
        context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return context


def fetch(url, data=None, token=None):
    request = urllib.request.Request(url, data=data,
                                     headers={"User-Agent": USER_AGENT})
    if token:
        # 轉址時不帶出去，金鑰只送到指定的主機
        request.add_unredirected_header("Authorization", f"Bearer {token}")
        if data is not None:
            request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=30, context=tls_context(url)) as response:
        return response.read(MAX_BYTES)


def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text or ""))).strip()


def _parse(raw):
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        # 有些來源的摘要會切在中文字中間，一則壞掉不該丟掉整份。
        text = raw.decode("utf-8", "replace")
        return ET.fromstring(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text).encode("utf-8"))


def read_feed(raw):
    # RSS 不需要 DTD；拒收可避免實體展開攻擊。
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("RSS 含 DTD，拒絕解析")
    items = []
    for item in _parse(raw).iter("item"):
        published = parsedate_to_datetime(item.findtext("pubDate", "").strip())
        if published.tzinfo is None:
            published = published.replace(tzinfo=TAIPEI)
        items.append((_clean(item.findtext("title")), item.findtext("link", "").strip(),
                      _clean(item.findtext("description")), published))
    return items


def collect(store, feeds=FEEDS, fetch=fetch):
    for name, url in feeds.items():
        try:
            items = read_feed(fetch(url))
            matched = 0
            for title, link, description, published in items:
                report = parse_report(f"{title}。{description}", published)
                if report:
                    store.add(name, link, title, published, report)
                    matched += 1
            store.record_health(name, items=len(items), matched=matched)
        except Exception as error:  # 單一來源失敗不可讓其他來源停掉
            store.record_health(name, error=f"{type(error).__name__}: {error}")
