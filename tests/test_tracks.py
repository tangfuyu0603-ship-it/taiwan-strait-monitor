import json
import unittest
from datetime import datetime, timedelta, timezone

from strait.mapview import render_map
from strait.store import Store
from strait.tracks import classify_aircraft, classify_vessel, collect_tracks

NOW = datetime(2026, 12, 25, 0, 0, tzinfo=timezone.utc)


def plane(hex_, reg=None, mil=False, **extra):
    a = {"hex": hex_, "lat": 24.0, "lon": 120.0, "seen_pos": 5, **extra}
    if reg:
        a["r"] = reg
    if mil:
        a["dbFlags"] = 1
    return a


def ship(mmsi, type_=None, name="X", minutes_old=5, **extra):
    p = {"kind": "vessel", "mmsi": mmsi, "name": name,
         "seen": (NOW - timedelta(minutes=minutes_old)).strftime("%Y-%m-%dT%H:%M:%SZ"), **extra}
    if type_ is not None:
        p["type"] = type_
    return {"geometry": {"coordinates": [120.0, 24.0]}, "properties": p}


class OwnForcesAreDroppedTest(unittest.TestCase):
    def test_taiwan_military_aircraft_never_classified(self):
        for a in (plane("899101", "B-18001", mil=True), plane("899102"), plane("899103", "1234"),
                  plane("899104", mil=True)):
            self.assertIsNone(classify_aircraft(a), a)

    def test_military_of_unknown_nationality_is_dropped(self):
        self.assertIsNone(classify_aircraft(plane("123456", "99-0001", mil=True)))
        self.assertIsNone(classify_aircraft(plane("~2a3f11", "X", mil=True)))
        self.assertIsNone(classify_aircraft(plane("abcdef")))

    def test_civil_and_foreign_military_are_kept(self):
        self.assertEqual(classify_aircraft(plane("899001", "B-18901")), "民用航空")
        self.assertEqual(classify_aircraft(plane("ae1234", "62-3500", mil=True)), "美國軍機")
        self.assertEqual(classify_aircraft(plane("7801aa", "B-4001", mil=True)), "中國軍機")

    def test_taiwan_navy_coast_guard_and_unknown_are_dropped(self):
        for p in (ship(416000001, 35), ship(416000002, 55), ship(416000003),
                  ship(416000004, 70, "CG-601"), ship(100000000, 35), ship(999999999, 70),
                  ship(563000000, 35)):
            self.assertIsNone(classify_vessel(p["properties"]), p["properties"])

    def test_vessel_categories(self):
        cases = {ship(416000005, 30)["properties"]["mmsi"]: (ship(416000005, 30), "漁船"),
                 1: (ship(413875313, 55, "CHINACOASTGUARD14516"), "中國海警／公務船"),
                 2: (ship(412000001, 35), "中國軍艦"),
                 3: (ship(413559690, 70, "XIANG YANG HONG 03"), "中國調查研究船"),
                 4: (ship(413559691, 70, "RUN HAI XIANG YANG"), "貨輪"),
                 5: (ship(338000001, 35), "其他外國軍艦／公務船")}
        for feature, expected in cases.values():
            self.assertEqual(classify_vessel(feature["properties"]), expected)


class CollectTracksTest(unittest.TestCase):
    def fetcher(self, planes, ships, fail=()):
        def fetch(url, data=None):
            for part in fail:
                if part in url:
                    raise OSError("down")
            if "openwaters" in url:
                return json.dumps({"features": ships}).encode()
            return json.dumps({"ac": planes, "aircraft": planes}).encode()
        return fetch

    def test_dropped_targets_never_reach_the_database(self):
        store = Store(":memory:")
        collect_tracks(store, self.fetcher(
            [plane("899101", "B-18001", mil=True, flight="SECRET1")],
            [ship(416000001, 35, "OURNAVY")]), now=NOW)
        dump = "\n".join(store.db.iterdump())
        self.assertNotIn("SECRET1", dump)
        self.assertNotIn("899101", dump)
        self.assertNotIn("OURNAVY", dump)

    def test_watched_targets_keep_history_civil_only_latest(self):
        store = Store(":memory:")
        for hour in (1, 0):
            collect_tracks(store, self.fetcher(
                [plane("ae1234", "62-3500", mil=True)],
                [ship(416000005, 30, minutes_old=hour * 60 + 1)]), now=NOW - timedelta(hours=hour))
        self.assertEqual(len(store.tracks()), 2)
        self.assertEqual({r["category"] for r in store.latest()}, {"美國軍機", "漁船"})
        self.assertEqual(store.counts_latest()["漁船"], 1)

    def test_stale_positions_and_fishing_gear_are_ignored(self):
        store = Store(":memory:")
        gear = ship(416000006, 30)
        gear["properties"]["kind"] = "gear"
        collect_tracks(store, self.fetcher([], [ship(416000005, 30, minutes_old=600), gear]), now=NOW)
        self.assertEqual(store.latest(), [])

    def test_backup_aircraft_source_and_isolated_failures(self):
        store = Store(":memory:")
        collect_tracks(store, self.fetcher([plane("899001", "B-18901")], [],
                                           fail=("adsb.lol", "openwaters")), now=NOW)
        health = {h["name"]: h["error"] for h in store.health()}
        self.assertIn("down", health["adsb.lol 航空"])
        self.assertIsNone(health["adsb.fi 航空"])
        self.assertIn("down", health["Open Waters 船舶"])
        self.assertEqual(len(store.latest()), 1)

    def test_failed_source_keeps_previous_positions_of_that_type(self):
        store = Store(":memory:")
        collect_tracks(store, self.fetcher([], [ship(416000005, 30)]), now=NOW)
        collect_tracks(store, self.fetcher([], [], fail=("openwaters",)), now=NOW)
        self.assertEqual(len(store.latest()), 1)

    def test_positions_carry_source_link_and_fetch_time(self):
        store = Store(":memory:")
        collect_tracks(store, self.fetcher(
            [plane("ae1234", "62-3500", mil=True)], [ship(416000005, 30)]), now=NOW)
        rows = {r["type"]: r for r in store.tracks() + store.latest()}
        self.assertEqual(rows["air"]["source"], "https://api.adsb.lol/v2/point/24/120.5/250")
        self.assertIn("openwaters", rows["sea"]["source"])
        self.assertEqual(rows["sea"]["fetched_at"], NOW.isoformat(timespec="seconds"))
        html = render_map(store)
        data = json.loads(html.split('id="positions">')[1].split("</script>")[0])
        self.assertTrue(data["tracks"][0]["source"].startswith("https://"))
        self.assertTrue(data["latest"][0]["fetched"])

    def test_map_embeds_positions_inertly(self):
        store = Store(":memory:")
        collect_tracks(store, self.fetcher(
            [], [ship(412000001, 35, "</script><script>alert(1)")]), now=NOW)
        html = render_map(store)
        self.assertNotIn("</script><script>alert", html)
        data = json.loads(html.split('id="positions">')[1].split("</script>")[0])
        self.assertEqual(data["tracks"][0]["category"], "中國軍艦")


if __name__ == "__main__":
    unittest.main()
