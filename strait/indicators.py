"""輔助指標：斷網警示（IODA）、海象（Open-Meteo）、衛星過境（Copernicus 目錄）。"""
import json
from collections import Counter
from datetime import datetime, timedelta

from .parse import TAIPEI

IODA = ("https://api.ioda.inetintel.cc.gatech.edu/v2/outages/alerts?entityType=country&entityCode=TW"
        "&from={start}&until={end}")
MARINE = ("https://marine-api.open-meteo.com/v1/marine?latitude=24.5&longitude=119.8"
          "&daily=wave_height_max&timezone=Asia%2FTaipei&forecast_days=3")
WIND = ("https://api.open-meteo.com/v1/forecast?latitude=24.5&longitude=119.8"
        "&daily=wind_speed_10m_max&timezone=Asia%2FTaipei&forecast_days=3")
COPERNICUS = ("https://catalogue.dataspace.copernicus.eu/odata/v1/Products?$filter="
              "Collection/Name%20eq%20'{name}'%20and%20OData.CSC.Intersects(area=geography'SRID=4326;"
              "POLYGON((119%2023,122%2023,122%2026,119%2026,119%2023))')"
              "&$orderby=ContentDate/Start%20desc&$top=20")
BROWSER = "https://browser.dataspace.copernicus.eu/"
DAYS = 90


def _outages(store, fetch, now):
    url = IODA.format(start=int((now - timedelta(days=DAYS)).timestamp()), end=int(now.timestamp()))
    alerts = json.loads(fetch(url, None))["data"]
    counts = Counter(datetime.fromtimestamp(a["time"], TAIPEI).date() for a in alerts
                     if a.get("level") != "normal")
    today = now.astimezone(TAIPEI).date()
    for back in range(DAYS):
        day = today - timedelta(days=back)
        store.set_metric(day.isoformat(), "斷網警示數", counts.get(day, 0))
    return len(alerts)


def _weather(store, fetch, now):
    today = now.astimezone(TAIPEI).date().isoformat()
    n = 0
    for url, key, metric in ((MARINE, "wave_height_max", "海峽浪高（公尺）"),
                             (WIND, "wind_speed_10m_max", "海峽風速（公里/時）")):
        daily = json.loads(fetch(url, None))["daily"]
        for day, value in zip(daily["time"], daily[key]):
            # 只存今天以前的值；未來是預報
            if value is not None and day <= today:
                store.set_metric(day, metric, value)
                n += 1
    return n


def _satellite(store, fetch, now):
    n = 0
    for name, label in (("SENTINEL-1", "Sentinel-1 雷達"), ("SENTINEL-2", "Sentinel-2 光學")):
        products = json.loads(fetch(COPERNICUS.format(name=name), None))["value"]
        days = sorted({datetime.fromisoformat(p["ContentDate"]["Start"].replace("Z", "+00:00"))
                       .astimezone(TAIPEI).date().isoformat() for p in products})
        for day in days:
            store.add_event("Copernicus", f"{BROWSER}#{name}-{day}",
                            f"{label}影像可查（台灣周邊）", "衛星", day)
            n += 1
    return n


def collect_indicators(store, fetch, now=None):
    now = now or datetime.now(TAIPEI)
    for name, job in (("IODA 斷網警示", _outages), ("Open-Meteo 海象", _weather),
                      ("Copernicus 衛星目錄", _satellite)):
        try:
            n = job(store, fetch, now)
            store.record_health(name, items=n, matched=n)
        except Exception as error:
            store.record_health(name, error=f"{type(error).__name__}: {error}")
