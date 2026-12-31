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


if __name__ == "__main__":
    unittest.main()
