import unittest
from datetime import datetime

from strait.cna import TOPIC, TOPICS, collect_cna
from strait.parse import TAIPEI, parse_report
from strait.store import Store

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=TAIPEI)
# 以下句型取自中央社實際報導
REAL = ("國防部發布共機艦動態，統計自昨天上午6時起至今天上午6時止，偵獲6艘共艦、2艘公務船，"
        "以及2架次共機越中線侵擾北部空域，國軍運用任務機艦及岸置飛彈系統嚴密監控與應處。")


def topic(*items):
    rows = ",".join(f'{{"@type":"ListItem","position":1,"name":"{t}","url":"{u}"}}' for t, u in items)
    return ("<script type='application/ld+json'>[{\"@type\":\"ItemList\",\"itemListElement\":["
            + rows + "]}]</script>").encode()


def article(description, published="2026-12-07T09:30:00+08:00"):
    return (f'<meta property="article:published_time" content="{published}" />'
            f'<meta property="og:description" content="{description}" />').encode()


def url(day, n="0021"):
    return f"https://www.cna.com.tw/news/aipl/{day}{n}.aspx"


class CrossedOnlyWordingTest(unittest.TestCase):
    def test_counts_in_intrusion_wording_are_not_the_daily_total(self):
        # 對照軍聞社原文：這種寫法的架次只是越中線的部分，總數更多
        r = parse_report("6艘共艦2架次共機擾台。" + REAL, NOW.replace(day=7))
        self.assertEqual((r.aircraft, r.crossed, r.navy, r.official), (None, 2, 6, 2))

    def test_intrusion_without_crossing_gives_neither_total_nor_crossed(self):
        r = parse_report("國防部發布共機艦動態，統計自昨天上午6時起至今天上午6時止，偵獲7艘共艦、3艘公務船，"
                         "以及1架共機侵擾北部空域。", NOW)
        self.assertEqual((r.aircraft, r.crossed, r.navy, r.official), (None, None, 7, 3))

    def test_ship_count_is_not_taken_from_the_next_item_in_a_headline(self):
        r = parse_report("7艘共艦3艘公務船擾台。自昨天上午6時至今天上午6時，偵獲7艘共艦、3艘公務船。", NOW)
        self.assertEqual((r.navy, r.official), (7, 3))

    def test_crossing_aircraft_listed_directly_after_detection(self):
        r = parse_report("自昨天上午6時至今天上午6時，偵獲5架次共機逾越中線進入西南及東部空域，"
                         "另有6艘共艦及2艘公務船。", NOW)
        self.assertEqual((r.aircraft, r.crossed, r.navy), (5, 5, 6))

    def test_ships_only_report_leaves_aircraft_missing_not_zero(self):
        r = parse_report("自昨天上午6時至今天上午6時，偵獲5艘共艦、8艘公務船，國軍嚴密監控。", NOW)
        self.assertEqual((r.aircraft, r.navy, r.official), (None, 5, 8))

    def test_heading_phrase_for_aircraft_and_ships_is_not_an_aircraft_mention(self):
        r = parse_report("國防部發布共機艦動態，統計自昨天上午6時起至今天上午6時止，偵獲8艘共艦、9艘公務船。", NOW)
        self.assertEqual((r.aircraft, r.navy, r.official), (None, 8, 9))

    def test_mention_of_aircraft_without_a_readable_total_is_still_rejected(self):
        self.assertIsNone(parse_report("至今天上午6時，偵獲5艘共艦，另有多架共機活動。", NOW))

    def test_crossing_count_inside_a_breakdown_is_still_not_a_total(self):
        self.assertIsNone(parse_report(
            "至今天上午6時，偵獲共艦6艘，其中2架次共機越中線。", NOW))


class TopicPageTest(unittest.TestCase):
    def run_collect(self, store, pages, **kwargs):
        calls = []

        pages = {**{t: topic() for t in TOPICS}, **pages}

        def fetch(u, data=None):
            calls.append(u)
            return pages[u]

        collect_cna(store, fetch, pause=0, now=NOW, **kwargs)
        return calls

    def test_reports_listed_on_topic_page_are_stored_once(self):
        store = Store(":memory:")
        pages = {TOPIC: topic(("6艘共艦2艘公務船擾台", url("20261207")),
                              ("學者分析共機量減質變", url("20261219")),
                              ("中共軍機擾台舊聞", url("20250101"))),
                 url("20261207"): article(REAL), url("20261219"): article("沒有數字的分析")}
        first = self.run_collect(store, pages)
        self.assertEqual(store.daily()[0]["crossed"], 2)
        self.assertEqual(store.daily()[0]["day"], "2026-12-07")
        self.assertNotIn(url("20250101"), first)
        self.assertEqual(self.run_collect(store, pages), list(TOPICS))

    def test_articles_per_run_are_limited_and_the_rest_follow_later(self):
        store = Store(":memory:")
        urls = [url("20261207", f"00{i:02}") for i in range(3)]
        pages = {TOPIC: topic(*(("共艦擾台", u) for u in urls)), **{u: article(REAL) for u in urls}}
        self.assertEqual(len(self.run_collect(store, pages, limit=2)), len(TOPICS) + 2)
        self.assertEqual(len(self.run_collect(store, pages, limit=2)), len(TOPICS) + 1)

    def test_one_broken_article_does_not_stop_the_others_and_is_retried(self):
        store = Store(":memory:")
        a, b = url("20261208"), url("20261207")
        self.run_collect(store, {TOPIC: topic(("共艦擾台", a), ("共艦擾台", b)), b: article(REAL)})
        self.assertEqual(len(store.daily()), 1)
        self.assertIn("1 篇", store.health()[0]["error"])
        self.assertFalse(store.seen(a))

    def test_links_outside_the_news_site_are_never_fetched(self):
        store = Store(":memory:")
        calls = self.run_collect(store, {TOPIC: topic(("共艦擾台", "https://evil.example/202612070001.aspx"))})
        self.assertEqual(calls, list(TOPICS))

    def test_second_topic_fills_days_the_first_one_lacks(self):
        store = Store(":memory:")
        self.run_collect(store, {TOPICS[1]: topic(("共艦擾台", url("20261207"))),
                                 url("20261207"): article(REAL), TOPIC: b"<html></html>"})
        self.assertEqual(len(store.daily()), 1)

    def test_unreadable_page_is_reported(self):
        store = Store(":memory:")
        self.run_collect(store, {t: b"<html></html>" for t in TOPICS})
        self.assertTrue(store.health()[0]["error"])


if __name__ == "__main__":
    unittest.main()
