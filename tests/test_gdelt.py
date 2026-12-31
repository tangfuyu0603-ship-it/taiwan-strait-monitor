import json
import unittest
from datetime import datetime

from strait.events import GDELT, SOURCES, parse_gdelt
from strait.parse import TAIPEI

NOW = datetime(2026, 12, 25, 14, 0, tzinfo=TAIPEI)


def body(*articles):
    return json.dumps({"articles": list(articles)}).encode("utf-8")


def article(title, url="https://example.test/a", seen="20261224T200000Z"):
    return {"title": title, "url": url, "seendate": seen, "domain": "example.test"}


class GdeltTest(unittest.TestCase):
    def test_keeps_taiwan_headlines_with_taipei_date(self):
        items = parse_gdelt(body(article("China drills near  Taiwan ,  officials say")), NOW)
        self.assertEqual(items, [("China drills near Taiwan , officials say",
                                  "https://example.test/a", "2026-12-25")])

    def test_drops_unrelated_own_forces_and_unsafe_links(self):
        items = parse_gdelt(body(article("Stock markets rally"),
                                 article("國軍漢光演習 台海"),
                                 article("Taiwan news", url="javascript:alert(1)")), NOW)
        self.assertEqual(items, [])

    def test_rate_limit_text_is_an_error(self):
        with self.assertRaises(ValueError):
            parse_gdelt(b"Please limit requests to one every 5 seconds", NOW)

    def test_is_a_report_source(self):
        self.assertIn(("GDELT", GDELT, "報導", parse_gdelt), SOURCES)


if __name__ == "__main__":
    unittest.main()
