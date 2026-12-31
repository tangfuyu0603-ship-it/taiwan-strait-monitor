import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from strait import collect
from strait.env import load_env
from strait.export import build_map_export
from strait.gfw import collect_gfw, near_taiwan
from strait.mapview import render_map
from strait.parse import TAIPEI
from strait.radar import collect_radar
from strait.store import Store

NOW = datetime(2026, 12, 25, 16, 0, tzinfo=TAIPEI)
SAR = {"entries": [{"public-global-sar-presence:v5.0": [
    {"date": "2026-12-19", "detections": 2, "lat": 23.9, "lon": 118.2},
    {"date": "2026-12-19", "detections": 5, "lat": 22.6, "lon": 120.2}]}]}  # 高雄外海


def gap(identifier, flag="CHN", start="2026-12-10T00:00:00.000Z", end="2026-12-12T00:00:00.000Z",
        lat=23.5, lon=118.5):
    return {"id": identifier, "start": start, "end": end, "position": {"lat": lat, "lon": lon},
            "vessel": {"name": f"SHIP {identifier}", "flag": flag}}


GAPS = {"entries": [gap("a"), gap("tw", flag="TWN"), gap("near", lat=22.6, lon=120.2),
                    gap("years", start="2019-05-08T00:00:00.000Z")]}


def gfw_fetch(calls):
    def fetch(url, data=None, token=None):
        calls.append((url, token))
        return json.dumps(GAPS if "/events" in url else SAR).encode()
    return fetch


def radar_fetch(url, data=None, token=None):
    if "netflows" in url:
        return json.dumps({"result": {"serie_0": {
            "timestamps": ["2026-12-23T00:00:00Z", "2026-12-24T00:00:00Z", "2026-12-25T00:00:00Z"],
            "values": ["1.0", "0.5", "0.1"]}}}).encode()
    return json.dumps({"result": {"annotations": [
        {"id": "9", "startDate": "2026-12-20T10:00:00Z",
         "outage": {"outageCause": "CABLE_CUT", "outageType": "NATIONWIDE"}}]}}).encode()


class KeyedSourcesTest(unittest.TestCase):
    def test_env_file_is_read_and_missing_file_is_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            path.write_text("# 註解\nGFW_TOKEN=abc=\nCWA_API_KEY=\n", encoding="utf-8-sig")
            self.assertEqual(load_env(path), {"GFW_TOKEN": "abc="})
            self.assertEqual(load_env(Path(folder) / "none"), {})

    def test_token_is_not_forwarded_on_redirect(self):
        seen = []

        def opener(request, **_):
            seen.append(request)
            raise OSError("停在這裡")
        with mock.patch("urllib.request.urlopen", opener), self.assertRaises(OSError):
            collect.fetch("https://example.test/a", token="secret")
        self.assertEqual(seen[0].unredirected_hdrs["Authorization"], "Bearer secret")
        self.assertNotIn("Authorization", seen[0].headers)

    def test_waters_near_taiwan_are_dropped(self):
        self.assertTrue(near_taiwan(22.6, 120.2))  # 高雄外海
        self.assertTrue(near_taiwan(24.45, 118.35))  # 金門
        self.assertFalse(near_taiwan(23.9, 118.2))
        self.assertFalse(near_taiwan(23.5, 118.5))

    def test_gfw_keeps_only_far_foreign_and_recent(self):
        store, calls = Store(":memory:"), []
        collect_gfw(store, gfw_fetch(calls), "t", now=NOW)
        self.assertEqual([(r["day"], r["n"]) for r in store.sar()], [("2026-12-19", 2)])
        self.assertEqual([g["name"] for g in store.gaps()], ["SHIP a"])
        self.assertEqual({token for _, token in calls}, {"t"})

    def test_gfw_runs_once_a_day_and_not_without_a_token(self):
        store, calls = Store(":memory:"), []
        collect_gfw(store, gfw_fetch(calls), "", now=NOW)
        self.assertEqual((calls, store.health()), ([], []))
        collect_gfw(store, gfw_fetch(calls), "t", now=datetime.now(TAIPEI))
        calls.clear()
        collect_gfw(store, gfw_fetch(calls), "t", now=datetime.now(TAIPEI))
        self.assertEqual(calls, [])

    def test_radar_stores_complete_days_and_outages(self):
        store = Store(":memory:")
        collect_radar(store, radar_fetch, "t", now=NOW)
        self.assertEqual(store.metric("網路流量（相對值）"), {"2026-12-23": 100.0, "2026-12-24": 50.0})
        event = store.events()[0]
        self.assertEqual((event["category"], event["day"]), ("網路中斷", "2026-12-20"))
        self.assertIn("CABLE_CUT", event["title"])

    def test_failures_are_recorded_without_the_token(self):
        def broken(url, data=None, token=None):
            raise OSError("斷線")
        store = Store(":memory:")
        collect_gfw(store, broken, "secret-token", now=NOW)
        collect_radar(store, broken, "secret-token", now=NOW)
        self.assertEqual(len([h for h in store.health() if h["error"]]), 2)
        self.assertNotIn("secret-token", json.dumps(store.health()))

    def test_map_and_export_show_the_data_with_credit(self):
        store = Store(":memory:")
        collect_gfw(store, gfw_fetch([]), "t", now=NOW)
        data = build_map_export(store, now=NOW)
        self.assertEqual(data["sar"], [{"day": "2026-12-19", "lat": 23.9, "lon": 118.2, "n": 2}])
        self.assertEqual((data["gaps"][0]["start"], data["gaps"][0]["flag"]), ("2026-12-10", "CHN"))
        page = render_map(store)
        self.assertIn('id="gfw"', page)
        self.assertIn("Powered by Global Fishing Watch", page)


if __name__ == "__main__":
    unittest.main()
