"""事件時間軸、每日摘要與軍備三個靜態頁面（不含指令碼）。外部文字一律跳脫。"""
from datetime import datetime, timedelta
from html import escape

from .analysis import summary
from .events import is_arms
from .forces import latest_forces
from .parse import TAIPEI
from .theme import page

def render_timeline(store, now=None):
    now = now or datetime.now(TAIPEI)
    events = store.events((now - timedelta(days=30)).date().isoformat())
    parts, current = [], None
    for e in events:
        if e["day"] != current:
            parts.append("</section>" if current else "")
            current = e["day"]
            parts.append(f'<section class="card"><h2>{escape(current)}</h2>')
        title = escape(e["title"])
        if e["url"].startswith(("https://", "http://")):
            title = f'<a href="{escape(e["url"])}" rel="noreferrer">{title}</a>'
        fetched = datetime.fromisoformat(e["fetched_at"]).astimezone(TAIPEI)
        parts.append(f'<div class="row"><span class="tag">{escape(e["category"])}</span> {title}<br>'
                     f'<small class="label">{escape(e["source"])}　抓取 {fetched:%m/%d %H:%M}</small></div>')
    parts.append("</section>" if current else '<div class="card">尚無資料。</div>')
    note = ('<h1>事件時間軸</h1><p class="sub">最近 30 天</p><p class="note">「官方聲明」是該國政府或軍方的說法，不代表已查證；'
            "「報導」「研析」是第三方內容。解放軍官網沒有附日期，列的是第一次抓到的日期。</p>")
    return page("timeline.html", "事件時間軸", note + "".join(parts))


def _markdown(text):
    """只處理摘要用到的幾種行：章節標題、清單、一般文字。每一章一張卡片。"""
    out, open_card = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            out.append(("</section>" if open_card else "") + f'<section class="card"><h2>{escape(line[3:])}</h2>')
            open_card = True
        elif line.startswith("- "):
            out.append(f'<div class="row">{escape(line[2:])}</div>')
        elif line and not line.startswith("# "):
            out.append(f'<p class="sub">{escape(line)}</p>')
    return "".join(out) + ("</section>" if open_card else "")


def render_summary(store, now=None):
    return page("summary.html", "每日摘要", "<h1>每日摘要</h1>" + _markdown(summary(store, now=now)))


def render_arms(store, now=None):
    now = now or datetime.now(TAIPEI)
    forces = latest_forces()
    source = (f'<a href="{escape(forces["url"])}" rel="noreferrer">'
              f'美國國防部《中國軍力報告》{escape(forces["edition"])}</a>')
    parts = [f'<h1>中共軍備</h1><p class="note">{forces["data_year"]} 年底美方估計，不是即時數字。'
             f'增減是和 {escape(forces["compare"])}比，兩版算法可能不同。</p>']
    for group in forces["groups"]:
        rows = "".join(
            f'<div class="row">{escape(name)}：<b>{escape(value)}</b>'
            + (f' <small class="label">{escape(change)}</small>' if change else "") + "</div>"
            for name, value, change in group["rows"])
        parts.append(f'<section class="card"><h2>{escape(group["title"])}</h2>{rows}'
                     f'<small class="label">{source} 第 {group["page"]} 頁</small></section>')
    news = [e for e in store.events((now - timedelta(days=90)).date().isoformat()) if is_arms(e["title"])][:10]
    rows = ""
    for e in news:
        title = escape(e["title"])
        if e["url"].startswith(("https://", "http://")):
            title = f'<a href="{escape(e["url"])}" rel="noreferrer">{title}</a>'
        rows += f'<div class="row">{title}<br><small class="label">{escape(e["day"])}　{escape(e["source"])}</small></div>'
    parts.append('<section class="card"><h2>軍備消息（未經查證）</h2>'
                 + (rows or "還沒收到新艦下水、服役或新武器亮相的消息。") + "</section>")
    return page("arms.html", "中共軍備", "".join(parts))
