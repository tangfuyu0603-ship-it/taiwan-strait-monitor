import unittest
from datetime import datetime

import run
from strait.pages import render_arms
from strait.parse import TAIPEI
from strait.store import Store
from strait.theme import PAGES

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=TAIPEI)


class ArmsPageTest(unittest.TestCase):
    def test_lists_forces_with_change_and_source(self):
        html = render_arms(Store(":memory:"), now=NOW)
        for text in ("驅逐艦", "多 10", "洲際", "少 50", "核彈頭", "2026 年版", "media.defense.gov", "第 60 頁"):
            self.assertIn(text, html)

    def test_is_linked_from_the_menu(self):
        self.assertIn(("arms.html", "軍備"), list(PAGES))

    def test_local_server_and_build_include_it(self):
        self.assertIn("/arms.html", run.SERVED)
