"""從中央社「共機」主題頁取得國防部每日動態。

中央社 RSS 只給部分新聞，常常不含這一則。只取數字、標題與連結，不保存內文。
"""
import html
import json
import re
import time
from datetime import datetime, timedelta

from .parse import TAIPEI, parse_report

TOPIC = "https://www.cna.com.tw/tag/6084/"
# 共機、共艦、聯合戰備警巡：各主題頁收錄的日期不完全相同
TOPICS = (TOPIC, "https://www.cna.com.tw/tag/22728/", "https://www.cna.com.tw/tag/59438/")
SOURCE = "中央社 國防部動態"
_ARTICLE = re.compile(r"https://www\.cna\.com\.tw/news/\w+/(\d{8})\d+\.aspx")
_TITLE = re.compile(r"共機|共艦|公務船|[台臺]海周邊|擾台|機艦")
DAYS = 90


def _listed(page):
    for block in re.findall(r"""<script type=['"]application/ld\+json['"]>(.*?)</script>""", page, re.S):
        data = json.loads(block, strict=False)
        for entry in data if isinstance(data, list) else [data]:
            if entry.get("@type") == "ItemList":
                return entry["itemListElement"]
    raise ValueError("主題頁找不到文章清單，版面可能改了")


def _meta(page, name):
    found = re.search(rf'<meta property="{name}" content="([^"]*)"', page)
    if not found:
        raise ValueError(f"文章缺少 {name}")
    return html.unescape(found.group(1))


def collect_cna(store, fetch, pause=1.0, now=None, limit=40):
    now = now or datetime.now(TAIPEI)
    oldest = (now - timedelta(days=DAYS)).strftime("%Y%m%d")
    wanted, problems = {}, []
    for topic in TOPICS:
        try:
            entries = _listed(fetch(topic, None).decode("utf-8", "replace"))
        except Exception as error:
            problems.append(f"{type(error).__name__}: {error}")
            continue
        for entry in entries:
            url, title = entry.get("url", ""), entry.get("name", "")
            match = _ARTICLE.fullmatch(url)
            if match and match.group(1) >= oldest and _TITLE.search(title) and not store.seen(url):
                wanted[url] = title
    if len(problems) == len(TOPICS):
        store.record_health(SOURCE, error=problems[0])
        return

    read = matched = failed = 0
    # 依網址裡的日期，新的先讀
    for url, title in sorted(wanted.items(), key=lambda w: w[0].rsplit("/", 1)[1], reverse=True)[:limit]:
        try:
            time.sleep(pause)
            page = fetch(url, None).decode("utf-8", "replace")
            published = datetime.fromisoformat(_meta(page, "article:published_time"))
            report = parse_report(f"{title}。{_meta(page, 'og:description')}", published)
        except Exception:  # 單篇失敗下次再試
            failed += 1
            continue
        read += 1
        if report:
            store.add(SOURCE, url, title, published, report)
            matched += 1
        store.mark_seen(url)
    store.record_health(SOURCE, error=f"{failed} 篇讀取失敗，下次重試" if failed else None,
                        items=read, matched=matched)
