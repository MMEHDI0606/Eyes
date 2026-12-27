"""World events from open feeds that need no key: earthquakes, disaster alerts, natural
events, disease outbreaks, internet outages, blocked apps, reported fighting and wars."""
import asyncio
import io
import logging
import re
import zipfile
from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import httpx

from .api_models import Event, Events, EventSource
from .store import iso

log = logging.getLogger("eyes.events")

# Some of these services refuse generic or browser user agents.
USER_AGENT = "Eyes/0.1 (+https://github.com/MMEHDI0606/Eyes)"
SOURCE_TIMEOUT = 30.0  # seconds for everything one source needs
MAX_EVENTS = 300

USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"

GDACS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"
# One answer holds at most 100 events and a week has more wildfires than that, so
# wildfires are asked for separately to keep them from pushing out the other hazards.
# Green earthquakes are left out: there are over 100 a week and USGS already lists them.
GDACS_QUERIES = (("EQ", "Orange;Red"),
                 ("TC;FL;VO;DR", "Green;Orange;Red"),
                 ("WF", "Green;Orange;Red"))

EONET_URL = "https://eonet.gsfc.nasa.gov/api/v3/events"
# EONET has no page per event, only JSON. Worldview is NASA's viewer for EONET events.
EONET_PAGE = "https://worldview.earthdata.nasa.gov/?e={id},{day}"

WHO_URL = "https://www.who.int/api/emergencies/diseaseoutbreaknews"
WHO_PAGE = "https://www.who.int/emergencies/disease-outbreak-news/item"

IODA_URL = "https://api.ioda.inetintel.cc.gatech.edu/v2/outages/events"
IODA_PAGE = "https://ioda.inetintel.cc.gatech.edu/country"
IODA_HOURS = 48
# An IODA score is the average drop below normal in percent times the minutes it lasted.
# IODA records routing drops from 1 percent, so both limits below are ours: an average
# drop of 5 percent, and a score of 1000 (a total loss for 10 minutes, 10 percent for 100).
IODA_MIN_DROP = 5.0
IODA_MIN_SCORE = 1000.0
# Dozens of unrelated countries "dropping" in the same minute is a change in what IODA's
# collectors see: on 2026-12-22 at 02:45 UTC it recorded 58 countries at once.
IODA_MAX_SAME_START = 10

OONI_URL = "https://api.ooni.io/api/v1/aggregation"
OONI_COUNTRIES_URL = "https://api.ooni.io/api/_/countries"
OONI_PAGE = "https://explorer.ooni.org/country"
# OONI's tests of apps that governments block: its name for the test, and the app's name.
OONI_TESTS = (("telegram", "Telegram"), ("whatsapp", "WhatsApp"), ("signal", "Signal"),
              ("facebook_messenger", "Facebook Messenger"), ("tor", "Tor"))
OONI_DAYS = 2
# Both limits are ours. A failed test is a sign of blocking and not proof of it, and where
# OONI has few volunteers a single faulty connection can fail every test.
OONI_MIN_TESTS = 30
OONI_MIN_SHARE = 0.5

GDELT_FILE = "https://data.gdeltproject.org/gdeltv2/{stamp}.export.CSV.zip"
GDELT_HOURS = 24
GDELT_EVERY = 900  # seconds between files
# Columns of an event row, counted from 0, in GDELT's Event Codebook 2.0: EventCode,
# EventRootCode, ActionGeo_Type, ActionGeo_FullName, ActionGeo_Lat, ActionGeo_Long, SOURCEURL.
GDELT_CODE, GDELT_ROOT, GDELT_GEO, GDELT_PLACE, GDELT_LAT, GDELT_LON, GDELT_ARTICLE = (
    26, 28, 51, 52, 56, 57, 60)
# CAMEO codes 194 (fighting with artillery and tanks) and 195 (aerial weapons), and
# every code under 20 (mass violence). The wider codes for fighting also hold crime
# reports: in the files of 2026-12-27 they put the United States first with 209 articles,
# and these three put it at 2.
GDELT_CODES = ("194", "195")
GDELT_ROOTS = ("20",)
GDELT_GEO_PLACES = ("3", "4", "5")  # a city or a region, not a whole country
# Articles naming one place. On 2026-12-27 three were enough for London, where one story
# had been misread, and every place with four or more was at war.
GDELT_MIN_REPORTS = 4

WIKIPEDIA_URL = "https://en.wikipedia.org/w/api.php"
WARS_PAGE = "List_of_ongoing_armed_conflicts"
WARS_TABLE = "=== Deaths by country ==="  # the 20 countries with the most deaths, by year

_transport: httpx.AsyncBaseTransport | None = None  # replaced in tests
_gdelt_files: dict[str, list[tuple[str, float, float, str]]] = {}  # file time -> reports read
_wars: dict[str, list[Event]] = {}  # day -> events read that day; the table changes a few times a year


