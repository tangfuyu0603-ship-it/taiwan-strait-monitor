import unittest

from strait.events import is_strait_news


class NewsFilterTest(unittest.TestCase):
    def test_keeps_headlines_about_the_strait(self):
        for title in ("共軍連2日「聯合戰備警巡」 顧立雄：對台恫嚇未見放鬆",
                      "美眾院委員會PO影片挺台 示警中共若侵台衝擊美利益",
                      "日本新安保3文書 外交部：政策基調延續高度關切台海",
                      "4中國海警船侵擾金門水域 海巡巡防艇併航監控"):
            self.assertTrue(is_strait_news(title), title)

    def test_drops_headlines_that_only_mention_china(self):
        for title in ("港媒：社群媒體誤傳上海市委前書記陳良宇逝世",
                      "美中貿易休戰延長半年 前白宮官員：維持戰略穩定",
                      "中共中央政治局召開會議 部署明年經濟工作"):
            self.assertFalse(is_strait_news(title), title)

    def test_own_forces_are_still_excluded(self):
        self.assertFalse(is_strait_news("國軍漢光演習反制共軍"))


if __name__ == "__main__":
    unittest.main()
