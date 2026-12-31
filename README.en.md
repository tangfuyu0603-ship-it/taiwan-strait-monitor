# Taiwan Strait Public Situation Monitor

**English** | [繁體中文](README.md)

A small Windows app that collects public information about the Taiwan Strait every hour and turns it into web pages on your own computer: PLA aircraft and ship counts, a map, events and a daily summary in one place.

**[Download the latest version](https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor/releases/latest)** (free, no Python, no sign-up)

> The interface is in Traditional Chinese only. Chinese labels are given in parentheses below.

![Overview page: today's figures and the 90-day trend](images/overview.jpg)

## Read this first

- **Not seeing something does not mean it is not there.** Military aircraft and ships often switch off their signals.
- **This is not a warning system.** Data updates once an hour. In an emergency, follow government announcements.
- **No "probability of war"** or other numbers without a basis.
- **Not for navigation or flight.** Positions can be wrong, late or missing.
- **It does not set out to collect the positions or deployment of Taiwan's own forces**, and does no targeting or attack planning. Recognisable Taiwanese military aircraft and ships are filtered out, but the data comes from public signals and satellites, so this cannot be guaranteed.
- Personal, non-commercial use only, because some data sources require it.

## Features

| Page | Contents |
|---|---|
| Overview (總覽) | Daily figures from Taiwan's defence ministry: PLA aircraft, median line crossings, navy ships and official ships; 90-day trends; status of each data source |
| Map (地圖) | Military/government aircraft and ships of China and other foreign countries, GPS interference, ships seen by satellite that did not identify themselves; drag the date to replay |
| Event timeline (事件時間軸) | Official statements, news and analysis from the last 30 days, as titles with links to the original |
| Daily summary (每日摘要) | Comparison with the previous 30/90-day average, flagging clear deviations; produced by fixed rules, no AI |
| Armaments (軍備) | PLA missiles, ships, aircraft and warheads, with the change from the previous US report |

Data is labelled as one of three kinds:

- **Confirmed (已確認)**: officially published
- **Observed (觀測)**: data from aircraft, ships or sensors
- **Inferred (推測)**: analysed or classified by the program

![Armaments page: counts and change from the previous report](images/arms.jpg)

## Quick start

You need 64-bit Windows and an internet connection (tested on Windows 11).

1. Download `TaiwanStraitMonitorSetup.exe` (the installer) from the [releases page](https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor/releases/latest). You do not need to install Python, a compiler or anything else.
2. Run it and tick what you want: Start menu shortcut, desktop shortcut, start with Windows (off by default). No administrator rights needed. The app is not code-signed, so Windows may show a blue SmartScreen warning. Check that the file came from the page above, then choose "More info" → "Run anyway".
3. A small window appears and the dashboard opens in your browser. The first fetch takes a few minutes; refresh the page when it finishes.

## Daily use

- **While the window is open**, data updates every hour. **Closing the window** stops it.
- To see the pages again, press the button in the window (開啟儀表板, "open dashboard").
- Unless you ticked "Start with Windows", open the app when you want it.
- **Update**: close the app and run the new installer. Your data is kept.
- **Remove**: uninstall from Windows Settings → Apps; collected data is deleted only if you tick that option.
- **Without installing**: the releases page also has `TaiwanStraitMonitor.exe`, which runs on double-click.

## Optional: two more kinds of data

The app works without these. Each needs your own free account and key:

| Name | What it adds | Get one |
|---|---|---|
| `GFW_TOKEN` | Unidentified ships and ships whose signal suddenly stopped, on the map | [Global Fishing Watch](https://globalfishingwatch.org/our-apis/tokens) |
| `CLOUDFLARE_RADAR_TOKEN` | Internet traffic and outages in Taiwan | [Cloudflare](https://dash.cloudflare.com/profile/api-tokens) (permission: Account → Radar → Read) |

1. Press `Win + R`, type `%LOCALAPPDATA%\TaiwanStraitMonitor` and press Enter.
2. In that folder, create a text file named `.env` (make sure it is not saved as `.env.txt`) containing:

   ```
   GFW_TOKEN=your-key
   CLOUDFLARE_RADAR_TOKEN=your-key
   ```

3. Close the app and open it again.

Treat keys like passwords: do not share them or post them on GitHub.

## Data and privacy

- Data is stored only on your computer, in `%LOCALAPPDATA%\TaiwanStraitMonitor`.
- The pages can be opened only from this computer (`127.0.0.1`); nothing is exposed to the network.
- There are no accounts, ads or usage statistics, and nothing is sent to the author.
- The app connects directly to each data source. When you open the map, your browser downloads map tiles from OpenStreetMap and the map library from unpkg. These sites can see your IP address, as with normal browsing.
- Keys are sent only to the service they belong to.

## FAQ

**The page is empty, or says 缺資料 (missing data)?**
The first run takes a few minutes. If it is still missing later, that day could not be fetched; the app never fills in 0. 公告沒寫 means the official notice did not mention that item.

**Some sources show as failed?**
Individual sites sometimes refuse connections or limit requests. Other sources are unaffected, and the app tries again the next hour.

**The map is blank?**
The base map needs the internet. Check that a firewall or ad blocker is not blocking it.

**Is there a Mac or phone version?**
No. On Mac or Linux you can try running from source, but this has not been tested.

## Data sources and conditions

"Public" does not mean free to republish, so sources are marked separately. Checked 2026-12-24 to 27; terms can change, so check them yourself before use.

### ✅ Licence or terms allow this use

| Source | Condition | What this project does |
|---|---|---|
| [MNA (Military News Agency) RSS](https://mna.mnd.gov.tw/K2S/RSS) | Official feed; site notice restricts copying article text | Figures, titles, links only |
| [Coast Guard Administration RSS](https://www.cga.gov.tw/) | Government open data licence | Titles and links |
| [Japan Joint Staff](https://www.mod.go.jp/js/press/index.html) | PDL 1.0, attribution | Titles and links |
| [CNA RSS](https://www.cna.com.tw/about/rss.aspx) | Personal non-commercial, attribution | Figures, titles, links |
| [Liberty Times RSS](https://service.ltn.com.tw/RSS) | Non-commercial, attribution | Figures, titles, links |
| [adsb.lol](https://www.adsb.lol/) | ODbL 1.0 | Aircraft positions |
| [adsb.fi](https://adsb.fi) (fallback) | Personal non-commercial, attribution and link | Aircraft positions |
| [Open Waters AIS](https://openwaters.io/ais/) | Free for personal use; credit upstream sources; no redistribution of raw records | Shown only on your own computer |
| [Global Fishing Watch](https://globalfishingwatch.org) (Powered by Global Fishing Watch) | CC BY-NC 4.0 | Radar detections and AIS gaps |
| [Cloudflare Radar](https://radar.cloudflare.com/) | CC BY-NC 4.0 | Traffic and outages |
| [Open-Meteo](https://open-meteo.com/en/terms) | Free for non-commercial use, CC BY 4.0 | Sea conditions |
| [Copernicus Data Space](https://dataspace.copernicus.eu/terms-and-conditions) | Sentinel data is free and open, attribution | Satellite pass dates |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | ODbL, show © OpenStreetMap contributors, no bulk tile download | Base map |
| [US DoD China Military Power Report, 2026](https://media.defense.gov/2026/Dec/29/2004050646/-1/-1/1/2026-CHINA-MILITARY-POWER-REPORT.PDF) | US federal government work, public domain in the US | Downloaded by hand; only China's force counts, with page numbers |

The `robots.txt` of Open-Meteo and Open Waters blocks generic crawlers; this project calls their documented APIs and does not crawl pages.

### ⚠️ Publicly readable, no clear licence found

Only titles, links, dates or values are stored; no article text.

| Source | Status |
|---|---|
| [CNA topic pages](https://www.cna.com.tw/) | Allowed by `robots.txt`; content is still copyrighted |
| [USNI News](https://news.usni.org/) RSS | Licence page unreadable (403) |
| [CSIS AMTI](https://amti.csis.org/) / [ChinaPower](https://chinapower.csis.org/) RSS | All rights reserved, no RSS rules stated |
| [China Military Online](http://eng.chinamil.com.cn/), [China MOD](http://eng.mod.gov.cn/) (English) | Terms could not be read |
| [IODA](https://ioda.inetintel.cc.gatech.edu/) | No terms found |
| [GPSJam](https://gpsjam.org/faq) | No licence statement |
| [GDELT](https://www.gdeltproject.org/) | Checked 2026-12-24: reuse with attribution and link; not re-read this time |

### Deliberately not used

Taiwan MND website and Japan Coast Guard navigation warnings (`robots.txt` disallows), China MSA (returns 403), PLATracker (scraping forbidden), paid services.

## Known limitations

- Exercises, navigation warnings and aviation notices (NOTAM) are not included; nothing on the map does not mean there is no exercise.
- News feeds keep only recent items, so days when the app was closed may not be recoverable.
- Military/government classification is inferred from public fields such as nationality, type and name, and can be wrong.
- Positions are sampled once an hour. They are not live and tracks are coarse.
- Force counts are annual US estimates compiled by hand. The two reports may count differently, so a change is not the actual number added or retired.

## For developers

Requires Python 3.10 or newer. No packages are needed to run it.

```powershell
git clone https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor.git
cd taiwan-strait-monitor
py run.py update
py run.py serve
```

Then open <http://127.0.0.1:8765/dashboard.html>. When run from source, data goes in the project's `data/` folder and `.env` in the project root; git ignores both.

| Command | What it does |
|---|---|
| `py run.py update` | Fetch once and rebuild the pages |
| `py run.py watch` | Fetch every hour, Ctrl+C to stop |
| `py run.py serve` | Serve the local pages |
| `py run.py scheduled` | Fetch once and log to `data\schedule.log`; suits Windows Task Scheduler |
| `py run.py correct 2026-12-24 aircraft=23 navy=6` | Correct one day by hand when parsing is wrong |
| `py -m unittest` | Run the tests |

Build the `.exe` (needs [uv](https://docs.astral.sh/uv/)); the result is in `dist/`:

```powershell
uv run --with pyinstaller==6.22.3 pyinstaller --onefile --windowed --name TaiwanStraitMonitor --add-data "$PWD\strait\map.js;strait" desktop.py
```

Then build the installer (needs [NSIS](https://nsis.sourceforge.io/) 3):

```powershell
& "${env:ProgramFiles(x86)}\NSIS\makensis.exe" /INPUTCHARSET UTF8 installer.nsi
```

```
public sources ──hourly──> strait/ (parse, drop Taiwan military data) ──> strait.db ──> local pages
```

| Path | Contents |
|---|---|
| `desktop.py` | App window and automatic updates |
| `run.py` | Command entry point |
| `installer.nsi` | Installer |
| `strait/` | Fetching, parsing, analysis, page generation |
| `tests/` | Unit tests |

## License

The code is under the [MIT License](LICENSE). It covers the code only; fetched data stays under each source's terms.
