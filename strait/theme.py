"""所有網頁共用的樣式與導覽列。顏色取自驗證過色盲可辨的參考色盤。"""

STYLE = """
:root{--page:#f4f4f1;--card:#fcfcfb;--ink:#14161a;--ink2:#5b5f66;--line:#e3e2dd;
 --series:#2a78d6;--gap:#e1e0da;--tag:#e8f0fb;--warn:#fff4d6;--warnline:#e0a100;--bad:#b3261e}
@media(prefers-color-scheme:dark){:root{--page:#111112;--card:#1a1a19;--ink:#ececea;--ink2:#a3a3a0;
 --line:#2e2e2c;--series:#3987e5;--gap:#333330;--tag:#1c2c44;--warn:#2b2410;--warnline:#b98700;--bad:#ff8a80}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);
 font:15px/1.65 system-ui,'Segoe UI','Microsoft JhengHei',sans-serif}
.top{position:sticky;top:0;z-index:2;background:var(--card);border-bottom:1px solid var(--line)}
.top div{max-width:1080px;margin:0 auto;padding:12px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.brand{font-weight:700;letter-spacing:.04em;margin-right:auto}
.top a{color:var(--ink2);text-decoration:none;padding:4px 12px;border-radius:999px}
.top a:hover{background:var(--gap)}
.top a[aria-current=page]{background:var(--ink);color:var(--card)}
main{max-width:1080px;margin:0 auto;padding:24px 20px 56px}
h1{font-size:26px;margin:0}h2{font-size:15px;margin:0 0 8px}
.sub{color:var(--ink2);margin:2px 0 20px;font-size:13px}
a{color:var(--series)}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:0 0 16px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:0 0 16px}
.tiles .card{margin:0}
.label{color:var(--ink2);font-size:13px}
.value{font-size:44px;line-height:1.15;font-weight:650}
.value.none{font-size:22px;line-height:50px;color:var(--ink2);font-weight:500}
.delta{font-size:13px;color:var(--ink2)}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:16px;margin:0 0 16px}
.charts .card{margin:0}
@media(max-width:520px){.charts{grid-template-columns:1fr}}
.note{background:var(--warn);border-left:3px solid var(--warnline);border-radius:8px;padding:10px 14px;margin:0 0 16px}
.tag{display:inline-block;background:var(--tag);border-radius:6px;padding:0 8px;font-size:12px;font-weight:600}
.row{padding:8px 0;border-top:1px solid var(--line)}.row:first-of-type{border-top:0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left}
th{color:var(--ink2);font-weight:600;font-size:13px}
summary{cursor:pointer;font-weight:600}
svg{width:100%;height:auto;display:block}
.bar{fill:var(--series)}.gap{fill:var(--gap)}.avg{stroke:var(--ink2);stroke-width:1;stroke-dasharray:4 4}
.grid{stroke:var(--line);stroke-width:1}
svg text{font-size:12px;fill:var(--ink2)}
.bad{color:var(--bad)}
"""

PAGES = (("dashboard.html", "總覽"), ("map.html", "地圖"),
         ("timeline.html", "事件時間軸"), ("summary.html", "每日摘要"), ("arms.html", "軍備"))


def nav(current):
    links = "".join(
        f"<a href='{target}'" + (' aria-current="page"' if target == current else "") + f">{label}</a>"
        for target, label in PAGES)
    return f'<nav class="top"><div><span class="brand">台海公開情勢</span>{links}</div></nav>'


def page(current, title, body):
    return ('<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            f"<title>{title}</title><style>{STYLE}</style></head><body>{nav(current)}<main>{body}</main></body></html>")
