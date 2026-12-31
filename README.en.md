# Taiwan Strait Public Situation Monitor

**English** | [繁體中文](README.md)

Collects public information about the Taiwan Strait every hour into a local web page: officially published figures, a map, trends, an event list and a daily summary. The interface is in Traditional Chinese only.

- Public data only: no logging into other people's systems, no bypassing paywalls or CAPTCHAs. Each source has its own conditions, see [Data sources and conditions](#data-sources-and-conditions).
- **It does not collect the positions or deployment of Taiwan's own forces.** No targeting or attack planning, and no unfounded numbers such as a "probability of war".
- Data is split into **confirmed** (officially published), **observed** (sensor data) and **inferred** (analysis).
- Military aircraft and ships often switch off their signals: **not seeing them does not mean they are not there.**
- Personal, non-commercial use. Data stays on your computer and the web server only listens locally.

## Features

- Daily PLA aircraft and vessel figures from Taiwan's defence ministry, with trend charts
- Map: exercise and rocket-debris warnings, aircraft and ships, GPS interference, satellite radar detections
- Anomaly detection against the previous 30/90-day average, and a daily summary (no AI model)
- Event timeline (title, link and date only, kept 90 days)
- PLA weapons news: headlines about launches, commissioning and unveilings (titles and links only)
- Armaments page: PLA missiles, ships, aircraft and warheads, with the change from the previous report (US estimates, updated yearly by hand)
- Source health status: one failing source does not stop the others

## How it works

```
public sources ──hourly──> strait/ (parse, drop Taiwan military data) ──> data/strait.db
                                                                        ├─> data/*.html (local pages)
                                                                        ├─> data/reports/<date>.md
                                                                        └─> data/export/*.json
```

## Quick start

Requires Python 3.10 or newer. No packages to install.

```powershell
py run.py update
```

```powershell
py run.py serve
```

Then open <http://127.0.0.1:8765/map.html>. The base map and map library need an internet connection.

## Standalone app (no Python needed)

Download `TaiwanStraitMonitor.exe` (Windows) from the [releases page](https://github.com/tangfuyu0603-ship-it/taiwan-strait-monitor/releases/latest), double-click it and press the open-dashboard button (the window is in Chinese: 開啟儀表板). While the window is open it fetches every hour. Data lives in `%LOCALAPPDATA%\TaiwanStraitMonitor`; put `.env` there for sources that need keys.

- The program is not code-signed, so Windows may show a SmartScreen warning on first run.
- Some sources are for personal, non-commercial use only, so share it free of charge.

Build it yourself:

```powershell
uv run --with pyinstaller==6.22.3 pyinstaller --onefile --windowed --name TaiwanStraitMonitor --add-data "$PWD\strait\map.js;strait" desktop.py
```

## Commands

| Command | What it does |
|---|---|
| `py run.py update` | Fetch once and rebuild the pages |
| `py run.py watch` | Fetch every hour, Ctrl+C to stop |
| `py run.py scheduled` | For Windows Task Scheduler: skips while a game is running, logs to `data\schedule.log` |
| `py run.py serve` | Serve the local pages (127.0.0.1 only) |
| `py run.py correct 2026-12-24 aircraft=23 navy=6` | Manual correction when parsing is wrong |

Pages: `map.html` (map), `dashboard.html` (trends), `timeline.html` (events), `summary.html` (summary), `arms.html` (armaments).

## Settings

All optional. Keys go in `.env` in the project root (ignored by git) and are only sent to their own hosts.

| Name | Purpose |
|---|---|
| `GFW_TOKEN` | Global Fishing Watch (free account) |
| `CLOUDFLARE_RADAR_TOKEN` | Cloudflare Radar (free account) |
| Environment variable `KUNKO_DIR` | KUNKO folder used to detect game mode, default `..\Kunko-Core` |

The scheduled task is named `StraitMonitor` (create it yourself in Task Scheduler):

```powershell
Disable-ScheduledTask -TaskName StraitMonitor
```

```powershell
Enable-ScheduledTask -TaskName StraitMonitor
```

## Data sources and conditions

Every source is public. "Public" does not mean free to republish, so they are marked separately. Checked 2026-12-24 to 27; terms can change.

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
| [Open Waters AIS](https://openwaters.io/ais/) | Free for personal use; credit upstream sources; no redistribution of raw records | Viewed by the owner only |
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

Taiwan MND website (`robots.txt` disallows), China MSA (returns 403), PLATracker (scraping forbidden), paid services.

## Tests

```powershell
py -m unittest
```

## Layout

| Path | Contents |
|---|---|
| `run.py` | Command entry point |
| `strait/` | Fetching, parsing, analysis, page generation |
| `tests/` | Unit tests |
| `data/` | Database, pages, logs (ignored by git) |

## Known limitations

- Most China MSA notices and all NOTAMs are missing.
- RSS feeds keep only recent items; missed days show as missing data, never 0.
- Aircraft and ship classification is inferred from public fields.
- Warning validity is the whole start-to-end range, without daily time slots; read the original notice.
- A game mode toggled manually on the KUNKO site is not detected.

## License

The code is under the [MIT License](LICENSE). It covers the code only; fetched data stays under each source's terms.
