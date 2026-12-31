import json
import unittest
from datetime import datetime, timezone

from strait.mapview import render_map
from strait.store import Store
from strait.warnings import collect_warnings, parse_warning

UTC = timezone.utc


def page(body, number="26-2274", date="2026/11/26 05"):
    text = "<br>\n".join(body.splitlines())
    return f"<html><body><STRONG>NO.{number}        Date:{date} UTC</STRONG><br>\n<br>{text}<br></body></html>"


GUNNERY = """TAIWAN, EASTWARD.
GUNNERY. 2300Z TO 0900Z COMMENCING DAILY
30 NOV TO 03, 06 TO 10, 13 TO 17, 20 TO
23 AND 27 TO 30 DEC. AREA BOUNDED BY
23-43N 122-05E 23-43N 122-38E
23-20N 122-38E 23-00N 122-05E.
CANCEL THIS MSG 311000Z DEC."""

DEBRIS = """OKINAWA SHIMA EASTWARD.
SPACE DEBRIS. 270000Z TO 270600Z DEC.
AREAS BOUNDED BY
(1)27-15.05N 131-07.27E
   27-47.25N 131-39.75E
   26-49.20N 132-51.40E.
(2)26-55.72N 131-33.25E
   27-27.82N 132-05.77E
   26-29.50N 133-16.97E.
CANCEL THIS MSG 270700Z DEC."""


class ParseWarningTest(unittest.TestCase):
    def test_reads_area_period_and_kind(self):
        w = parse_warning(page(GUNNERY))
        self.assertEqual(w["kind"], "演訓射擊")
        self.assertEqual(w["start"], datetime(2026, 11, 30, tzinfo=UTC))
        self.assertEqual(w["end"], datetime(2026, 12, 31, 10, tzinfo=UTC))
        [shape] = w["shapes"]
        self.assertEqual(shape["type"], "polygon")
        self.assertEqual(len(shape["points"]), 4)
        self.assertAlmostEqual(shape["points"][0][0], 23 + 43 / 60, places=4)
        self.assertAlmostEqual(shape["points"][0][1], 122 + 5 / 60, places=4)

    def test_numbered_areas_stay_separate_and_decimal_minutes_work(self):
        w = parse_warning(page(DEBRIS, "26-2475", "2026/12/24 13"))
        self.assertEqual(w["kind"], "火箭／太空殘骸")
        self.assertEqual(w["start"], datetime(2026, 12, 27, tzinfo=UTC))
        self.assertEqual([len(s["points"]) for s in w["shapes"]], [3, 3])
        self.assertAlmostEqual(w["shapes"][0]["points"][0][0], 27 + 15.05 / 60, places=4)

    def test_period_crossing_new_year(self):
        w = parse_warning(page("""OKINAWA SHIMA, EASTWARD.
BOMBING. 2100Z TO 1500Z COMMENCING DAILY
22 DEC TO 10 JAN 2027. AREA BOUNDED BY
27-06-14N 129-09-52E 27-06-14N 130-59-52E 26-10-15N 130-59-52E.
CANCEL THIS MSG 101600Z JAN 2027.""", "26-2460", "2026/12/22 13"))
        self.assertEqual(w["start"].date().isoformat(), "2026-12-22")
        self.assertEqual(w["end"], datetime(2027, 1, 10, 16, tzinfo=UTC))

    def test_not_an_activity_or_no_position_is_skipped(self):
        self.assertIsNone(parse_warning(page("SHIKOKU.\nAIS INOPERATIVE.\n33-01N 134-07E.")))
        self.assertIsNone(parse_warning(page("TAIWAN.\nGUNNERY. 270000Z TO 270600Z DEC.")))


class CollectWarningsTest(unittest.TestCase):
    LIST = ("<opt><Member><categoly>Exercises</categoly><tana>262274</tana>"
            "<title>TAIWAN EASTWARD. GUNNERY.</title></Member></opt>")

    def fetcher(self, detail, calls):
        def fetch(url, data=None):
            calls.append(url)
            if "disp_warnings" in url:
                return detail.encode()
            return self.LIST.encode() if b"NAVTEX" in data else b"<opt></opt>"
        return fetch

    def collect(self, store, detail, calls):
        collect_warnings(store, self.fetcher(detail, calls), pause=0,
                         now=datetime(2026, 12, 25, tzinfo=UTC))

    def test_stores_once_and_does_not_refetch_detail(self):
        store, calls = Store(":memory:"), []
        self.collect(store, page(GUNNERY), calls)
        self.collect(store, page(GUNNERY), calls)
        self.assertEqual(len(store.warnings()), 1)
        self.assertEqual(sum("disp_warnings" in c for c in calls), 1)

    def test_far_away_area_is_not_kept(self):
        store = Store(":memory:")
        self.collect(store, page("HOKKAIDO.\nGUNNERY. 270000Z TO 270600Z DEC. AREA BOUNDED BY\n"
                                 "43-00N 145-00E 43-10N 145-00E 43-10N 145-10E."), [])
        self.assertEqual(store.warnings(), [])

    def test_failure_is_recorded_not_raised(self):
        store = Store(":memory:")

        def broken(url, data=None):
            raise OSError("down")

        collect_warnings(store, broken, pause=0)
        self.assertIn("down", store.health()[0]["error"])

    def test_map_page_keeps_untrusted_text_inert(self):
        store = Store(":memory:")
        self.collect(store, page(GUNNERY + "\n&lt;/script&gt;&lt;script&gt;alert(1)"), [])
        html = render_map(store)
        self.assertNotIn("</script><script>alert", html)
        data = html.split('id="data">')[1].split("</script>")[0]
        self.assertEqual(json.loads(data)[0]["kind"], "演訓射擊")


if __name__ == "__main__":
    unittest.main()
