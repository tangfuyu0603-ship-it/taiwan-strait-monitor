"""產生單一靜態 HTML 儀表板（不含任何指令碼）。"""
from datetime import date, datetime, timedelta
from html import escape

from .parse import TAIPEI, missing
from .theme import page

CHARTS = (("aircraft", "共機架次"), ("crossed", "逾越中線架次"),
          ("navy", "共艦艘次"), ("official", "公務船艘次"))
LABELS = dict(CHARTS)
WINDOW_DAYS = 90

def _chart(by_day, days, field, title):
    values = [by_day.get(d.isoformat(), {}).get(field) for d in days]
    top = max([v for v in values if v is not None], default=0) or 1
    width, height, step = 520, 190, 484 / max(len(days), 1)
    parts = [f'<div class="card"><h2>{title}</h2>'
             f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{title}">']
    for fraction in (0, 0.5, 1):
        y = 164 - fraction * 144
        parts.append(f'<line class="grid" x1="32" x2="{width}" y1="{y:.0f}" y2="{y:.0f}"/>'
                     f'<text x="26" y="{y + 4:.0f}" text-anchor="end">{top * fraction:g}</text>')
    for i, (day, value) in enumerate(zip(days, values)):
        x, w = 34 + i * step, max(min(step * 0.7, 22), 1)
        if value is None:
            parts.append(f'<rect class="gap" x="{x:.1f}" y="161" width="{w:.1f}" height="3">'
                         f'<title>{day}：{missing(by_day[day]) if day in by_day else "缺資料"}</title></rect>')
        else:
            h = max(value / top * 144, 1)
            parts.append(f'<rect class="bar" x="{x:.1f}" y="{164 - h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="1.5">'
                         f'<title>{day}：{value}</title></rect>')
    recent = [v for v in values[-30:] if v is not None]
    if recent:
        y = 164 - sum(recent) / len(recent) / top * 144
        parts.append(f'<line class="avg" x1="32" x2="{width}" y1="{y:.1f}" y2="{y:.1f}">'
                     f'<title>近 30 天平均 {sum(recent) / len(recent):.1f}</title></line>')
    parts.append(f'<text x="34" y="182">{days[0]:%m/%d}</text>'
                 f'<text x="{width}" y="182" text-anchor="end">{days[-1]:%m/%d}</text></svg></div>')
    return "".join(parts)


def _tiles(rows):
    """最新一天的四個數字，各自和之前 30 天比。"""
    if not rows:
        return ""
    latest = rows[-1]
    start = (date.fromisoformat(latest["day"]) - timedelta(days=30)).isoformat()
    cards = []
    for field, title in CHARTS:
        value = latest[field]
        history = [r[field] for r in rows if start <= r["day"] < latest["day"] and r[field] is not None]
        if value is None:
            body = f'<div class="value none">{missing(latest)}</div><div class="delta">不代表零</div>'
        else:
            body = f'<div class="value">{value}</div>'
            if history:
                average = sum(history) / len(history)
                diff = value - average
                word = "多" if diff > 0 else "少"
                text = (f"比 30 天平均 {average:.0f} {word} {abs(diff):.0f}"
                        if round(diff) else f"和 30 天平均 {average:.0f} 相近")
                body += f'<div class="delta">{text}</div>'
            else:
                body += '<div class="delta">資料不足，尚不能比較</div>'
        cards.append(f'<div class="card"><div class="label">{title}</div>{body}</div>')
    return (f'<p class="sub"><span class="tag">已確認</span> 最新一天：{latest["day"]}（上午 6 時止）</p>'
            f'<section class="tiles">{"".join(cards)}</section>')


def _link(observation):
    url = observation["url"]
    if not url.startswith(("https://", "http://")):
        return escape(observation["source"])
    fetched = datetime.fromisoformat(observation["fetched_at"]).astimezone(TAIPEI)
    return (f'<a href="{escape(url)}" title="{escape(observation["title"])}｜抓取於 {fetched:%m/%d %H:%M}">'
            f'{escape(observation["source"])}</a>')


def _table_row(day, row):
    if row is None:
        return f'<tr><td>{day}</td><td colspan="5">缺資料</td></tr>'
    cells = "".join(f"<td>{'—' if row[f] is None else row[f]}</td>" for f, _ in CHARTS)
    notes = [_link(o) for o in row["links"]]
    if row["corrected"]:
        notes.append("人工校正")
    if row["conflicts"]:
        notes.append('<span class="bad">來源不一致：'
                     + "、".join(LABELS[f] for f in row["conflicts"]) + "</span>")
    return f"<tr><td>{day}</td>{cells}<td>{'、'.join(notes)}</td></tr>"


def _data_section(rows):
    if not rows:
        return '<div class="card">尚無資料。執行抓取後，抓到國防部每日數字才會出現。</div>'
    by_day = {r["day"]: r for r in rows}
    last = date.fromisoformat(rows[-1]["day"])
    first = max(date.fromisoformat(rows[0]["day"]), last - timedelta(days=WINDOW_DAYS - 1))
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    charts = "".join(_chart(by_day, days, f, t) for f, t in CHARTS)
    head = "".join(f"<th>{t}</th>" for _, t in CHARTS)
    body = "".join(_table_row(d.isoformat(), by_day.get(d.isoformat())) for d in reversed(days))
    return (f'{_tiles(rows)}<div class="charts">{charts}</div>'
            f'<details class="card"><summary>每日明細（含來源）</summary><div class="scroll">'
            f"<table><tr><th>日期（上午 6 時止）</th>{head}<th>來源</th></tr>{body}</table></div></details>")


def _traffic_section(values):
    if not values:
        return ""
    last = date.fromisoformat(max(values))
    days = [last - timedelta(days=i) for i in reversed(range(min(WINDOW_DAYS, len(values))))]
    chart = _chart({d: {"v": v} for d, v in values.items()}, days, "v", "台灣網路流量（相對值）")
    return (f'<div class="charts">{chart}</div><p class="sub">期間最大值為 100。資料來自 '
            '<a href="https://radar.cloudflare.com/traffic/tw">Cloudflare Radar</a>（CC BY-NC 4.0）。</p>')


def _observed_section(counts):
    if not counts:
        return "<p>尚無資料。</p>"
    rows = "".join(f"<tr><td>{escape(k)}</td><td>{v}</td></tr>" for k, v in sorted(counts.items()))
    return ("<p>最近一次抓取時，台海周邊收得到訊號的數量（盡量排除我國軍方）。分類屬推測；"
            "沒收到訊號不代表不在場。</p><table><tr><th>類別</th><th>數量</th></tr>" + rows + "</table>")


def _health_section(health):
    if not health:
        return "<p>尚未抓取過。</p>"
    def when(value):
        return datetime.fromisoformat(value).astimezone(TAIPEI).strftime("%m/%d %H:%M") if value else "從未"

    body = "".join(
        f"<tr><td>{escape(h['name'])}</td>"
        + (f'<td class="bad">失敗：{escape(h["error"])}</td>' if h["error"] else "<td>正常</td>")
        + f"<td>{when(h['last_success'])}</td><td>{h['items']}</td><td>{h['matched']}</td></tr>"
        for h in health)
    return ("<table><tr><th>來源</th><th>狀態</th><th>最後成功</th><th>讀到則數</th>"
            f"<th>採用則數</th></tr>{body}</table>")


def _missing_notice(store, now):
    labels = dict(CHARTS)
    lines = []
    for m in store.misses((now.date() - timedelta(days=2)).isoformat()):
        what = "、".join(labels[f] for f in m["fields"].split(","))
        said = f"{what}可能沒抓到，請看原文" if m["unparsed"] else f"軍聞社公告沒寫{what}（不代表零）"
        lines.append(f'<p class="note">注意：{m["day"]} {said}　<a href="{escape(m["url"])}">原文</a></p>')
    return "".join(lines)


def render(store):
    now = datetime.now(TAIPEI)
    body = (
        f'<h1>總覽</h1><p class="sub">產生時間 {now:%Y-%m-%d %H:%M}（台北）</p>'
        f'{_missing_notice(store, now)}'
        '<p class="note">限制：軍機、軍艦常關閉訊號，沒看到不代表不存在。「公告沒寫」是官方公告沒提到、「缺資料」是沒抓到，都不代表零。</p>'
        f"{_data_section(store.daily())}"
        f"{_traffic_section(store.metric('網路流量（相對值）'))}"
        f'<div class="card"><h2><span class="tag">觀測</span> 飛機與船舶</h2><div class="scroll">{_observed_section(store.counts_latest())}</div></div>'
        f'<details class="card"><summary>資料源健康狀態</summary><div class="scroll">{_health_section(store.health())}</div></details>'
        '<p class="sub">數字來源：優先取自國防部軍聞社官方 RSS；軍聞社沒有的日子才用新聞媒體轉述（見每日明細）。虛線是近 30 天平均。</p>')
    return page("dashboard.html", "台海公開情勢", body)
