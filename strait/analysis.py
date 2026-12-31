"""基準線異常偵測與每日摘要。只做可驗算的統計，不推估任何事件發生機率。"""
from datetime import date, datetime, timedelta
from statistics import mean, pstdev

from . import features
from .dashboard import CHARTS
from .parse import TAIPEI, missing

WINDOWS = (30, 90)
MIN_DAYS = 14
SIGMA = 2.0
OBSERVED = ("中國海警／公務船", "中國軍艦", "中國調查研究船", "中國軍機")


def series(store):
    """指標名稱 -> {日期: 數值}。沒抓到的日子不列入，不當成零。"""
    result = {label: {r["day"]: r[field] for r in store.daily() if r[field] is not None}
              for field, label in CHARTS}
    if features.WARNINGS:
        warnings = {}
        for w in store.warnings():
            day = datetime.fromisoformat(w["start"]).astimezone(TAIPEI).date().isoformat()
            warnings[day] = warnings.get(day, 0) + 1
        result["航行警告起始數"] = warnings
    # 每天各類的最高同時在場數
    observed = {name: {} for name in OBSERVED}
    for taken_at, category, n in store.count_history():
        day = datetime.fromisoformat(taken_at).astimezone(TAIPEI).date().isoformat()
        for name in OBSERVED:
            observed[name].setdefault(day, 0)
        if category in observed:
            observed[category][day] = max(observed[category][day], n)
    for name, values in observed.items():
        result[f"{name}（觀測）"] = values
    result["斷網警示數"] = store.metric("斷網警示數")
    result["GPS 干擾高度格數"] = store.metric("GPS 干擾高度格數")
    result["網路流量（相對值）"] = store.metric("網路流量（相對值）")
    return result


def anomalies(data):
    """每個指標取最新一天，和它之前 30／90 天比。"""
    found = []
    for metric, values in data.items():
        if not values:
            continue
        day = max(values)
        for window in WINDOWS:
            start = (date.fromisoformat(day) - timedelta(days=window)).isoformat()
            history = [v for d, v in values.items() if start <= d < day]
            item = {"metric": metric, "window": window, "day": day, "value": values[day],
                    "days": len(history), "mean": None, "sigma": None, "alert": False}
            if len(history) >= MIN_DAYS:
                average, spread = mean(history), pstdev(history)
                item["mean"] = round(average, 1)
                if spread:
                    item["sigma"] = round((values[day] - average) / spread, 1)
                    item["alert"] = abs(item["sigma"]) >= SIGMA
                else:  # 基準期完全沒變化，只要不同就列出
                    item["alert"] = values[day] != average
            found.append(item)
    return found


def summary(store, now=None):
    """Markdown 文字；不需要任何 AI 模型。"""
    now = (now or datetime.now(TAIPEI)).astimezone(TAIPEI)
    today = now.date().isoformat()
    since = (now.date() - timedelta(days=1)).isoformat()
    lines = [f"# 台海每日摘要 {today}", "", f"產生時間：{now:%Y-%m-%d %H:%M}（台北）", "", "## 已確認（官方公布）"]

    rows = [r for r in store.daily() if r["day"] >= since]
    if rows:
        row = rows[-1]
        parts = [f"{label} {missing(row) if row[field] is None else row[field]}" for field, label in CHARTS]
        lines.append(f"- 國防部數字（{row['day']}，{'軍聞社' if row['official_source'] else '經媒體轉述'}）：" + "、".join(parts))
    else:
        lines.append("- 國防部每日數字：近兩天沒有抓到（不代表沒有活動）。")
    if features.WARNINGS:
        active = [w for w in store.warnings()
                  if w["listed"] and (not w["end"] or w["end"][:10] >= since)]
        lines.append(f"- 日本發布、仍有效或尚未生效的航行警告：{len(active)} 則")
    official = [e for e in store.events(since) if e["category"] == "官方聲明"]
    lines += [f"- {e['day']} {e['source']}：{e['title']}" for e in official[:12]]

    lines += ["", "## 觀測（感測器資料）"]
    counts = store.counts_latest()
    if counts:
        watched = {k: counts.get(k, 0) for k in OBSERVED}
        lines.append("- 最近一次抓取收到的訊號：" + "、".join(f"{k} {v}" for k, v in watched.items()))
    else:
        lines.append("- 沒有抓到飛機或船舶訊號。")
    for metric in ("海峽浪高（公尺）", "海峽風速（公里/時）", "斷網警示數",
                   "GPS 干擾高度格數", "GPS 干擾中度格數", "網路流量（相對值）"):
        values = store.metric(metric)
        if values:
            day = max(values)
            lines.append(f"- {metric}（{day}）：{values[day]:g}")

    lines += ["", "## 推測（分析結果）"]
    results = anomalies(series(store))
    alerts = [a for a in results if a["alert"] and a["day"] >= since]
    for a in alerts:
        how = f"{a['sigma']:+} 個標準差" if a["sigma"] is not None else "基準期內不曾變化"
        lines.append(f"- 偏離基準：{a['metric']} {a['day']} 為 {a['value']}，"
                     f"前 {a['window']} 天平均 {a['mean']}（{a['days']} 天資料，{how}）")
    if not alerts:
        lines.append("- 沒有指標超過基準線 2 個標準差。")
    short = sorted({a["metric"] for a in results if a["mean"] is None})
    if short:
        lines.append(f"- 資料不足 {MIN_DAYS} 天、尚不能比較：" + "、".join(short))

    news = [e for e in store.events(since) if e["category"] == "報導"]
    if news:
        lines += ["", "## 相關報導（未經本系統查證）"]
        lines += [f"- {e['day']} {e['source']}：{e['title']}" for e in news[:15]]

    lines += ["", "## 限制",
              "- 軍機與軍艦常關閉訊號，沒看到不代表不存在。",
              "- 浪高與風速是氣象模式值，不是實測。",
              "- 偏離基準只表示數量和過去不同，不代表原因或意圖。"]
    if features.WARNINGS:
        lines.append("- 航行警告只含日本發布者。")
    return "\n".join(lines) + "\n"
