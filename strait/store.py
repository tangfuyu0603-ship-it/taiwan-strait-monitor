"""SQLite 儲存：每個來源的觀測各存一筆，查詢時再合併。"""
import json
import sqlite3
from collections import Counter
from datetime import date, datetime, timedelta, timezone

FIELDS = ("aircraft", "crossed", "navy", "official")
OFFICIAL_SOURCES = ("國防部軍聞社",)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS observations(
    url TEXT PRIMARY KEY, source TEXT, title TEXT, published TEXT, fetched_at TEXT,
    day TEXT, aircraft INTEGER, crossed INTEGER, navy INTEGER, official INTEGER);
CREATE TABLE IF NOT EXISTS overrides(
    day TEXT PRIMARY KEY, aircraft INTEGER, crossed INTEGER, navy INTEGER, official INTEGER);
CREATE TABLE IF NOT EXISTS health(
    name TEXT PRIMARY KEY, last_attempt TEXT, last_success TEXT, error TEXT,
    items INTEGER, matched INTEGER);
CREATE TABLE IF NOT EXISTS warnings(
    id TEXT PRIMARY KEY, title TEXT, url TEXT, kind TEXT, start TEXT, "end" TEXT,
    shapes TEXT, text TEXT, fetched_at TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS positions(
    type TEXT, id TEXT, name TEXT, category TEXT, lat REAL, lon REAL, speed REAL, course REAL,
    seen TEXT, source TEXT, fetched_at TEXT, PRIMARY KEY(type, id, seen));
CREATE TABLE IF NOT EXISTS latest(
    type TEXT, id TEXT, name TEXT, category TEXT, lat REAL, lon REAL, speed REAL, course REAL,
    seen TEXT, source TEXT, fetched_at TEXT, PRIMARY KEY(type, id));
CREATE TABLE IF NOT EXISTS misses(day TEXT PRIMARY KEY, url TEXT, fields TEXT, unparsed INTEGER);
CREATE TABLE IF NOT EXISTS seen(url TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS events(
    url TEXT PRIMARY KEY, source TEXT, title TEXT, category TEXT, day TEXT, fetched_at TEXT);
CREATE TABLE IF NOT EXISTS metrics(day TEXT, name TEXT, value REAL, PRIMARY KEY(day, name));
CREATE TABLE IF NOT EXISTS gps(day TEXT, cell TEXT, good INTEGER, bad INTEGER, PRIMARY KEY(day, cell));
CREATE TABLE IF NOT EXISTS sar(day TEXT, lat REAL, lon REAL, n INTEGER, PRIMARY KEY(day, lat, lon));
CREATE TABLE IF NOT EXISTS gaps(id TEXT PRIMARY KEY, start TEXT, "end" TEXT, lat REAL, lon REAL,
    name TEXT, flag TEXT);
CREATE TABLE IF NOT EXISTS counts(type TEXT, taken_at TEXT, category TEXT, n INTEGER);
"""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(_SCHEMA)
        for table in ("positions", "latest"):  # 舊資料庫補欄位
            have = {r[1] for r in self.db.execute(f"PRAGMA table_info({table})")}
            for column in ("source", "fetched_at"):
                if column not in have:
                    self.db.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")

    def add(self, source, url, title, published, report):
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO observations VALUES(?,?,?,?,?,?,?,?,?,?)",
                (url, source, title, published.isoformat(), _now(), report.day.isoformat(),
                 report.aircraft, report.crossed, report.navy, report.official))

    def record_health(self, name, error=None, items=0, matched=0):
        now = _now()
        with self.db:
            self.db.execute(
                "INSERT INTO health VALUES(?,?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET "
                "last_attempt=excluded.last_attempt, "
                "last_success=COALESCE(excluded.last_success, last_success), "
                "error=excluded.error, items=excluded.items, matched=excluded.matched",
                (name, now, None if error else now, error, items, matched))

    def health(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM health ORDER BY name")]

    def forget_health(self, name):
        with self.db:
            self.db.execute("DELETE FROM health WHERE name=?", (name,))

    def correct(self, day: date, **values):
        unknown = set(values) - set(FIELDS)
        if unknown:
            raise ValueError(f"未知欄位：{unknown}")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO overrides(day) VALUES(?)", (day.isoformat(),))
            for field, value in values.items():
                self.db.execute(f"UPDATE overrides SET {field}=? WHERE day=?",
                                (value, day.isoformat()))

    def set_miss(self, day, url, fields, unparsed):
        """官方有發布、但缺數字的日子；fields 空的表示已經齊了。"""
        with self.db:
            if fields:
                self.db.execute("INSERT OR REPLACE INTO misses VALUES(?,?,?,?)",
                                (day, url, ",".join(fields), int(unparsed)))
            else:
                self.db.execute("DELETE FROM misses WHERE day=?", (day,))

    def misses(self, since):
        return [dict(r) for r in self.db.execute("SELECT * FROM misses WHERE day>=? ORDER BY day", (since,))]

    def add_warning(self, key, title, url, warning, now):
        """warning 為 None 表示看過但不採用（範圍外或無法解析），記下來避免重抓。"""
        w = warning or {}
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO warnings VALUES(?,?,?,?,?,?,?,?,?,?)",
                (key, title, url, w.get("kind"),
                 w["start"].isoformat() if w.get("start") else None,
                 w["end"].isoformat() if w.get("end") else None,
                 json.dumps(w.get("shapes")), w.get("text"), _now(), now.isoformat()))

    def touch_warning(self, key, now):
        with self.db:
            return self.db.execute("UPDATE warnings SET last_seen=? WHERE id=?",
                                   (now.isoformat(), key)).rowcount > 0

    def warnings(self):
        latest = self.db.execute("SELECT MAX(last_seen) FROM warnings").fetchone()[0]
        return [dict(r, shapes=json.loads(r["shapes"]), listed=r["last_seen"] == latest)
                for r in self.db.execute(
                    "SELECT * FROM warnings WHERE kind IS NOT NULL ORDER BY start, id")]

    def add_positions(self, kind, rows, now, civil, source):
        """latest 只留最近一次；軍方與公務目標另存 90 天軌跡。"""
        columns = ("id", "name", "category", "lat", "lon", "speed", "course", "seen")
        values = [(kind, *(r[c] for c in columns), source, now.isoformat(timespec="seconds")) for r in rows]
        with self.db:
            self.db.execute("DELETE FROM latest WHERE type=?", (kind,))
            self.db.executemany("INSERT OR REPLACE INTO latest VALUES(?,?,?,?,?,?,?,?,?,?,?)", values)
            self.db.executemany("INSERT OR IGNORE INTO positions VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                                [v for v, r in zip(values, rows) if r["category"] not in civil])
            self.db.execute("DELETE FROM positions WHERE seen < ?",
                            ((now - timedelta(days=90)).isoformat(),))
            self.db.executemany("INSERT INTO counts VALUES(?,?,?,?)",
                                [(kind, now.isoformat(), c, n)
                                 for c, n in Counter(r["category"] for r in rows).items()])

    def tracks(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM positions ORDER BY type, id, seen")]

    def latest(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM latest ORDER BY type, id")]

    def counts_latest(self):
        return {r["category"]: r["n"] for r in self.db.execute(
            "SELECT category, n FROM counts c WHERE taken_at="
            "(SELECT MAX(taken_at) FROM counts WHERE type=c.type)")}

    def seen(self, url):
        return self.db.execute("SELECT 1 FROM seen WHERE url=?", (url,)).fetchone() is not None

    def mark_seen(self, url):
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO seen VALUES(?)", (url,))

    def add_event(self, source, url, title, category, day):
        """同一連結只記一次，保留第一次抓到的日期與時間。"""
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?)",
                            (url, source, title, category, day, _now()))

    def events(self, since=""):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM events WHERE day>=? ORDER BY day DESC, category, source, url", (since,))]

    def set_gps(self, day, rows):
        """只留最近 90 天。"""
        oldest = (date.fromisoformat(day) - timedelta(days=90)).isoformat()
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO gps VALUES(?,?,?,?)",
                                [(day, *row) for row in rows])
            self.db.execute("DELETE FROM gps WHERE day<?", (oldest,))

    def gps_day(self):
        return self.db.execute("SELECT MAX(day) FROM gps").fetchone()[0]

    def gps(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM gps ORDER BY day, cell")]

    def set_sar(self, since, rows):
        """since 之後整段換新，只留最近 90 天。"""
        oldest = (date.fromisoformat(since) - timedelta(days=60)).isoformat()
        with self.db:
            self.db.execute("DELETE FROM sar WHERE day>=? OR day<?", (since, oldest))
            self.db.executemany("INSERT OR REPLACE INTO sar VALUES(?,?,?,?)", rows)

    def sar(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM sar ORDER BY day, lat, lon")]

    def set_gaps(self, rows):
        with self.db:
            self.db.execute("DELETE FROM gaps")
            self.db.executemany("INSERT OR REPLACE INTO gaps VALUES(?,?,?,?,?,?,?)", rows)

    def gaps(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM gaps ORDER BY start, id")]

    def set_metric(self, day, name, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO metrics VALUES(?,?,?)", (day, name, value))

    def metric(self, name):
        return dict(self.db.execute("SELECT day, value FROM metrics WHERE name=?", (name,)).fetchall())

    def count_history(self):
        return [tuple(r) for r in self.db.execute("SELECT taken_at, category, n FROM counts")]

    def daily(self):
        days = {}
        for r in self.db.execute("SELECT * FROM observations ORDER BY day, published"):
            days.setdefault(r["day"], []).append(r)
        fixes = {r["day"]: r for r in self.db.execute("SELECT * FROM overrides")}

        rows = []
        for day in sorted(set(days) | set(fixes)):
            found = days.get(day, [])
            fix = fixes.get(day)
            row = {"day": day, "conflicts": [], "corrected": False,
                   "links": [dict(r) for r in found],
                   "official_source": any(r["source"] in OFFICIAL_SOURCES for r in found)}
            for field in FIELDS:
                seen = Counter(r[field] for r in found if r[field] is not None)
                # 票數相同時，採用較晚發布者（可能是更正稿）。
                latest = [r[field] for r in reversed(found) if r[field] is not None]
                row[field] = max(latest, key=seen.__getitem__) if latest else None
                # 官方通訊社的數字優先於媒體轉述
                official = [r[field] for r in found
                            if r["source"] in OFFICIAL_SOURCES and r[field] is not None]
                if official:
                    row[field] = official[-1]
                if fix is not None and fix[field] is not None:
                    row[field] = fix[field]
                    row["corrected"] = True
                elif len(seen) > 1:
                    row["conflicts"].append(field)
            rows.append(row)
        return rows
