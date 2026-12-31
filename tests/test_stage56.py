import json
import ssl
import unittest
from datetime import date, datetime, timedelta, timezone

from strait.analysis import anomalies, series, summary
from strait.collect import tls_context
from strait.events import collect_events, parse_japan_staff, parse_links
from strait.indicators import collect_indicators
from strait.pages import render_summary, render_timeline
from strait.store import Store

NOW = datetime(2026, 12, 25, 2, 0, tzinfo=timezone.utc)


def rss(title, link="https://e.example/1"):
    return (f"<rss><channel><item><title>{title}</title><link>{link}</link><description>d</description>"
            "<pubDate>Thu, 24 Dec 2026 09:30:00 +0800</pubDate></item></channel></rss>").encode()


class TlsTest(unittest.TestCase):
    def test_certificates_are_always_verified(self):
        for url in ("https://www.cga.gov.tw/x", "https://example.com/"):
            context = tls_context(url)
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(context.check_hostname)


class EventTest(unittest.TestCase):
    def test_japan_staff_list_skips_commented_template_and_unrelated(self):
        html = ('<!-- <a href="/js/pdf/x.pdf"><time datetime="2027-01-00">x</time><h5>中国テンプレ</h5></a> -->'
                '<a href="/js/pdf/a.pdf" target="_blank"><time datetime="2026-12-23">d</time>'
                '<span>公表</span><h5>中国軍機の動向について（Y-9）</h5></a>'
                '<a href="/js/pdf/b.pdf"><time datetime="2026-12-22">d</time><h5>砕氷艦「しらせ」</h5></a>')
        self.assertEqual(parse_japan_staff(html, NOW),
                         [("中国軍機の動向について（Y-9）", "https://www.mod.go.jp/js/pdf/a.pdf", "2026-12-23")])

    def test_homepage_links_are_filtered(self):
        html = ('<a href="http://x.example/1"><b>Eastern Theater Command drills near Taiwan</b></a>'
                '<a href="http://x.example/2">Tank engages targets downrange</a>')
        self.assertEqual([t for t, _ in parse_links(html)], ["Eastern Theater Command drills near Taiwan"])

    def test_broken_source_is_isolated_and_keywords_filter(self):
        def fetch(url, data=None):
            if "cga" in url:
                raise OSError("down")
            if "cna" in url:
                return rss("共機擾台動態") if "politics" in url else rss("股市收盤", "https://e.example/2")
            return b"<rss><channel></channel></rss>"

        store = Store(":memory:")
        collect_events(store, fetch, now=NOW)
        health = {h["name"]: h["error"] for h in store.health()}
        self.assertIn("down", health["海巡署新聞"])
        self.assertEqual([e["title"] for e in store.events()], ["共機擾台動態"])


class OldEventTest(unittest.TestCase):
    def test_archive_items_older_than_90_days_are_not_stored(self):
        def fetch(url, data=None):
            if "mod.go.jp" in url:
                return ('<a href="/a.pdf"><time datetime="2026-12-20">d</time><h5>中国軍機の動向について</h5></a>'
                        '<a href="/b.pdf"><time datetime="2024-01-05">d</time><h5>中国軍機の動向について</h5></a>').encode()
            return b"<rss><channel></channel></rss>"

        store = Store(":memory:")
        collect_events(store, fetch, now=NOW)
        self.assertEqual([e["day"] for e in store.events()], ["2026-12-20"])


class IndicatorTest(unittest.TestCase):
    def test_outage_alerts_counted_per_day_and_quiet_days_are_zero(self):
        stamp = int(datetime(2026, 12, 24, 3, tzinfo=timezone.utc).timestamp())

        def fetch(url, data=None):
            if "ioda" in url:
                return json.dumps({"data": [{"time": stamp, "level": "critical"},
                                            {"time": stamp, "level": "normal"}]}).encode()
            raise OSError("down")

        store = Store(":memory:")
        collect_indicators(store, fetch, now=NOW)
        values = store.metric("斷網警示數")
        self.assertEqual(values["2026-12-24"], 1)
        self.assertEqual(values["2026-12-23"], 0)
        self.assertIn("down", next(h["error"] for h in store.health() if "Open-Meteo" in h["name"]))


class AnomalyTest(unittest.TestCase):
    def store(self, history, today):
        store = Store(":memory:")
        end = date(2026, 12, 25)
        for i, value in enumerate(history):
            store.correct(end - timedelta(days=len(history) - i), aircraft=value)
        store.correct(end, aircraft=today)
        return store

    def result(self, store):
        return next(a for a in anomalies(series(store)) if a["metric"] == "共機架次" and a["window"] == 30)

    def test_large_deviation_is_reported_with_numbers(self):
        a = self.result(self.store([10, 12] * 10, 30))
        self.assertTrue(a["alert"])
        self.assertEqual((a["value"], a["mean"], a["days"]), (30, 11.0, 20))
        self.assertEqual(a["sigma"], 19.0)

    def test_normal_value_is_not_an_alert(self):
        self.assertFalse(self.result(self.store([10, 12] * 10, 12))["alert"])

    def test_too_little_history_says_so_instead_of_alerting(self):
        a = self.result(self.store([10] * 5, 99))
        self.assertFalse(a["alert"])
        self.assertIsNone(a["mean"])


class ReportTest(unittest.TestCase):
    def test_summary_separates_categories_and_states_missing_data(self):
        text = summary(Store(":memory:"), now=NOW)
        for heading in ("## 已確認", "## 觀測", "## 推測", "## 限制"):
            self.assertIn(heading, text)
        self.assertIn("沒有抓到", text)
        self.assertNotIn("開戰機率", text)

    def test_pages_escape_outside_text(self):
        store = Store(":memory:")
        store.add_event("甲", "javascript:alert(1)", "<script>x</script>", "報導", "2026-12-24")
        for page in (render_timeline(store, now=NOW), render_summary(store, now=NOW)):
            self.assertNotIn("<script>", page)
            self.assertNotIn("javascript:", page)


if __name__ == "__main__":
    unittest.main()
