# 台海公開情勢監測

[English](README.en.md) | **繁體中文**

一個 Windows 小程式：每小時自動收集台海的公開資訊，整理成你電腦上的網頁。共機共艦數字、地圖、事件、每日摘要都在同一個地方看。

**[下載最新版](https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor/releases/latest)**（免費，不用安裝 Python，不用註冊）

![總覽頁：當天數字與近 90 天趨勢](images/overview.jpg)

## 使用前請先知道

- **沒看到不代表不存在。** 軍機、軍艦常關閉訊號，地圖上沒有不等於沒有活動。
- **這不是警報系統。** 資料每小時更新一次，緊急狀況請以政府公告為準。
- **不提供「開戰機率」**這類沒有根據的數字。
- **不可用於航行或飛航。** 位置可能有錯、延遲或缺漏。
- **不主動蒐集我國軍隊的位置與部署**，也不做目標鎖定或攻擊規劃。能辨識的國軍機艦會濾掉，但資料來自公開訊號與衛星，無法保證完全沒有。
- 只限個人、非商業使用，因為部分資料來源有這項規定。

## 功能

| 頁面 | 內容 |
|---|---|
| 總覽 | 國防部公布的每日共機、逾越中線、共艦、公務船數字，近 90 天趨勢，各資料來源是否正常 |
| 地圖 | 中國與其他外國的軍方／公務機艦、GPS 干擾、衛星看到但沒報身分的船；可拖曳日期回放 |
| 事件時間軸 | 最近 30 天的官方聲明、報導與研析，只列標題與原文連結 |
| 每日摘要 | 和前 30／90 天平均比較，標出明顯偏離的項目；由固定規則產生，不使用 AI |
| 軍備 | 中共飛彈、軍艦、軍機、核彈頭數量，以及和上一版美國報告的增減 |

資料分成三類，畫面上會標示：

- **已確認**：官方公布
- **觀測**：飛機、船舶或感測器的資料
- **推測**：由程式分析或分類的結果

![軍備頁：數量與和上一版報告的增減](images/arms.jpg)

## 快速開始

需要 64 位元 Windows 和網路連線（在 Windows 11 上測試過）。

1. 到[下載頁](https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor/releases/latest)下載 `TaiwanStraitMonitorSetup.exe`（安裝程式）。不需要另外安裝 Python、編譯器或其他東西。
2. 雙擊執行，勾選要的項目：開始功能表捷徑、桌面捷徑、開機時自動啟動（預設不勾）。不需要系統管理員權限。程式沒有付費簽章，Windows 可能跳出藍色的 SmartScreen 警告；確認檔案是從上面的下載頁取得，再按「其他資訊」→「仍要執行」。
3. 會出現一個小視窗，並自動用瀏覽器打開儀表板。第一次抓資料要等幾分鐘，完成後重新整理網頁。

## 日常使用

- **視窗開著**，每小時自動更新一次；**關掉視窗**就停止。
- 想再看網頁，按視窗上的「開啟儀表板」。
- 安裝時沒勾「開機時自動啟動」的話，要用時再打開。
- **更新版本**：關掉程式，執行新版安裝程式即可，資料會保留。
- **移除**：在 Windows「設定 → 應用程式」解除安裝；勾「刪除已抓到的資料」才會一併刪除資料。
- **不想安裝**：下載頁也有 `TaiwanStraitMonitor.exe`，雙擊就能用。

## 選填：多開兩種資料

不設定也能用。這兩項需要自己申請免費帳號與金鑰：

