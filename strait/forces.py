"""中共兵力數量：美國國防部年度《中國軍力報告》的估計值。

手動整理，新版報告出來時在 REPORTS 加一筆。page 是報告頁面上印的頁碼。只收中國，不收我國。
"""

import re

REPORTS = [
    {
        "edition": "2026 年版",
        "data_year": 2025,
        "url": "https://media.defense.gov/2026/Dec/29/2004050646/-1/-1/1/"
               "2026-CHINA-MILITARY-POWER-REPORT.PDF",
        "groups": [
            {"title": "飛彈", "headline": "洲際 350 枚", "page": 61, "rows": [
                ["洲際（5,500 公里以上）", "350 枚（發射器 550）"],
                ["中遠程（3,000～5,500 公里）", "650 枚（發射器 350）"],
                ["中程（1,000～3,000 公里）", "1,350 枚（發射器 250）"],
                ["短程（300～1,000 公里）", "800 枚（發射器 250）"],
                ["陸射巡弋（1,500 公里以上）", "200 枚（發射器 150）"],
            ]},
            {"title": "軍艦與潛艦", "headline": "航母 3 艘", "page": 60, "rows": [
                ["航空母艦", "3"],
                ["兩棲突擊艦", "4"],
                ["巡洋艦", "10"],
                ["驅逐艦", "52"],
                ["巡防艦", "54"],
                ["輕型護衛艦", "50"],
                ["登陸艦與船塢登陸艦", "46"],
                ["傳統動力攻擊潛艦", "51", "上一版分法不同"],
                ["核動力攻擊潛艦", "12"],
                ["彈道飛彈核潛艦", "7"],
                ["飛彈巡邏艇", "60"],
                ["海警船", "166"],
            ]},
            {"title": "軍機（空軍與海軍航空兵）", "headline": "戰機 2,300 架", "page": 59, "rows": [
                ["戰機（含可作戰教練型）", "2,300"],
                ["戰機（含所有教練型）", "3,100"],
                ["轟炸機與攻擊機", "500"],
                ["運輸機與加油機", "550"],
                ["特種任務機", "300"],
            ]},
            {"title": "核彈頭", "headline": "600 多", "page": 20, "rows": [
                ["庫存核彈頭（報告評估 2030 年目標 1,000 枚）", "600 多", "略增"],
            ]},
        ],
    },
    {
        "edition": "2025 年版",
        "data_year": 2024,
        "url": "https://media.defense.gov/2025/Dec/23/2003849070/-1/-1/1/"
               "ANNUAL-REPORT-TO-CONGRESS-MILITARY-AND-SECURITY-DEVELOPMENTS-INVOLVING-THE-PRC.PDF",
        "groups": [
            {"title": "飛彈", "headline": "洲際 400 枚", "page": 71, "rows": [
                ["洲際（5,500 公里以上）", "400 枚（發射器 550）"],
                ["中遠程（3,000～5,500 公里）", "550 枚（發射器 300）"],
                ["中程（1,000～3,000 公里）", "1,300 枚（發射器 300）"],
                ["短程（300～1,000 公里）", "900 枚（發射器 250）"],
                ["陸射巡弋（1,500 公里以上）", "300 枚（發射器 150）"],
            ]},
            {"title": "軍艦與潛艦", "headline": "航母 3 艘", "page": 70, "rows": [
                ["航空母艦", "3"],
                ["兩棲突擊艦", "3"],
                ["巡洋艦", "8"],
                ["驅逐艦", "42"],
                ["巡防艦", "50"],
                ["輕型護衛艦", "50"],
                ["登陸艦與船塢登陸艦", "58"],
                ["攻擊潛艦", "46"],
                ["核動力攻擊潛艦", "6"],
                ["彈道飛彈核潛艦", "6"],
                ["飛彈巡邏艇", "60"],
                ["海警船", "142"],
            ]},
            {"title": "軍機（空軍與海軍航空兵）", "headline": "戰機 2,200 架", "page": 70, "rows": [
                ["戰機（含可作戰教練型）", "2,200"],
                ["戰機（含所有教練型）", "3,100"],
                ["轟炸機與攻擊機", "550"],
                ["運輸機與加油機", "550"],
                ["特種任務機", "300"],
            ]},
            {"title": "核彈頭", "headline": "600 出頭", "page": 22, "rows": [
                ["庫存核彈頭（報告預估 2030 年超過 1,000 枚）", "600 出頭"],
            ]},
        ],
    },
]


def _count(value):
    return int(re.match(r"[\d,]+", value).group().replace(",", ""))


def _change(row, before):
    if len(row) > 2:  # 數字沒法直接相減的項目，在 REPORTS 裡手寫說明。
        return row[2]
    if row[0] not in before:
        return ""
    diff = _count(row[1]) - _count(before[row[0]])
    if diff == 0:
        return "沒變"
    return f"{'多' if diff > 0 else '少'} {abs(diff):,}"


def latest_forces():
    """最新一版的數字，每列多帶一欄「和上一版比」。"""
    older, latest = sorted(REPORTS, key=lambda report: report["data_year"])[-2:]
    before = {row[0]: row[1] for group in older["groups"] for row in group["rows"]}
    groups = [
        {**group, "rows": [[row[0], row[1], _change(row, before)] for row in group["rows"]]}
        for group in latest["groups"]
    ]
    return {**latest, "compare": older["edition"], "groups": groups}
