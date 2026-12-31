"""用法：
  py run.py update               抓一次並重新產生網頁
  py run.py watch                每小時抓一次，直到按 Ctrl+C
  py run.py scheduled           給 Windows 排程用：遊戲中跳過，結果寫到 data\\schedule.log
  py run.py correct 2026-12-24 aircraft=23 navy=6    人工校正
  py run.py serve               在本機開啟網頁與地圖（只限本機連線），Ctrl+C 結束
"""
import contextlib
import http.server
import os
import sys
import time
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

from strait.analysis import summary
from strait.cna import collect_cna
from strait.collect import collect, fetch
from strait.events import collect_events
from strait.export import write_export, write_map_export
from strait.dashboard import render
from strait.env import load_env
from strait.gfw import collect_gfw
from strait.gamemode import find_game, list_processes, load_rules
from strait.gpsjam import collect_gpsjam
from strait.indicators import collect_indicators
from strait.mna import collect_mna
from strait.radar import collect_radar
from strait.pages import render_summary, render_timeline, render_arms
from strait.mapview import SCRIPT, render_map
from strait.parse import TAIPEI
from strait.store import Store
from strait.tracks import collect_tracks
from strait import features

if features.WARNINGS:
    from strait.warnings import collect_warnings

DATA = Path(__file__).parent / "data"
PAGE = DATA / "dashboard.html"
LOG = DATA / "schedule.log"
KUNKO = Path(os.environ.get("KUNKO_DIR") or Path(__file__).parent.parent / "Kunko-Core")


def build(store):
    PAGE.write_text(render(store), encoding="utf-8")
    (DATA / "map.html").write_text(render_map(store), encoding="utf-8")
    (DATA / "map.js").write_bytes(SCRIPT.read_bytes())
    (DATA / "timeline.html").write_text(render_timeline(store), encoding="utf-8")
    (DATA / "summary.html").write_text(render_summary(store), encoding="utf-8")
    (DATA / "arms.html").write_text(render_arms(store), encoding="utf-8")
    reports = DATA / "reports"
    reports.mkdir(exist_ok=True)
    text = summary(store)
    (reports / f"{datetime.now(TAIPEI):%Y-%m-%d}.md").write_text(text, encoding="utf-8")
    write_export(store, DATA / "export" / "kunko.json")
    write_map_export(store, DATA / "export" / "kunko-map.json")


SERVED = ("/dashboard.html", "/map.html", "/map.js", "/timeline.html", "/summary.html", "/arms.html")


class PagesOnly(http.server.SimpleHTTPRequestHandler):
    """只提供網頁檔，資料庫與紀錄檔不外露。"""

    def send_head(self):
        if self.path.split("?")[0] not in SERVED:
            self.send_error(404)
            return None
        return super().send_head()


def serve(port=8765):
    handler = lambda *a, **k: PagesOnly(*a, directory=str(DATA), **k)
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"地圖：http://127.0.0.1:{port}/map.html　趨勢圖：http://127.0.0.1:{port}/dashboard.html")
        server.serve_forever()


def update(store):
    cached = lru_cache(maxsize=None)(fetch)  # 同一次更新裡，同一個網址只抓一次
    collect(store, fetch=cached)
    collect_cna(store, fetch)
    collect_mna(store, fetch)
    collect_events(store, cached)
    collect_indicators(store, cached)
    collect_gpsjam(store, fetch)
    keys = load_env(DATA.parent / ".env")
    collect_gfw(store, fetch, keys.get("GFW_TOKEN"))
    collect_radar(store, fetch, keys.get("CLOUDFLARE_RADAR_TOKEN"))
    if features.WARNINGS:
        collect_warnings(store, fetch)
    else:
        store.forget_health("日本海保 航行警告")  # 舊版留下的狀態
    collect_tracks(store, fetch)
    build(store)
    for h in store.health():
        status = h["error"] or f"讀到 {h['items']} 則，採用 {h['matched']} 則"
        print(f"{h['name']}: {status}")
    print(f"網頁：{PAGE}")


def scheduled():
    try:
        game = find_game(list_processes(), load_rules(KUNKO))
    except Exception as error:  # 判斷不了就照常抓，但要留下紀錄
        print(f"無法判斷遊戲模式，照常抓取：{type(error).__name__}: {error}")
        game = None
    if game:
        print(f"遊戲中（{game}），這次跳過")
        return
    update(Store(DATA / "strait.db"))


def run_logged():
    # pythonw 沒有主控台（避免排程時跳出視窗打斷遊戲），所有輸出寫進紀錄檔。
    if LOG.exists() and LOG.stat().st_size > 1_000_000:
        LOG.replace(LOG.with_suffix(".old.log"))
    with LOG.open("a", encoding="utf-8") as log, \
            contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        print(f"--- {datetime.now():%Y-%m-%d %H:%M:%S}")
        scheduled()


def main(args):
    DATA.mkdir(exist_ok=True)
    if args[:1] == ["scheduled"]:
        run_logged()
        return 0
    sys.stdout.reconfigure(encoding="utf-8")
    store = Store(DATA / "strait.db")
    command = args[0] if args else "update"
    if command == "update":
        update(store)
    elif command == "serve":
        build(store)
        serve()
    elif command == "watch":
        while True:
            update(store)
            time.sleep(3600)
    elif command == "correct" and len(args) >= 3:
        values = dict(pair.split("=", 1) for pair in args[2:])
        store.correct(date.fromisoformat(args[1]), **{k: int(v) for k, v in values.items()})
        build(store)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
