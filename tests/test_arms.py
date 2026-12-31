import json
import unittest
from datetime import date, datetime

from strait.analysis import summary
from strait.events import is_arms
from strait.export import build_export
from strait.parse import TAIPEI, Report
from strait.store import Store

NOW = datetime(2026, 12, 25, 13, 0, tzinfo=TAIPEI)


class ArmsTitleTest(unittest.TestCase):
    def test_keeps_new_pla_weapons(self):
        for title in ("中國第4艘航母下水 外媒：採核動力",
                      "解放軍新型無人機首飛成功",
                      "共軍東風-27飛彈首度公開亮相",
                      "陸075型兩棲艦入列南海艦隊",
                      "China launches new amphibious assault ship",
                      "PLA Navy commissions new destroyer"):
            self.assertTrue(is_arms(title), title)

    def test_drops_taiwan_and_us_arms_and_plain_activity(self):
        for title in ("國造潛艦海鯤號下水測試", "美對台軍售飛彈首批抵台",
                      "共軍6艦台海周邊活動", "中國電動車新車亮相",
                      "北韓試射飛彈 中國外交部回應", "US Navy commissions new destroyer"):
            self.assertFalse(is_arms(title), title)


class ArmsExportTest(unittest.TestCase):
    def test_arms_keeps_90_days_and_only_weapon_news(self):
        store = Store(":memory:")
        store.add_event("中央社 兩岸", "https://e/1", "中國第4艘航母下水", "報導", "2026-10-01")
        store.add_event("中央社 兩岸", "https://e/2", "共軍6艦台海周邊活動", "報導", "2026-12-25")
        data = build_export(store, now=NOW)
        self.assertEqual([a["url"] for a in data["arms"]], ["https://e/1"])


class NotStatedTest(unittest.TestCase):
    def test_summary_says_what_the_bulletin_left_out(self):
        store = Store(":memory:")
        store.add("國防部軍聞社", "https://e/r", "t", NOW,
                  Report(date(2026, 12, 25), None, None, 5, None))
        self.assertIn("公告沒寫", summary(store, now=NOW))


if __name__ == "__main__":
    unittest.main()


class ForcesTest(unittest.TestCase):
    def test_export_carries_sourced_figures_for_china_only(self):
        forces = build_export(Store(":memory:"), now=NOW)["forces"]
        self.assertTrue(forces["url"].startswith("https://media.defense.gov/"))
        self.assertEqual(forces["data_year"], 2025)
        self.assertTrue(all(group["page"] and group["rows"] for group in forces["groups"]))
        self.assertNotIn("台灣", json.dumps(forces, ensure_ascii=False))

    def test_rows_carry_the_change_from_the_previous_edition(self):
        forces = build_export(Store(":memory:"), now=NOW)["forces"]
        self.assertEqual(forces["compare"], "2025 年版")
        changes = {row[0]: row[2] for group in forces["groups"] for row in group["rows"]}
        self.assertEqual(changes["洲際（5,500 公里以上）"], "少 50")
        self.assertEqual(changes["驅逐艦"], "多 10")
        self.assertEqual(changes["航空母艦"], "沒變")
        self.assertEqual(changes["戰機（含可作戰教練型）"], "多 100")
        # 上一版沒有同名的分類，就不硬比。
        self.assertEqual(changes["傳統動力攻擊潛艦"], "上一版分法不同")
        self.assertEqual(changes["庫存核彈頭（報告評估 2030 年目標 1,000 枚）"], "略增")
