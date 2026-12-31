"""安裝版的入口：開一個小視窗，自己定時抓資料，用瀏覽器看儀表板。

只在本機（127.0.0.1）提供網頁；資料放在使用者自己的 AppData，不放程式資料夾。
"""
import contextlib
import http.server
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

import run
from strait.store import Store

PORT = 8765
EVERY = 3600


def data_home(env=os.environ):
    return Path(env.get("LOCALAPPDATA") or Path.home()) / "TaiwanStraitMonitor"


def use_home(home):
    run.DATA = home / "data"
    run.PAGE = run.DATA / "dashboard.html"
    run.LOG = run.DATA / "schedule.log"
    run.DATA.mkdir(parents=True, exist_ok=True)


class _Server(http.server.ThreadingHTTPServer):
    # Windows 開著位址重用時，兩份程式能綁同一個埠，就擋不住重複開啟。
    allow_reuse_address = False


def start_server(folder, port=PORT):
    """回傳背景執行中的伺服器；埠已被占用（多半是已經開著一份）回傳 None。"""
    handler = lambda *a, **k: _Quiet(*a, directory=str(folder), **k)
    try:
        server = _Server(("127.0.0.1", port), handler)
    except OSError:
        return None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _Quiet(run.PagesOnly):
    def log_message(self, *args):  # 沒有主控台，寫 stderr 會出錯
        pass


def keep_updating(status):
    store = Store(run.DATA / "strait.db")  # SQLite 連線不能跨執行緒
    run.build(store)
    status("ready", "")
    while True:
        status("updating", "")
        try:
            with run.LOG.open("w", encoding="utf-8") as log, \
                    contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                run.update(store)
            status("done", time.strftime("%H:%M"))
        except Exception as error:  # 一次失敗不能讓程式停掉
            status("failed", type(error).__name__)
        time.sleep(EVERY)


def check():
    """打包後自我檢查：抓一次、產生網頁，不開視窗。結果在 schedule.log。"""
    import tkinter

    tkinter.Tcl()  # 確認視窗元件有打包進來
    with run.LOG.open("w", encoding="utf-8") as log, \
            contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        run.update(Store(run.DATA / "strait.db"))


def main():
    import tkinter

    use_home(data_home())
    if "--check" in sys.argv:
        check()
        return
    address = f"http://127.0.0.1:{PORT}/dashboard.html"
    quiet = "--minimized" in sys.argv  # 開機自動啟動：縮到工作列，不打開瀏覽器
    if start_server(run.DATA) is None:
        if not quiet:
            webbrowser.open(address)
        return
    window = tkinter.Tk()
    window.title("台海情勢監測")
    window.resizable(False, False)
    text = tkinter.StringVar(value="準備中…")
    tkinter.Label(window, textvariable=text, padx=30, pady=12).pack()
    tkinter.Button(window, text="開啟儀表板", width=20, height=2,
                   command=lambda: webbrowser.open(address)).pack(padx=20)
    tkinter.Label(window, text="關掉這個視窗就停止抓資料。", padx=20, pady=10).pack()

    latest = []
    words = {"ready": "準備抓資料…", "updating": "抓資料中，第一次要幾分鐘…",
             "done": "已更新（{}），每小時更新一次", "failed": "這次沒抓到（{}），一小時後再試"}

    def refresh():  # tkinter 只能在主執行緒改畫面
        while latest:
            state, detail = latest.pop(0)
            text.set(words[state].format(detail))
            if state == "ready" and not quiet:
                webbrowser.open(address)
        window.after(500, refresh)

    if quiet:
        window.iconify()
    threading.Thread(target=keep_updating, args=(lambda *s: latest.append(s),), daemon=True).start()
    refresh()
    window.mainloop()


if __name__ == "__main__":
    main()
