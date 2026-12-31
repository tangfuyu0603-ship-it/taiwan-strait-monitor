import unittest
from unittest import mock
from datetime import date, timedelta

from strait import features
from strait.dashboard import render
from strait.mapview import render_map
from strait.pages import render_summary, render_timeline
from strait.store import Store


def store_with_history():
    store = Store(":memory:")
    end = date(2026, 12, 25)
    for back in range(1, 21):
        store.correct(end - timedelta(days=back), aircraft=10)
    store.correct(end, aircraft=25, navy=8)
    return store


class TilesTest(unittest.TestCase):
    def test_latest_values_are_shown_against_the_30_day_average(self):
        html = render(store_with_history())
        tiles = html.split('class="tiles"')[1].split("</section>")[0]
        self.assertIn(">25<", tiles)
        self.assertIn("比 30 天平均 10 多 15", tiles)
        self.assertIn("最新一天：2026-12-25", html)

    def test_missing_value_says_missing_not_zero(self):
        tiles = render(store_with_history()).split('class="tiles"')[1].split("</section>")[0]
        self.assertIn("缺資料", tiles)

    def test_every_page_has_the_same_navigation_and_no_script(self):
        store = store_with_history()
        for page in (render(store), render_timeline(store), render_summary(store)):
            for target in ("dashboard.html", "map.html", "timeline.html", "summary.html"):
                self.assertIn(f"href='{target}'", page)
            self.assertNotIn("<script", page)
            self.assertIn('aria-current="page"', page)


class LegendTest(unittest.TestCase):
    def test_map_explains_every_symbol(self):
        with mock.patch.object(features, "WARNINGS", True):
            legend = render_map(Store(":memory:")).split('id="legend"')[1].split("</details>")[0]
        for label in ("飛機", "船舶", "中國", "其他外國", "民用", "演訓射擊", "火箭", "軌跡"):
            self.assertIn(label, legend)


if __name__ == "__main__":
    unittest.main()