def _time(text: str) -> datetime:
    """An ISO time; the sources mean UTC when they name no zone."""
    t = datetime.fromisoformat(text)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _point(geometry: dict) -> tuple[float | None, float | None]:
    """(lat, lon) of a GeoJSON point; areas have no single position."""
    if geometry["type"] != "Point":
        return None, None
    lon, lat = geometry["coordinates"][:2]
    return lat, lon


async def _get(client: httpx.AsyncClient, url: str, params: dict | None = None) -> dict:
    r = await client.get(url, params=params)
    r.raise_for_status()
    return r.json()


# ---- sources ------------------------------------------------------------------

async def _usgs(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    out = []
    for f in (await _get(client, USGS_URL))["features"]:
        p = f["properties"]
        if p["type"] != "earthquake":
            continue  # the feed also lists explosions
        lat, lon = _point(f["geometry"])
        out.append(Event(
            id=f"usgs:{f['id']}", source="usgs", kind="earthquake", title=p["title"],
            url=p["url"], time=iso(datetime.fromtimestamp(p["time"] / 1000, timezone.utc)),
            place=p["place"], lat=lat, lon=lon, severity=f"M {p['mag']:.1f}"))
    return out


async def _gdacs(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    async def search(hazards: str, levels: str) -> list[dict]:
        r = await client.get(GDACS_URL, params={
            "eventlist": hazards, "alertlevel": levels,
            "fromdate": f"{now - timedelta(days=7):%Y-%m-%d}",
            "todate": f"{now + timedelta(days=1):%Y-%m-%d}"})
        r.raise_for_status()
        return [] if r.status_code == 204 else r.json()["features"]  # 204: no matches

    out = []
    for features in await asyncio.gather(*(search(*q) for q in GDACS_QUERIES)):
        for f in features:
            p = f["properties"]
            lat, lon = _point(f["geometry"])
            out.append(Event(
                id=f"gdacs:{p['eventtype']}{p['eventid']}", source="gdacs", kind="disaster",
                title=p["name"], url=p["url"]["report"],
                # Floods and droughts run for months; todate is the newest observation.
                time=iso(min(_time(p["todate"]), now)),
                place=p["country"] or None, lat=lat, lon=lon,
                severity=f"{p['alertlevel']} alert"))
    return out


async def _eonet(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    out = []
    for e in (await _get(client, EONET_URL, {"status": "open", "days": 7}))["events"]:
        newest = max(e["geometry"], key=lambda g: _time(g["date"]))
        time = iso(_time(newest["date"]))
        lat, lon = _point(newest)
        size = newest["magnitudeValue"]
        out.append(Event(
            id=f"eonet:{e['id']}", source="eonet", kind="disaster", title=e["title"],
            url=EONET_PAGE.format(id=e["id"], day=time[:10]), time=time,
            place=None, lat=lat, lon=lon,
            severity=None if size is None else
            f"{e['categories'][0]['title']}, {size:g} {newest['magnitudeUnit']}"))
    return out


async def _who(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    # The query is spelled out because the service expects a literal "$" in the names.
    body = await _get(client, f"{WHO_URL}?$orderby=PublicationDateAndTime%20desc&$top=20"
                              "&$select=Title,PublicationDateAndTime,ItemDefaultUrl")
    return [Event(
        id=f"who:{item['ItemDefaultUrl'].strip('/')}", source="who", kind="outbreak",
        title=item["Title"], url=WHO_PAGE + item["ItemDefaultUrl"],
        time=iso(_time(item["PublicationDateAndTime"])),
        place=None, lat=None, lon=None, severity=None) for item in body["value"]]


async def _ioda(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    until = int(now.timestamp())
    found = (await _get(client, IODA_URL, {
        "entityType": "country", "from": until - IODA_HOURS * 3600, "until": until,
        "limit": 5000,
        # The telescope counts stray traffic, often a few dozen addresses per country, and
        # reports the same countries as down many times a day.
        "ignoreMethods": "merit-nt.*"}))["data"]
    starts = Counter((o["datasource"], o["start"]) for o in found)
    out = []
    for o in found:
        kind, code = o["location"].split("/")
        if (kind != "country" or o["score"] < IODA_MIN_SCORE
                or o["score"] < IODA_MIN_DROP * o["duration"] / 60
                or starts[o["datasource"], o["start"]] >= IODA_MAX_SAME_START):
            continue
        name = o["location_name"]
        out.append(Event(
            id=f"ioda:{code}-{o['datasource']}-{o['start']}", source="ioda",
            # A drop in measured connectivity, which is often partial.
            kind="internet_outage", title=f"Internet connectivity drop: {name}",
            url=f"{IODA_PAGE}/{code}",
            time=iso(datetime.fromtimestamp(o["start"], timezone.utc)),
            place=name, lat=None, lon=None, severity=f"{o['score'] * 60 / o['duration']:.0f}% below normal",
            country=code))
    return out


async def _ooni(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    days = {"since": f"{now - timedelta(days=OONI_DAYS):%Y-%m-%d}",
            "until": f"{now + timedelta(days=1):%Y-%m-%d}"}
    countries, *answers = await asyncio.gather(
        _get(client, OONI_COUNTRIES_URL),
        *(_get(client, OONI_URL, {"test_name": test, "axis_x": "probe_cc"} | days)
          for test, _ in OONI_TESTS))
    names = {c["alpha_2"]: c["name"] for c in countries["countries"]}
    failing: dict[str, list[tuple[float, str]]] = {}
    for (_, app), answer in zip(OONI_TESTS, answers):
        for row in answer["result"]:
            tests = row["measurement_count"]
            if tests >= OONI_MIN_TESTS:
                share = (row["anomaly_count"] + row["confirmed_count"]) / tests
                if share >= OONI_MIN_SHARE:
                    failing.setdefault(row["probe_cc"], []).append((share, app))
    # A block has no moment of its own: it is dated to the day of the newest tests.
    today = iso(now.replace(hour=0, minute=0, second=0, microsecond=0))
    return [Event(
        id=f"ooni:{code}", source="ooni", kind="blocking",
        title=f"{', '.join(app for _, app in apps)} failing in tests: {names.get(code, code)}",
        url=f"{OONI_PAGE}/{code}", time=today, place=names.get(code, code), lat=None, lon=None,
        severity=f"{max(apps)[0]:.0%} of tests failed", country=code)
        for code, apps in failing.items()]


async def _gdelt(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    # A file is published a few minutes after the quarter hour it is named for.
    newest = int(now.timestamp()) // GDELT_EVERY * GDELT_EVERY - GDELT_EVERY
    stamps = [f"{datetime.fromtimestamp(newest - i * GDELT_EVERY, timezone.utc):%Y%m%d%H%M%S}"
              for i in range(GDELT_HOURS * 3600 // GDELT_EVERY)]
    for stamp in set(_gdelt_files) - set(stamps):
        del _gdelt_files[stamp]
    limit = asyncio.Semaphore(8)

    async def read(stamp: str) -> None:
        async with limit:
            r = await client.get(GDELT_FILE.format(stamp=stamp))
        if r.status_code == 404:  # GDELT leaves out a file now and then
            _gdelt_files[stamp] = []
            return
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            rows = z.read(z.namelist()[0]).decode("utf-8", "replace").split("\n")
        _gdelt_files[stamp] = [
            (f[GDELT_PLACE], float(f[GDELT_LAT]), float(f[GDELT_LON]), f[GDELT_ARTICLE])
            for f in (row.split("\t") for row in rows)
            if len(f) > GDELT_ARTICLE and f[GDELT_GEO] in GDELT_GEO_PLACES and f[GDELT_LAT]
            and f[GDELT_LON] and (f[GDELT_CODE] in GDELT_CODES or f[GDELT_ROOT] in GDELT_ROOTS)]

    # Files read before a failure are kept, so the next refresh asks only for the rest.
    await asyncio.gather(*(read(stamp) for stamp in stamps if stamp not in _gdelt_files))

    # Reports are grouped by the degree of latitude and longitude they fall in.
    cells: dict[tuple[int, int], dict[str, tuple[str, str, float, float]]] = {}
    for stamp in sorted(_gdelt_files):
        for place, lat, lon, article in _gdelt_files[stamp]:
            cells.setdefault((round(lat), round(lon)), {})[article] = (stamp, place, lat, lon)
    out = []
    for cell, reports in cells.items():
        if len(reports) < GDELT_MIN_REPORTS:
            continue
        (place, lat, lon), _ = Counter(r[1:] for r in reports.values()).most_common(1)[0]
        article, (stamp, *_) = max(reports.items(), key=lambda r: r[1][0])
        out.append(Event(
            id=f"gdelt:{cell[0]},{cell[1]}", source="gdelt", kind="conflict",
            title=f"Shelling, air strikes or mass violence reported: {place}", url=article,
            time=iso(datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)),
            place=place, lat=lat, lon=lon, severity=f"{len(reports)} news reports in a day"))
    return out


async def _wikipedia(client: httpx.AsyncClient, now: datetime) -> list[Event]:
    day = f"{now:%Y-%m-%d}"
    if day in _wars:
        return _wars[day]
    api = {"format": "json", "formatversion": 2}
    page = await _get(client, WIKIPEDIA_URL, api | {"action": "parse", "page": WARS_PAGE,
                                                    "prop": "wikitext"})
    table = page["parse"]["wikitext"]
    table = table[table.index(WARS_TABLE):]
    table = table[:table.index("\n|}")]
    # A column of countries and one of deaths for each year, the newest year last.
    year = re.findall(r"^!.*\|\s*(\d{4})", table, re.M)[-1]
    deaths = {}
    for row in table.split("\n|-"):
        cells = [line for line in row.split("\n") if line.startswith("|")]
        name = re.search(r"\{\{\s*flag\s*\|\s*([^|}]+)", cells[-2], re.I) if len(cells) > 1 else None
        count = re.search(r"\{\{\s*nts\s*\|\s*([\d,]+)", cells[-1]) if name else None
        if count:
            deaths[name[1].strip()] = int(count[1].replace(",", ""))
    if not deaths:
        raise ValueError("no country in the table of deaths")
    # The table writes some countries short, as "DR Congo"; a redirect gives the full name.
    found = await _get(client, WIKIPEDIA_URL, api | {"action": "query", "redirects": 1,
                                                     "titles": "|".join(deaths)})
    full = {r["from"]: r["to"] for r in found["query"].get("redirects", [])}
    # A count for a year has no moment of its own: it is dated to the day it was read.
    today = iso(now.replace(hour=0, minute=0, second=0, microsecond=0))
    _wars.clear()
    _wars[day] = [Event(
        id=f"wikipedia:{name}", source="wikipedia", kind="conflict",
        title=f"Deaths in armed conflict in {year}: {full.get(name, name)}",
        url=f"https://en.wikipedia.org/wiki/{WARS_PAGE}#Deaths_by_country", time=today,
        place=full.get(name, name), lat=None, lon=None, severity=f"{count:,} deaths in {year}")
        for name, count in deaths.items()]
    return _wars[day]


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    url: str
    fetch: Callable[[httpx.AsyncClient, datetime], Awaitable[list[Event]]]
    days: int = 7


SOURCES = (
    Source("usgs", "USGS Earthquakes", "https://earthquake.usgs.gov/", _usgs),
    Source("gdacs", "GDACS disaster alerts", "https://www.gdacs.org/", _gdacs),
    Source("eonet", "NASA EONET natural events", "https://eonet.gsfc.nasa.gov/", _eonet),
    # WHO publishes a few items a week, so seven days would often be almost empty.
    Source("who", "WHO Disease Outbreak News",
           "https://www.who.int/emergencies/disease-outbreak-news", _who, days=30),
    Source("ioda", "IODA internet outages", "https://ioda.inetintel.cc.gatech.edu/", _ioda),
    Source("ooni", "OONI blocking measurements", "https://ooni.org/", _ooni),
    Source("gdelt", "GDELT reports of fighting", "https://www.gdeltproject.org/", _gdelt),
    Source("wikipedia", "Wikipedia list of armed conflicts",
           f"https://en.wikipedia.org/wiki/{WARS_PAGE}", _wikipedia),
)


# ---- snapshot -----------------------------------------------------------------

async def _fetch(source: Source, client: httpx.AsyncClient, now: datetime) -> list[Event] | None:
    """The source's events, or None when it could not be read."""
    try:
        async with asyncio.timeout(SOURCE_TIMEOUT):
            return await source.fetch(client, now)
    except (httpx.HTTPError, TimeoutError, zipfile.BadZipFile, ValueError, LookupError,
            TypeError, AttributeError) as e:  # the last four: a body in another shape
        log.info("events: %s failed: %s %s", source.id, type(e).__name__, e)
        return None


async def refresh(previous: Events | None, now: datetime) -> Events:
    """Fetch every source at once. A source that fails keeps what `previous` had."""
    async with httpx.AsyncClient(timeout=SOURCE_TIMEOUT, transport=_transport,
                                 follow_redirects=True,
                                 headers={"User-Agent": USER_AGENT}) as client:
        fetched = await asyncio.gather(*(_fetch(s, client, now) for s in SOURCES))

    kept: dict[str, Event] = {}
    for source, events in zip(SOURCES, fetched):
        if events is None:
            events = [e for e in previous.events if e.source == source.id] if previous else []
        oldest = iso(now - timedelta(days=source.days))
        for e in events:
            if e.time >= oldest:
                kept.setdefault(e.id, e)
    newest = sorted(kept.values(), key=lambda e: e.time, reverse=True)[:MAX_EVENTS]

    counts = Counter(e.source for e in newest)
    before = {s.source: s.fetched_at for s in previous.sources} if previous else {}
    return Events(events=newest, sources=[EventSource(
        source=s.id, name=s.name, url=s.url, ok=events is not None,
        fetched_at=before.get(s.id) if events is None else iso(now),
        count=counts[s.id]) for s, events in zip(SOURCES, fetched)])
