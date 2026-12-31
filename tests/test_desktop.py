import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import desktop
import run


class DesktopTest(unittest.TestCase):
    def test_data_goes_to_the_users_own_folder(self):
        self.assertEqual(desktop.data_home({"LOCALAPPDATA": r"C:\U\AppData\Local"}),
                         Path(r"C:\U\AppData\Local") / "TaiwanStraitMonitor")

    def test_use_home_points_every_output_there(self):
        before = run.DATA, run.PAGE, run.LOG
        try:
            with tempfile.TemporaryDirectory() as tmp:
                desktop.use_home(Path(tmp))
                self.assertEqual(run.DATA, Path(tmp) / "data")
                self.assertEqual(run.PAGE, Path(tmp) / "data" / "dashboard.html")
                self.assertEqual(run.LOG, Path(tmp) / "data" / "schedule.log")
                self.assertTrue(run.DATA.is_dir())
        finally:
            run.DATA, run.PAGE, run.LOG = before

    def test_second_copy_gets_no_server_and_database_is_not_served(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "strait.db").write_text("secret")
            server = desktop.start_server(Path(tmp), 0)
            try:
                port = server.server_address[1]
                self.assertIsNone(desktop.start_server(Path(tmp), port))
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/strait.db", timeout=5)
                caught.exception.close()
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
