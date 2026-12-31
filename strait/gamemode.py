"""判斷現在是否在玩遊戲，規則與 KUNKO 的遊戲模式相同（只讀 KUNKO，不修改）。

來源：Kunko-Core/src/kunko_core/modules/gpu/game_mode.py。遊戲名單與排除清單每次
都從 KUNKO 的設定讀；比對邏輯是複製的，KUNKO 改了規則這裡要跟著改。
看不到 KUNKO 網頁上的「手動開關遊戲模式」（那只存在後端記憶體裡）。
"""
import ast
import sys
from dataclasses import dataclass
from pathlib import Path

_STEAM_COMMON = "\\steamapps\\common\\"
_NON_GAME_STEAM_DIRS = ("\\steamapps\\common\\wallpaper_engine\\",)
_KEYS = ("game_process_names", "game_excluded_names", "game_steam_auto_detect")


@dataclass(frozen=True)
class Rules:
    names: frozenset
    excluded: frozenset
    steam: bool


def _names(raw):
    return frozenset(p.strip().lower() for p in raw.split(",") if p.strip())


def load_rules(kunko: Path):
    source = (kunko / "src" / "kunko_core" / "core" / "config.py").read_text(encoding="utf-8")
    values = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) in _KEYS:
            values[node.target.id] = ast.literal_eval(node.value)
    env = kunko / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            key, separator, value = line.partition("=")
            name = key.strip().removeprefix("KUNKO_").lower()
            # 只取遊戲模式的設定，.env 裡的其他內容（含金鑰）一律不碰。
            if separator and key.strip().startswith("KUNKO_GAME_") and name in _KEYS:
                value = value.strip().strip("\"'")
                values[name] = (value.lower() in ("1", "true", "yes", "on")
                                if name == "game_steam_auto_detect" else value)
    return Rules(_names(values["game_process_names"]), _names(values["game_excluded_names"]),
                 values["game_steam_auto_detect"])


def find_game(processes, rules):
    for name, path in processes:
        lowered = name.lower()
        if lowered in rules.excluded:
            continue
        if lowered in rules.names:
            return name
        normalized = path.lower().replace("/", "\\")
        if any(folder in normalized for folder in _NON_GAME_STEAM_DIRS):
            continue
        if rules.steam and _STEAM_COMMON in normalized:
            return name
    return None


def list_processes():
    """[(程序名稱, 完整路徑)]，只支援 Windows。"""
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    for function in (kernel32.Process32FirstW, kernel32.Process32NextW):
        function.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]

    snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)
    if snapshot in (None, wintypes.HANDLE(-1).value):
        raise OSError("無法列出程序")
    found = []
    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            path = ""
            handle = kernel32.OpenProcess(0x1000, False, entry.th32ProcessID)
            if handle:
                buffer = ctypes.create_unicode_buffer(1024)
                size = wintypes.DWORD(len(buffer))
                if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                    path = buffer.value
                kernel32.CloseHandle(handle)
            found.append((entry.szExeFile, path))
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return found
