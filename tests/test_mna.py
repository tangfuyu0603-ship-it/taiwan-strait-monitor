import unittest
from datetime import datetime

from strait.collect import tls_context
from strait.mna import FEED, SOURCE, collect_mna
from strait.parse import TAIPEI, Report
from strait.store import Store

# 句型取自軍聞社實際消息
DAILY = ("國防部今日表示，至上午6時止，偵獲共機7架次（逾越中線進入西南空域計7架次）、"
         "共艦8艘及公務船5艘，持續在臺海周邊活動。")
PARTIAL = "國防部今日表示，自中午12時15分起，陸續偵獲中共軍機22架次出海；其中18架次逾越中線。"


def feed(*texts):
    items = "".join(
        f"<item><title>中共解放軍臺海周邊活動</title><link>https://mna.mnd.gov.tw/news/{i}</link>"
        f"<description>{text}</description><pubDate>Fri, 25 Dec 2026 09:40:00 +0800</pubDate></item>"
        for i, text in enumerate(texts))
    return f"<rss><channel>{items}</channel></rss>".encode()


class MilitaryNewsTest(unittest.TestCase):
    def test_full_day_report_is_stored_and_partial_day_is_not(self):
        store = Store(":memory:")
        collect_mna(store, lambda url, data=None: feed(DAILY, PARTIAL))
        rows = store.daily()
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["aircraft"], rows[0]["crossed"], rows[0]["navy"], rows[0]["official"]),
                         (7, 7, 8, 5))
        self.assertEqual((store.health()[0]["items"], store.health()[0]["matched"]), (2, 1))

    def test_failure_is_recorded(self):
        store = Store(":memory:")

        def down(url, data=None):
            raise OSError("down")

        collect_mna(store, down)
        self.assertIn("down", store.health()[0]["error"])

    def test_official_figure_wins_over_media_and_difference_is_flagged(self):
        store = Store(":memory:")
        published = datetime(2026, 12, 25, 10, tzinfo=TAIPEI)
        store.add(SOURCE, "https://o", "t", published, Report(published.date(), 7, 7, 8, 5))
        for n in range(2):
            store.add("媒體", f"https://m{n}", "t", published.replace(hour=12),
                      Report(published.date(), 9, 7, 8, 5))
        row = store.daily()[0]
        self.assertEqual(row["aircraft"], 7)
        self.assertEqual(row["conflicts"], ["aircraft"])
        self.assertTrue(row["official_source"])

    def test_certificate_is_still_verified(self):
        context = tls_context(FEED)
        self.assertTrue(context.check_hostname)

    def misses(self, *texts):
        store = Store(":memory:")
        collect_mna(store, lambda url, data=None: feed(*texts))
        return [(m["day"], m["fields"], m["unparsed"]) for m in store.misses("2026-12-01")]

    def test_announcement_without_aircraft_figure_is_noted(self):
        self.assertEqual(self.misses("至上午6時止，偵獲共艦5艘及公務船1艘。"),
                         [("2026-12-25", "aircraft", 0)])

    def test_figure_in_the_text_that_was_not_picked_up_is_marked_as_ours(self):
        self.assertEqual(self.misses("至上午6時止，偵獲共艦5艘，中共軍機在西南空域活動。"),
                         [("2026-12-25", "aircraft", 1)])
        self.assertEqual(self.misses("今日清晨偵獲俄羅斯軍機2架次。"), [("2026-12-25", "aircraft,navy", 1)])

    def test_note_goes_away_once_the_day_is_complete(self):
        store = Store(":memory:")
        collect_mna(store, lambda url, data=None: feed("至上午6時止，偵獲共艦5艘。"))
        collect_mna(store, lambda url, data=None: feed(DAILY, PARTIAL))
        self.assertEqual(store.misses("2026-12-01"), [])


if __name__ == "__main__":
    unittest.main()
