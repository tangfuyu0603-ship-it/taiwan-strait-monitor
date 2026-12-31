"""公開版不附 strait/warnings.py（日本海保的 robots.txt 不允許自動抓取），畫面要跟著收起來。"""
import unittest
from datetime import datetime
from unittest import mock

from strait import collect, features
from strait.analysis import series, summary
from strait.mapview import render_map
from strait.parse import TAIPEI
from strait.store import Store

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=TAIPEI)


def with_old_warning():
    """舊版抓過的資料還在資料庫裡，也不該再顯示。"""
    store = Store(":memory:")
    store.add_warning("NAVTEX:1", "GUNNERY", "https://example.test/w", {
        "kind": "演訓射擊", "start": NOW, "end": None, "text": "OLD-WARNING",
        "shapes": [{"type": "point", "points": [[24, 122]]}]}, NOW)
    return store


class PublicEditionTest(unittest.TestCase):
    def test_without_the_collector_nothing_about_warnings_is_shown(self):
        store = with_old_warning()
        with mock.patch.object(features, "WARNINGS", False):
            html, text, names = render_map(store), summary(store, now=NOW), series(store)
        for word in ("演訓射擊", "海上保安", "OLD-WARNING"):
            self.assertNotIn(word, html)
        self.assertIn('data-warnings="0"', html)
        self.assertIn("沒有演訓警告區", html)
        self.assertNotIn("日本發布", text)
        self.assertNotIn("航行警告起始數", names)

    def test_with_the_collector_warnings_are_shown(self):
        store = with_old_warning()
        with mock.patch.object(features, "WARNINGS", True):
            html = render_map(store)
        for word in ("演訓射擊", "海上保安", "OLD-WARNING", 'data-warnings="1"'):
            self.assertIn(word, html)

    def test_map_says_not_for_navigation_and_does_not_overpromise(self):
        html = render_map(Store(":memory:"))
        self.assertIn("不可用於航行", html)
        self.assertIn("盡量排除我國軍機軍艦", html)


class UserAgentTest(unittest.TestCase):
    def test_names_the_app_version_and_contact(self):
        # Open Waters 2027-02-01 起拒絕沒有「名稱/版本 (網址)」的請求
        self.assertRegex(collect.USER_AGENT, r"^[\w-]+/[\d.]+ \(https://\S+\)$")


class UpgradeTest(unittest.TestCase):
    def test_status_left_by_an_older_version_is_removed(self):
        store = Store(":memory:")
        store.record_health("日本海保 航行警告", items=59, matched=8)
        store.record_health("adsb.lol 航空", items=1, matched=0)
        store.forget_health("日本海保 航行警告")
        self.assertEqual([h["name"] for h in store.health()], ["adsb.lol 航空"])
