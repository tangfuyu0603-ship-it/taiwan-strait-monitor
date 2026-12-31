"""國防部軍事新聞通訊社（軍聞社）官方 RSS：最近三個月的軍聞消息，含每日臺海周邊動態。

只取數字、標題與連結，不保存或轉載內文。
"""
from .collect import read_feed
from .parse import parse_report

FEED = "https://mna.mnd.gov.tw/K2S/RSS"
SOURCE = "國防部軍聞社"


def collect_mna(store, fetch):
    try:
        items = read_feed(fetch(FEED, None))
        matched = 0
        for title, link, description, published in items:
            report = parse_report(f"{title}。{description}", published)
            if report:
                store.add(SOURCE, link, title, published, report)
                matched += 1
        store.record_health(SOURCE, items=len(items), matched=matched)
    except Exception as error:  # 單一來源失敗不可讓其他來源停掉
        store.record_health(SOURCE, error=f"{type(error).__name__}: {error}")
