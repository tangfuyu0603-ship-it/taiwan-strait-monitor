import unittest
from datetime import date, datetime, timedelta, timezone

from strait.parse import parse_report

TPE = timezone(timedelta(hours=8))
PUB = datetime(2026, 12, 24, 9, 30, tzinfo=TPE)


class ParseReportTest(unittest.TestCase):
    def test_reads_ministry_wording(self):
        r = parse_report("迄0600時止，偵獲共機23架次（逾越中線進入北部、中部、西南及東部空域計19架次）、"
                         "共艦6艘及公務船5艘，持續在臺海周邊活動。", PUB)
        self.assertEqual((r.day, r.aircraft, r.crossed, r.navy, r.official),
                         (date(2026, 12, 24), 23, 19, 6, 5))

    def test_reads_media_wording_with_day_range(self):
        r = parse_report("國防部表示，從23日上午6時到24日上午6時，偵獲共機23架次、共艦6艘，"
                         "其中19架次逾越海峽中線。", PUB)
        self.assertEqual((r.day, r.aircraft, r.crossed, r.navy, r.official),
                         (date(2026, 12, 24), 23, 19, 6, None))

    def test_reads_english_wording(self):
        r = parse_report("23 sorties of PLA aircraft, 6 PLAN vessels and 5 official ships operating around "
                         "Taiwan were detected up until 6 a.m. (UTC+8) today. 19 out of 23 sorties crossed "
                         "the median line.", PUB)
        self.assertEqual((r.aircraft, r.crossed, r.navy, r.official), (23, 19, 6, 5))

    def test_ignores_partial_afternoon_report(self):
        self.assertIsNone(parse_report(
            "自中午12時15分起，陸續偵獲共機計22架次出海，其中18架次逾越中線。", PUB))

    def test_ignores_multi_day_total(self):
        self.assertIsNone(parse_report("截至今天上午6時，連2天累計偵獲共機29架次。", PUB))

    def test_ignores_unrelated_news(self):
        self.assertIsNone(parse_report("截至上午6時，全台停電戶數為23戶。", PUB))

    def test_no_aircraft_detected_is_zero_not_missing(self):
        r = parse_report("迄今天上午6時止，未偵獲共機，偵獲共艦7艘。", PUB)
        self.assertEqual((r.aircraft, r.navy, r.crossed), (0, 7, None))

    def test_day_named_in_text_wins_over_publish_date(self):
        r = parse_report("國防部23日表示，截至23日上午6時，偵獲共機14架次。", PUB)
        self.assertEqual(r.day, date(2026, 12, 23))

    def test_day_from_previous_month(self):
        r = parse_report("截至30日上午6時，偵獲共機8架次。",
                         datetime(2027, 1, 1, 0, 30, tzinfo=TPE))
        self.assertEqual(r.day, date(2026, 12, 30))

    def test_fullwidth_digits(self):
        r = parse_report("迄０６００時止，偵獲共機１２架次、共艦８艘。", PUB)
        self.assertEqual((r.aircraft, r.navy), (12, 8))

    def test_reads_published_news_lead(self):
        r = parse_report("近期共軍在22、23日連續出動主、輔戰機及無人機配合共艦進行聯合戰備警巡。國防部今（24）日公布"
                         "最新共軍台海周邊動態，從昨上午6時至今天上午6時，偵獲共機23架次、共艦6艘及公務船5艘，"
                         "持續在台海周邊活動。", PUB)
        self.assertEqual((r.day, r.aircraft, r.navy, r.official), (date(2026, 12, 24), 23, 6, 5))

    def test_two_different_totals_are_too_ambiguous(self):
        self.assertIsNone(parse_report(
            "截至昨天上午6時，偵獲共機17架次；截至今天上午6時，偵獲共機23架次。", PUB))

    def test_headline_crossing_count_is_not_the_total(self):
        r = parse_report("19架次共機越中線。截至上午6時，偵獲共機23架次、共艦6艘。", PUB)
        self.assertEqual((r.aircraft, r.crossed), (23, 19))


if __name__ == "__main__":
    unittest.main()
