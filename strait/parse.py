"""從新聞文字取出國防部「截至上午 6 時」的每日數字。

只認結束在上午 6 時的 24 小時統計；下午的部分統計與多日累計一律不收，
寧可缺一天，也不要把半天的數字當成全天。
"""
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

TAIPEI = timezone(timedelta(hours=8))

_WINDOW = re.compile(
    r"(?:迄|截至|至|到)[^，。；]{0,10}?(?:0600時|0?6時(?!\d))"
    r"|(?:as of|up until|until|by)\s+6(?::00)?\s*a\.?m",
    re.I,
)
_MULTI_DAY = re.compile(r"累計|本週|本周|上週|上周|一週|一周|天來|past week|in total over", re.I)
_PLA = re.compile(r"共機|共艦|解放軍|PLA", re.I)
# 「N架次共機越中線」講的是越線數，不是總數。
_TOTALS = (
    r"共機(?:計)?\s*(\d+)\s*架",
    r"(\d+)\s*架次?\s*共機(?!\s*(?:逾)?越)",
    r"(\d+)\s+(?:sorties of )?(?:PLA|Chinese) (?:military )?aircraft",
)


def missing(row):
    """沒有數字的原因：有抓到官方公告就是公告沒寫，否則是沒抓到。"""
    return "公告沒寫" if row["official_source"] else "缺資料"


@dataclass(frozen=True)
class Report:
    day: date
    aircraft: int | None
    crossed: int | None
    navy: int | None
    official: int | None


def _first(text, *patterns):
    for pattern in patterns:
        found = re.search(pattern, text, re.I)
        if found:
            return int(found.group(1))
    return None


def _report_day(text, window, published):
    local = published.astimezone(TAIPEI)
    named = re.search(r"(\d{1,2})日", window.group(0))
    if named:
        wanted = int(named.group(1))
        for back in range(0, 40):
            candidate = local.date() - timedelta(days=back)
            if candidate.day == wanted:
                return candidate
    if "昨" in window.group(0) or local.hour < 6:
        return local.date() - timedelta(days=1)
    return local.date()


def parse_report(text, published: datetime):
    text = unicodedata.normalize("NFKC", text)
    window = _WINDOW.search(text)
    if not window or not _PLA.search(text) or _MULTI_DAY.search(text):
        return None

    totals = {int(n) for pattern in _TOTALS for n in re.findall(pattern, text, re.I)}
    if len(totals) > 1:  # 同一段文字有兩個總數（例如比較昨天與今天），無法判斷
        return None
    aircraft = totals.pop() if totals else None
    if aircraft is None and re.search(r"未偵獲[^，。]{0,6}共機", text):
        aircraft = 0
    if aircraft is None:
        # 有時只列越線架次（「偵獲5架次共機逾越中線」），該數就是偵獲架次；「其中N架次」不算
        listed = re.search(r"(?:偵獲|、|以及|及)\s*(\d+)\s*架次?\s*共機(?:逾)?越(?:過)?(?:海峽)?中線", text)
        if listed and "偵獲" in text:
            aircraft = int(listed.group(1))
    # 完整清單只列艦船、全文沒提共機：收艦船數字，共機留缺（不推定為 0）
    ships_only = "共機" not in text.replace("共機艦", "") and "架" not in text and re.search(r"偵獲\s*(?:共艦\s*)?\d+\s*艘", text)
    # 中央社「發布共機艦動態」寫法裡的架次只是越中線／侵擾空域的部分，不是當日總數
    partial_list = "共機艦動態" in text and re.search(r"偵獲\s*\d+\s*艘", text)
    if partial_list:
        aircraft = None
    if aircraft is None and not ships_only and not partial_list:
        return None

    return Report(
        day=_report_day(text, window, published),
        aircraft=aircraft,
        crossed=_first(
            text,
            r"逾越[^0-9。；]{0,30}?(\d+)\s*架次",
            r"(\d+)\s*架次(?:共機)?(?:逾)?越",
            r"(\d+) (?:out )?of (?:the )?\d+ sorties crossed",
        ),
        navy=_first(text, r"(\d+)\s*艘次?\s*共艦", r"共艦\s*(\d+)\s*艘",
                    r"(\d+)\s+(?:PLAN|PLA Navy|Chinese naval) (?:vessels|ships)"),
        official=_first(text, r"(\d+)\s*艘次?\s*公務船", r"公務船\s*(\d+)\s*艘",
                        r"(\d+)\s+official (?:ships|vessels)"),
    )
