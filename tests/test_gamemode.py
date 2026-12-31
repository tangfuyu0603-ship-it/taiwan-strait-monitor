import tempfile
import unittest
from pathlib import Path

from strait.gamemode import find_game, load_rules

CONFIG = '''class Settings:
    game_process_names: str = "cs2.exe"
    game_steam_auto_detect: bool = True
    game_excluded_names: str = (
        "steam.exe,"
        "steamwebhelper.exe"
    )
'''


class GameModeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        config = self.root / "src" / "kunko_core" / "core"
        config.mkdir(parents=True)
        (config / "config.py").write_text(CONFIG, encoding="utf-8")

    def game(self, *processes):
        return find_game(processes, load_rules(self.root))

    def test_listed_game_is_detected(self):
        self.assertEqual(self.game(("CS2.exe", "")), "CS2.exe")

    def test_steam_library_counts_but_wallpaper_engine_and_excluded_do_not(self):
        self.assertEqual(self.game(("a.exe", r"D:\SteamLibrary\steamapps\common\A\a.exe")), "a.exe")
        self.assertIsNone(self.game(
            ("wallpaperui.exe", r"C:\Steam\steamapps\common\wallpaper_engine\ui\wallpaperui.exe"),
            ("steamwebhelper.exe", r"C:\Steam\steamapps\common\x\steamwebhelper.exe")))

    def test_env_overrides_kunko_defaults(self):
        (self.root / ".env").write_text(
            "SECRET=do-not-read\nKUNKO_GAME_PROCESS_NAMES=other.exe\n", encoding="utf-8")
        self.assertEqual(self.game(("other.exe", "")), "other.exe")
        self.assertIsNone(self.game(("cs2.exe", "")))

    def test_missing_kunko_folder_is_an_error_not_silently_no_game(self):
        with self.assertRaises(OSError):
            load_rules(self.root / "nope")


if __name__ == "__main__":
    unittest.main()
