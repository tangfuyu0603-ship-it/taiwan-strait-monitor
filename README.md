# 台海公開情勢監測

[English](README.en.md) | **繁體中文**

把散在各處的台海公開資訊，每小時自動收成一份本機網頁：官方公布的數字、地圖、趨勢、事件清單與每日摘要。

- 只用公開資料：不登入別人的系統、不繞過付費牆或驗證碼。各來源的使用條件不同，見[資料來源與使用條件](#資料來源與使用條件)。
- **不蒐集我國軍隊的位置與部署**；不做目標鎖定或攻擊規劃；不輸出「開戰機率」這類沒有根據的數字。
- 資料分三類：**已確認**（官方公布）、**觀測**（感測器資料）、**推測**（分析結果）。
- 軍機、軍艦常關閉訊號：**沒看到不代表不存在**。
- 個人、非商業用途。資料存在自己的電腦，網頁只開放本機連線。

## 功能

- 國防部每日共機艦數字與趨勢圖
- 地圖：演訓射擊與火箭殘骸公告、飛機與船舶、GPS 干擾、衛星雷達偵測
- 與前 30／90 天平均比較的異常偵測、每日摘要（不使用 AI 模型）
- 事件時間軸（只存標題、連結、日期，保留 90 天）
- 中共軍備消息：從新聞標題挑出新艦下水、服役、新武器亮相（只放標題與連結）
- 軍備頁：中共飛彈、軍艦、軍機、核彈頭數量與和上一版報告的增減（美方估計，一年整理一次）
- 資料源健康狀態：單一來源失敗不影響其他來源

## 運作方式

```
公開來源 ──每小時抓取──> strait/（解析、過濾我國軍事資料）──> data/strait.db
                                                          ├─> data/*.html（本機網頁）
                                                          ├─> data/reports/日期.md
                                                          └─> data/export/*.json
```

## 快速開始

需要 Python 3.10 以上，不需安裝任何套件。

```powershell
py run.py update
```

```powershell
py run.py serve
```

第二個指令之後開 <http://127.0.0.1:8765/map.html>。地圖底圖與程式庫需要網路。

## 安裝版（不用裝 Python）

到 [下載頁](https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor/releases/latest) 下載 `TaiwanStraitMonitor.exe`（Windows），雙擊，按「開啟儀表板」。視窗開著就每小時自己抓，關掉就停。資料放在 `%LOCALAPPDATA%\TaiwanStraitMonitor`。需要金鑰的來源，把 `.env` 放在同一個資料夾。

- 程式沒有付費簽章，Windows 第一次開啟可能跳出 SmartScreen 警告。
- 部分來源限個人非商業使用，請只免費分享。

自己打包：

```powershell
uv run --with pyinstaller==6.22.3 pyinstaller --onefile --windowed --name TaiwanStraitMonitor --add-data "$PWD\strait\map.js;strait" desktop.py
```

## 指令

| 指令 | 作用 |
|---|---|
| `py run.py update` | 抓一次並重新產生網頁 |
| `py run.py watch` | 每小時抓一次，Ctrl+C 結束 |
| `py run.py scheduled` | 給 Windows 工作排程器用：遊戲中跳過，結果寫到 `data\schedule.log` |
| `py run.py serve` | 開本機網頁（只限 127.0.0.1） |
| `py run.py correct 2026-12-24 aircraft=23 navy=6` | 解析錯誤時人工校正 |

網頁：`map.html`（地圖）、`dashboard.html`（趨勢）、`timeline.html`（事件）、`summary.html`（摘要）、`arms.html`（軍備）。

## 設定

都是選填。金鑰放專案根目錄的 `.env`（不會進 git），只送到各自的主機。

| 名稱 | 用途 |
|---|---|
| `GFW_TOKEN` | Global Fishing Watch（免費帳號） |
| `CLOUDFLARE_RADAR_TOKEN` | Cloudflare Radar（免費帳號） |
| 環境變數 `KUNKO_DIR` | 判斷遊戲模式用的 KUNKO 資料夾位置，預設 `..\Kunko-Core` |

自動排程的工作名稱是 `StraitMonitor`（需自行在工作排程器建立）：

```powershell
Disable-ScheduledTask -TaskName StraitMonitor
```

```powershell
Enable-ScheduledTask -TaskName StraitMonitor
```

## 資料來源與使用條件

所有來源都是公開的。「公開」不等於可以任意轉載，所以分開標示。查證日期：2026-12-24～27，條款可能變動。

### ✅ 授權或條款允許這種用法

| 來源 | 使用條件 | 本專案的做法 |
|---|---|---|
| [國防部軍聞社 RSS](https://mna.mnd.gov.tw/K2S/RSS) | 官方 RSS；開放宣告限制重製內文 | 只取數字、標題、連結 |
| [海巡署新聞 RSS](https://www.cga.gov.tw/) | 政府資料開放授權 | 標題與連結 |
| [日本統合幕僚監部](https://www.mod.go.jp/js/press/index.html) | PDL 1.0，註明出處 | 標題與連結 |
| [中央社 RSS](https://www.cna.com.tw/about/rss.aspx) | 個人非商業使用，註明出處 | 數字、標題、連結 |
| [自由時報 RSS](https://service.ltn.com.tw/RSS) | 非商業使用，註明出處 | 數字、標題、連結 |
| [adsb.lol](https://www.adsb.lol/) | ODbL 1.0 | 飛機位置 |
| [adsb.fi](https://adsb.fi)（備援） | 個人非商業，註明並連回 | 飛機位置 |
| [Open Waters AIS](https://openwaters.io/ais/) | 個人使用免費，須標示各上游來源，原始資料不可轉給他人 | 僅本人查看 |
| [Global Fishing Watch](https://globalfishingwatch.org)（Powered by Global Fishing Watch） | CC BY-NC 4.0，非商業 | 雷達偵測與訊號中斷 |
| [Cloudflare Radar](https://radar.cloudflare.com/) | CC BY-NC 4.0，非商業 | 網路流量與中斷 |
| [Open-Meteo](https://open-meteo.com/en/terms) | 非商業免費，CC BY 4.0 | 海象 |
| [Copernicus Data Space](https://dataspace.copernicus.eu/terms-and-conditions) | Sentinel 資料自由開放，註明出處 | 衛星過境日期 |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | ODbL，標示 © OpenStreetMap contributors，不可大量下載圖磚 | 地圖底圖 |
| [美國國防部《中國軍力報告》2026 年版](https://media.defense.gov/2026/Dec/29/2004050646/-1/-1/1/2026-CHINA-MILITARY-POWER-REPORT.PDF) | 美國聯邦政府著作，在美國屬公有領域 | 人工下載，只整理中國的兵力數量並附頁碼 |

Open-Meteo 與 Open Waters 的 `robots.txt` 擋一般爬蟲；本專案是依它們公開的 API 說明呼叫介面，不是爬網頁。

### ⚠️ 公開可讀，但沒有查到明確授權

只存標題、連結、日期或數值，不轉載內文。

| 來源 | 狀況 |
|---|---|
| [中央社主題頁](https://www.cna.com.tw/) | `robots.txt` 允許；網站內容仍有著作權 |
| [USNI News](https://news.usni.org/) RSS | 授權頁讀不到（403） |
| [CSIS AMTI](https://amti.csis.org/)／[ChinaPower](https://chinapower.csis.org/) RSS | 著作權所有，未寫 RSS 使用規定 |
| [中國軍網](http://eng.chinamil.com.cn/)、[中國國防部](http://eng.mod.gov.cn/) 英文版 | 條款未能讀取 |
| [IODA](https://ioda.inetintel.cc.gatech.edu/) | 找不到條款 |
| [GPSJam](https://gpsjam.org/faq) | 沒有授權聲明 |
| [GDELT](https://www.gdeltproject.org/) | 2026-12-24 查過可引用（須註明並連回）；這次沒能重讀 |

### 刻意不用

國防部網站（`robots.txt` 禁止）、中國海事局（回 403）、PLATracker（禁止爬取）、需要付費的服務。

## 測試

```powershell
py -m unittest
```

## 專案結構

| 路徑 | 內容 |
|---|---|
| `run.py` | 指令入口 |
| `strait/` | 抓取、解析、分析、網頁產生 |
| `tests/` | 單元測試 |
| `data/` | 資料庫、網頁、紀錄（不進 git） |

## 已知限制

- 不含中國海事局大部分公告，也沒有 NOTAM。
- RSS 只保留最近幾十則；沒抓到的日子顯示「缺資料」，不補 0。
- 飛機、船舶的分類是依公開欄位推測。
- 航行警告的有效期間是整段起訖，沒有拆出每日時段，請看原文。
- 看不到 KUNKO 網頁上手動開關的遊戲模式。

## 授權

程式碼採用 [MIT 授權](LICENSE)。授權只涵蓋程式碼；抓回來的資料仍依各來源的使用條件。
