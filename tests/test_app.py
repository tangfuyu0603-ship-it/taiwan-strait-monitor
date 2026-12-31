import unittest
from datetime import date

from strait.collect import collect, read_feed
from strait.dashboard import render
from strait.store import Store


def feed(*items):
    body = "".join(
        f"<item><title>{t}</title><link>{u}</link><description><![CDATA[{d}]]></description>"
        f"<pubDate>Thu, 24 Dec 2026 09:30:00 +0800</pubDate></item>" for t, u, d in items)
    return f"<?xml version='1.0' encoding='utf-8'?><rss><channel>{body}</channel></rss>".encode()


GOOD = feed(("共機動態", "https://a.example/1", "截至上午6時，偵獲共機23架次、共艦6艘。"))
OTHER = feed(("共機動態", "https://b.example/1", "截至上午6時，偵獲共機22架次、公務船5艘。"))


class CollectTest(unittest.TestCase):
    def test_one_broken_source_does_not_stop_the_others(self):
        def fetch(url):
            if url == "bad":
                raise OSError("boom")
            return GOOD

        store = Store(":memory:")
        collect(store, {"壞的": "bad", "好的": "good"}, fetch)
        health = {h["name"]: h for h in store.health()}
        self.assertIn("boom", health["壞的"]["error"])
        self.assertEqual(health["好的"]["error"], None)
        self.assertEqual(store.daily()[0]["aircraft"], 23)

    def test_repeat_fetch_does_not_duplicate(self):
        store = Store(":memory:")
        collect(store, {"好的": "good"}, lambda url: GOOD)
        collect(store, {"好的": "good"}, lambda url: GOOD)
        self.assertEqual(len(store.daily()[0]["links"]), 1)

    def test_disagreeing_sources_are_flagged_and_fields_merged(self):
        store = Store(":memory:")
        collect(store, {"甲": "a", "乙": "b"}, lambda url: GOOD if url == "a" else OTHER)
        row = store.daily()[0]
        self.assertEqual(row["conflicts"], ["aircraft"])
        self.assertEqual((row["navy"], row["official"]), (6, 5))

    def test_manual_correction_wins(self):
        store = Store(":memory:")
        collect(store, {"甲": "a"}, lambda url: GOOD)
        store.correct(date(2026, 12, 24), aircraft=30)
        row = store.daily()[0]
        self.assertEqual((row["aircraft"], row["navy"], row["corrected"]), (30, 6, True))

    def test_feed_with_doctype_is_refused(self):
        with self.assertRaises(ValueError):
            read_feed(b"<!DOCTYPE x [<!ENTITY a 'a'>]><rss/>")


class RenderTest(unittest.TestCase):
    def test_untrusted_text_is_escaped_and_bad_links_dropped(self):
        store = Store(":memory:")
        evil = feed(("&lt;script&gt;alert(1)&lt;/script&gt;", "javascript:alert(2)",
                     "截至上午6時，偵獲共機3架次。"))
        collect(store, {"甲": "a"}, lambda url: evil)
        page = render(store)
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("javascript:", page)

    def test_missing_day_is_reported_not_zeroed(self):
        store = Store(":memory:")
        store.correct(date(2026, 12, 22), aircraft=5)
        store.correct(date(2026, 12, 24), aircraft=7)
        self.assertIn("2026-12-23</td><td colspan=\"5\">缺資料", render(store))

    def test_empty_database_renders(self):
        self.assertIn("尚無資料", render(Store(":memory:")))


if __name__ == "__main__":
    unittest.main()
