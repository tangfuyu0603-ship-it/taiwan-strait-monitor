"""國防部軍事新聞通訊社（軍聞社）官方 RSS：最近三個月的軍聞消息，含每日臺海周邊動態。

只取數字、標題與連結，不保存或轉載內文。
"""
import re
import unicodedata

from .collect import read_feed
from .parse import TAIPEI, parse_report

FEED = "https://mna.mnd.gov.tw/K2S/RSS"
SOURCE = "國防部軍聞社"
_DAILY = re.compile("[臺台]海周邊")
# 原文出現這些字，代表很可能有數字可抓
_MENTIONS = {"aircraft": re.compile(r"共機|軍機|架次|\d\s*架"), "navy": re.compile("共艦")}


def _note_missing(store, day, found):
    """found：同一天各則公告的 (解析結果, 原文, 連結)。"""
    reports = [report for report, _, _ in found if report]
    fields = [f for f in _MENTIONS if all(getattr(r, f) is None for r in reports)]
    unparsed = not reports or any(
        _MENTIONS[f].search(unicodedata.normalize("NFKC", text)) for f in fields for _, text, _ in found)
    store.set_miss(day.isoformat(), found[0][2], fields, unparsed)


def collect_mna(store, fetch):
    try:
        items = read_feed(fetch(FEED, None))
        matched = 0
        daily = {}
        for title, link, description, published in items:
            report = parse_report(f"{title}。{description}", published)
            if report:
                store.add(SOURCE, link, title, published, report)
                matched += 1
            if _DAILY.search(title):
                day = report.day if report else published.astimezone(TAIPEI).date()
                daily.setdefault(day, []).append((report, description, link))
        for day, found in daily.items():
            _note_missing(store, day, found)
        store.record_health(SOURCE, items=len(items), matched=matched)
    except Exception as error:  # 單一來源失敗不可讓其他來源停掉
        store.record_health(SOURCE, error=f"{type(error).__name__}: {error}")