| 名稱 | 多了什麼 | 申請 |
|---|---|---|
| `GFW_TOKEN` | 地圖上沒報身分的船、突然沒訊號的船 | [Global Fishing Watch](https://globalfishingwatch.org/our-apis/tokens) |
| `CLOUDFLARE_RADAR_TOKEN` | 台灣網路流量與中斷 | [Cloudflare](https://dash.cloudflare.com/profile/api-tokens)（權限選 Account → Radar → Read） |

1. 按 `Win + R`，輸入 `%LOCALAPPDATA%\TaiwanStraitMonitor`，按 Enter。
2. 在這個資料夾建立名為 `.env` 的文字檔（注意不要存成 `.env.txt`），內容如下：

   ```
   GFW_TOKEN=你的金鑰
   CLOUDFLARE_RADAR_TOKEN=你的金鑰
   ```

3. 關掉程式再重新打開。

金鑰等同密碼，不要傳給別人，也不要貼到 GitHub。

## 資料與隱私

- 資料只存在你的電腦：`%LOCALAPPDATA%\TaiwanStraitMonitor`。
- 網頁只有這台電腦打得開（`127.0.0.1`），不會對外開放。
- 程式沒有帳號、廣告或使用統計，也不會把資料傳給作者。
- 程式會直接連到各資料來源；打開地圖時，瀏覽器會連到 OpenStreetMap 和 unpkg 下載底圖與地圖程式。這些網站看得到你的 IP 位址，和平常瀏覽網頁一樣。
- 金鑰只會送到它所屬的服務。

## 常見問題

**網頁是空的，或寫「缺資料」？**
第一次要等幾分鐘。之後仍缺，代表那天沒有抓到；程式不會用 0 代替。「公告沒寫」則是官方公告沒有提到那個項目。

**有些來源顯示失敗？**
個別網站偶爾會拒絕連線或限制次數，其他來源不受影響，下一小時會再試。

**地圖一片空白？**
底圖需要網路，請確認沒有被防火牆或廣告阻擋程式擋住。

**有 Mac 或手機版嗎？**
沒有。Mac／Linux 可以試著從原始碼執行，但沒有測試過。

## 資料來源與使用條件

「公開」不等於可以任意轉載，所以分開標示。查證日期：2026-12-24～27，條款可能變動，使用前請自行確認。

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
| [Open Waters AIS](https://openwaters.io/ais/) | 個人使用免費，須標示各上游來源，原始資料不可轉給他人 | 只在你自己的電腦上顯示 |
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

國防部網站與日本海上保安廳的航行警告（`robots.txt` 禁止）、中國海事局（回 403）、PLATracker（禁止爬取）、需要付費的服務。

## 已知限制

- 不含演訓、航行警告或飛航公告（NOTAM）；地圖上沒有不代表沒有演訓。
- 新聞來源只保留最近的內容，程式沒開的那幾天可能補不回來。
- 軍方／公務機艦是依國籍、類型、名稱等公開欄位推測，可能有誤。
- 位置每小時取樣一次，不是即時，軌跡也很粗略。
- 兵力數量是美方年度估計，由人工整理；兩版報告的算法可能不同，增減不等於實際新增或退役的數量。

## 給開發者

需要 Python 3.10 以上，執行時不需安裝任何套件。

```powershell
git clone https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor.git
cd taiwan-strait-monitor
py run.py update
py run.py serve
```

接著開 <http://127.0.0.1:8765/dashboard.html>。從原始碼執行時，資料放在專案的 `data/`，`.env` 放在專案根目錄；兩者都不會進 git。

| 指令 | 作用 |
|---|---|
| `py run.py update` | 抓一次並重新產生網頁 |
| `py run.py watch` | 每小時抓一次，Ctrl+C 結束 |
| `py run.py serve` | 開本機網頁 |
| `py run.py scheduled` | 抓一次，結果寫到 `data\schedule.log`，適合給 Windows 工作排程器用 |
| `py run.py correct 2026-12-24 aircraft=23 navy=6` | 解析錯誤時人工校正某一天 |
| `py -m unittest` | 執行測試 |

打包成 `.exe`（需要 [uv](https://docs.astral.sh/uv/)），成品在 `dist/`：

```powershell
uv run --with pyinstaller==6.22.3 pyinstaller --onefile --windowed --name TaiwanStraitMonitor --add-data "$PWD\strait\map.js;strait" desktop.py
```

再做安裝程式（需要 [NSIS](https://nsis.sourceforge.io/) 3）：

```powershell
& "${env:ProgramFiles(x86)}\NSIS\makensis.exe" /INPUTCHARSET UTF8 installer.nsi
```

```
公開來源 ──每小時──> strait/（解析、濾掉我國軍事資料）──> strait.db ──> 本機網頁
```

| 路徑 | 內容 |
|---|---|
| `desktop.py` | 安裝版的視窗與自動更新 |
| `run.py` | 指令入口 |
| `installer.nsi` | 安裝程式 |
| `strait/` | 抓取、解析、分析、網頁產生 |
| `tests/` | 單元測試 |

## 授權

程式碼採用 [MIT 授權](LICENSE)。授權只涵蓋程式碼；抓回來的資料仍依各來源的使用條件。
