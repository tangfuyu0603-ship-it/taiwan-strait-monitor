import unittest

from strait.warnzh import describe


def box(lat, lon):
    return [{"type": "point", "points": [[lat, lon]]}]


class DescribeTest(unittest.TestCase):
    def test_activity_and_place_in_chinese(self):
        out = describe("GUNNERY. 2300Z TO 0900Z", box(23.4, 122.3))
        self.assertEqual(out["activity"], "射擊")
        self.assertEqual(out["place"], "花蓮東南方約 100 公里")

    def test_several_activities_and_nearby_place(self):
        out = describe("BOMBING AND FIRING EXERCISE", box(23.57, 119.6))
        self.assertEqual(out["activity"], "射擊、轟炸、軍事演習")
        self.assertEqual(out["place"], "澎湖附近")

    def test_country_only_when_the_notice_names_a_force(self):
        self.assertIsNone(describe("TAIWAN, EASTWARD. GUNNERY.", box(23, 122))["country"])
        self.assertIsNone(describe("KOREA STRAIT. FIRING.", box(34, 128))["country"])
        self.assertEqual(describe("U.S. NAVY GUNNERY", box(26, 128))["country"], "美國")
        self.assertEqual(describe("CHINESE NAVY EXERCISE", box(26, 122))["country"], "中國")
        self.assertEqual(describe("JAPAN MARITIME SELF-DEFENSE FORCE FIRING", box(33, 130))["country"], "日本")

    def test_rocket_debris(self):
        self.assertEqual(describe("SPACE DEBRIS", box(18, 120))["activity"], "火箭／太空殘骸落下")

    def test_daily_hours_are_shown_in_taipei_time(self):
        hours = lambda text: describe(text, box(23, 122))["hours"]
        self.assertEqual(hours("GUNNERY. 2300Z TO 0900Z COMMENCING\nDAILY 30 NOV TO 03 DEC."),
                         "每天 07:00–17:00")
        self.assertEqual(hours("BOMBING. 2100Z TO 1500Z COMMENCING DAILY 22 DEC"), "每天 05:00–23:00")
        self.assertEqual(hours("GUNNERY. 1400Z TO 2000Z DAILY 01 TO 31 DEC."), "每天 22:00–隔天 04:00")
        self.assertEqual(hours("2300Z TO 0600Z COMMENCING DAILY 27 DEC, 2300Z TO 0900Z DAILY 29 DEC."),
                         "每天 07:00–14:00、07:00–17:00（不同日期不同，請看原文）")
        self.assertIsNone(hours("SPACE DEBRIS. 270000Z TO 270600Z DEC."))


if __name__ == "__main__":
    unittest.main()
