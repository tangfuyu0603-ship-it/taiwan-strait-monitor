import unittest

from strait.collect import read_feed

ITEM = ('<rss><channel><item><title>共機 5 架次</title><link>https://example.test/a</link>'
        '<description>{}</description><pubDate>Thu, 31 Dec 2026 07:00:00 +0800</pubDate>'
        '</item></channel></rss>')


class FeedTest(unittest.TestCase):
    def test_a_half_cut_character_does_not_lose_the_whole_feed(self):
        head, tail = ITEM.split("{}")
        raw = head.encode() + "台海".encode()[:-1] + tail.encode()
        items = read_feed(raw)
        self.assertEqual(items[0][0], "共機 5 架次")

    def test_control_characters_are_dropped(self):
        self.assertEqual(read_feed(ITEM.format("甲\x08乙").encode())[0][2], "甲乙")


if __name__ == "__main__":
    unittest.main()
