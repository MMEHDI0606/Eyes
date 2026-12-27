import asyncio
import copy
import io
import zipfile
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from eyes import events

NOW = datetime(2026, 12, 26, 22, 0, tzinfo=timezone.utc)
UNIX = int(NOW.timestamp())


def quake(id="us7000u8pv", at=NOW - timedelta(hours=1), type="earthquake"):
    return {"type": "Feature", "id": id, "properties": {
        "mag": 5.3, "place": "South Sandwich Islands region", "type": type,
        "time": int(at.timestamp() * 1000), "title": "M 5.3 - South Sandwich Islands region",
        "url": f"https://earthquake.usgs.gov/earthquakes/eventpage/{id}"},
        "geometry": {"type": "Point", "coordinates": [-25.5328, -58.7072, 116.606]}}


FLOOD = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [110.0044, -7.3032]},
         "properties": {
             "eventtype": "FL", "eventid": 1104253, "name": "Flood in Indonesia",
             "alertlevel": "Orange", "country": "Indonesia",
             "fromdate": "2026-10-24T01:00:00", "todate": "2026-12-25T01:00:00",
             "url": {"report": "https://www.gdacs.org/report.aspx?eventid=1104253&eventtype=FL"}}}

ICEBERG = {"id": "EONET_5359", "title": "Iceberg A76C",
           "categories": [{"id": "seaLakeIce", "title": "Sea and Lake Ice"}],
           "geometry": [
               {"magnitudeValue": 100.0, "magnitudeUnit": "NM^2", "type": "Point",
                "date": "2026-12-24T00:00:00Z", "coordinates": [-20.23, -57.58]},
               {"magnitudeValue": 112.0, "magnitudeUnit": "NM^2", "type": "Point",
                "date": "2021-05-28T00:00:00Z", "coordinates": [-57.04, -75.57]}]}

MERS = {"ItemDefaultUrl": "/2026-DON638", "PublicationDateAndTime": "2026-12-10T16:27:18Z",
        "Title": "Middle East respiratory syndrome (MERS) - China"}


def outage(code="HN", name="Honduras", hours=10, percent=6.7, start=UNIX - 36000):
    return {"location": f"country/{code}", "location_name": name, "start": start,
            "duration": hours * 3600, "datasource": "bgp", "score": percent * hours * 60}


def measured(code, failed, run):
    return {"probe_cc": code, "anomaly_count": failed - 5, "confirmed_count": 5,
            "failure_count": 0, "ok_count": run - failed, "measurement_count": run}


def ooni(request):
    if request.url.path == "/api/_/countries":
        return httpx.Response(200, json={"countries": [{"alpha_2": "XA", "name": "Aland"}]})
    return httpx.Response(200, json={"result": {
        "telegram": [measured("XA", 45, 50), measured("XB", 29, 29), measured("XC", 49, 100)],
        "signal": [measured("XA", 30, 60)]}.get(request.url.params["test_name"], [])})


def report(article, code="195", root="19", geo="4", place="Port Town, Region, Country",
           lat="10.2", lon="20.4"):
    row = [""] * 61
    for column, value in ((events.GDELT_CODE, code), (events.GDELT_ROOT, root),
                          (events.GDELT_GEO, geo), (events.GDELT_PLACE, place),
                          (events.GDELT_LAT, lat), (events.GDELT_LON, lon),
                          (events.GDELT_ARTICLE, f"https://news.example/{article}")):
        row[column] = value
    return "\t".join(row)


def gdelt_file(*rows):
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as z:
        z.writestr("events.CSV", "\n".join(rows) + "\n")
    return body.getvalue()


FIGHTING = gdelt_file(
    report(1), report(2), report(2), report(3, code="202", root="20"), report(4, lat="10.4"),
    report(5, code="193"), report(6, geo="1"), report(7, lat="", lon=""),
    *(report(n, place="Other Town, Country", lat="40", lon="50") for n in (8, 9, 10)))


# The table as the page writes it: a pair of cells for each year, the newest year last.
WARS = """== Conflict deaths ==
=== Deaths by country ===
{| class="wikitable"
|+Fatalities related to armed conflict, by country
|-
! rowspan="2" | Rank
!  colspan="2" style="text-align: center;" |2024{{efn|name="basedACLED"}}
!  colspan="2" style="text-align: center;" |2025{{efn|name="basedACLED"}}
|-
!Country!!Deaths
!Country!!Deaths
|-
|align=center|1
|{{flagicon image|Flag of Elsewhere.svg}} [[Elsewhere]]
|{{DecreasePositive}}{{nts|73,583}}
|{{flag|DR Congo}}
|{{IncreaseNegative}}{{nts|7,391}}+<ref name="acled"/>
|}
== See also ==
{{flag|Not in the table}} {{nts|5}}
"""


def wikipedia(request):
    if request.url.params["action"] == "parse":
        return {"parse": {"title": "List of ongoing armed conflicts", "wikitext": WARS}}
    assert request.url.params["titles"] == "DR Congo"
    return {"query": {"redirects": [{"from": "DR Congo", "to": "Democratic Republic of the Congo"}]}}


@pytest.fixture
def net(monkeypatch):
    """Answers by host; a test replaces a body, or puts an exception, a response or a
    function of the request there."""
    answers = {
        "earthquake.usgs.gov": {"features": [quake()]},
        "www.gdacs.org": {"features": [FLOOD]},
        "eonet.gsfc.nasa.gov": {"events": [ICEBERG]},
        "www.who.int": {"value": [MERS]},
        "api.ioda.inetintel.cc.gatech.edu": {"data": [outage()]},
        "api.ooni.io": ooni,
        "data.gdeltproject.org": lambda request: httpx.Response(200, content=FIGHTING),
        "en.wikipedia.org": wikipedia,
    }

    def handler(request):
        assert request.headers["User-Agent"] == events.USER_AGENT
        answer = answers[request.url.host]
        if callable(answer):
            answer = answer(request)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    monkeypatch.setattr(events, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(events, "_gdelt_files", {})
    monkeypatch.setattr(events, "_wars", {})
    return answers


def run(previous=None, now=NOW):
    return asyncio.run(events.refresh(previous, now))


def of(snapshot, source):
    return [e for e in snapshot.events if e.source == source]


def test_every_source_is_parsed(net):
    snapshot = run()
    assert [(s.source, s.ok, s.fetched_at, s.count) for s in snapshot.sources] == [
        (id, True, "2026-12-26T22:00:00Z", 1)
        for id in ("usgs", "gdacs", "eonet", "who", "ioda", "ooni", "gdelt", "wikipedia")]
    assert {e.source: tuple(e.model_dump(exclude={"source"}).values())
            for e in snapshot.events} == {
        "usgs": ("usgs:us7000u8pv", "earthquake", "M 5.3 - South Sandwich Islands region",
                 "https://earthquake.usgs.gov/earthquakes/eventpage/us7000u8pv",
                 "2026-12-26T21:00:00Z", "South Sandwich Islands region",
                 -58.7072, -25.5328, "M 5.3", None),
        "gdacs": ("gdacs:FL1104253", "disaster", "Flood in Indonesia",
                  "https://www.gdacs.org/report.aspx?eventid=1104253&eventtype=FL",
                  "2026-12-25T01:00:00Z", "Indonesia", -7.3032, 110.0044, "Orange alert", None),
        "eonet": ("eonet:EONET_5359", "disaster", "Iceberg A76C",
                  "https://worldview.earthdata.nasa.gov/?e=EONET_5359,2026-12-24",
                  "2026-12-24T00:00:00Z", None, -57.58, -20.23, "Sea and Lake Ice, 100 NM^2", None),
        "who": ("who:2026-DON638", "outbreak", "Middle East respiratory syndrome (MERS) - China",
                "https://www.who.int/emergencies/disease-outbreak-news/item/2026-DON638",
                "2026-12-10T16:27:18Z", None, None, None, None, None),
        "ioda": (f"ioda:HN-bgp-{UNIX - 36000}", "internet_outage", "Internet connectivity drop: Honduras",
                 "https://ioda.inetintel.cc.gatech.edu/country/HN",
                 "2026-12-26T12:00:00Z", "Honduras", None, None, "7% below normal", "HN"),
        # XB had too few tests and XC too few failing; Signal is at exactly half.
        "ooni": ("ooni:XA", "blocking", "Telegram, Signal failing in tests: Aland",
                 "https://explorer.ooni.org/country/XA", "2026-12-26T00:00:00Z", "Aland",
                 None, None, "90% of tests failed", "XA"),
        # Four articles name the first place: small arms, a whole country and a row with
        # no position do not count, and three articles are too few for the other place.
        "gdelt": ("gdelt:10,20", "conflict",
                  "Shelling, air strikes or mass violence reported: Port Town, Region, Country",
                  "https://news.example/1", "2026-12-26T21:45:00Z",
                  "Port Town, Region, Country", 10.2, 20.4, "4 news reports in a day", None),
        # The newest year's pair of cells, under the name the short one redirects to.
        "wikipedia": ("wikipedia:DR Congo", "conflict",
                      "Deaths in armed conflict in 2025: Democratic Republic of the Congo",
                      "https://en.wikipedia.org/wiki/List_of_ongoing_armed_conflicts#Deaths_by_country",
                      "2026-12-26T00:00:00Z", "Democratic Republic of the Congo", None, None,
                      "7,391 deaths in 2025", None),
    }


def test_the_list_of_wars_is_read_once_a_day_and_fails_when_its_table_is_gone(net):
    asked = []

    def page(request):
        asked.append(request.url.params["action"])
        return wikipedia(request)

    net["en.wikipedia.org"] = page
    first = run()
    later = run(first, NOW + timedelta(hours=1))
    assert (asked, of(later, "wikipedia")) == (["parse", "query"], of(first, "wikipedia"))

    net["en.wikipedia.org"] = {"parse": {"wikitext": WARS.replace("{{flag|DR Congo}}", "[[DR Congo]]")}}
    next_day = run(later, NOW + timedelta(days=1))
    assert (next_day.sources[7].ok, of(next_day, "wikipedia")) == (False, of(first, "wikipedia"))


def test_gdelt_files_are_read_once_and_a_missing_one_is_no_failure(net):
    asked = []

    def files(request):
        asked.append(request.url.path)
        missing = request.url.path.endswith("/20261226214500.export.CSV.zip")
        return httpx.Response(404) if missing else httpx.Response(200, content=FIGHTING)

    net["data.gdeltproject.org"] = files
    first = run()
    assert (first.sources[6].ok, len(of(first, "gdelt")), len(asked)) == (True, 1, 96)
    assert of(first, "gdelt")[0].time == "2026-12-26T21:30:00Z"
    run(first, NOW + timedelta(minutes=15))
    assert asked[96:] == ["/gdeltv2/20261226220000.export.CSV.zip"]


@pytest.mark.parametrize("failure", [
    httpx.ReadTimeout("slow"), httpx.Response(503), httpx.Response(200, text="<html>"),
    {"features": None}, []])
def test_failed_source_keeps_its_previous_events(net, failure):
    first = run()
    net["www.gdacs.org"] = failure
    later = run(first, NOW + timedelta(hours=1))
    assert [s.source for s in later.sources if not s.ok] == ["gdacs"]
    gdacs = later.sources[1]
    assert (gdacs.fetched_at, gdacs.count) == ("2026-12-26T22:00:00Z", 1)
    assert of(later, "gdacs") == of(first, "gdacs")
    assert later.sources[0].fetched_at == "2026-12-26T23:00:00Z"

    alone = run()
    assert (alone.sources[1].fetched_at, of(alone, "gdacs")) == (None, [])


def test_slow_source_is_cut_off(net, monkeypatch):
    async def hang(client, now):
        await asyncio.sleep(60)

    monkeypatch.setattr(events, "SOURCE_TIMEOUT", 0.05)
    monkeypatch.setattr(events, "SOURCES", (events.Source("usgs", "USGS", "", hang),))
    assert [s.ok for s in run().sources] == [False]


def test_gdacs_without_matches_is_not_a_failure(net):
    net["www.gdacs.org"] = httpx.Response(204)
    assert (run().sources[1].ok, run().sources[1].count) == (True, 0)


def test_events_older_than_the_window_are_dropped(net):
    net["earthquake.usgs.gov"] = {"features": [
        quake("in", NOW - timedelta(days=7)), quake("out", NOW - timedelta(days=7, seconds=1))]}
    old_ice = copy.deepcopy(ICEBERG)
    old_ice["geometry"][0]["date"] = "2026-12-01T00:00:00Z"
    net["eonet.gsfc.nasa.gov"] = {"events": [old_ice]}
    net["www.who.int"] = {"value": [
        MERS, MERS | {"ItemDefaultUrl": "/old", "PublicationDateAndTime": "2026-11-20T00:00:00Z"}]}
    snapshot = run()
    assert [e.id for e in of(snapshot, "usgs")] == ["usgs:in"]
    assert of(snapshot, "eonet") == []
    assert [e.id for e in of(snapshot, "who")] == ["who:2026-DON638"]  # 16 days old

    net["earthquake.usgs.gov"] = httpx.Response(503)
    assert of(run(snapshot, NOW + timedelta(days=1)), "usgs") == []  # kept events age out too


def test_newest_300_without_duplicates(net):
    quakes = [quake(f"q{i}", NOW - timedelta(minutes=i)) for i in range(350)]
    net["earthquake.usgs.gov"] = {"features": quakes[::-1] + quakes[:20]}
    net["data.gdeltproject.org"] = httpx.Response(404)
    snapshot = run()
    assert [e.id for e in snapshot.events] == [f"usgs:q{i}" for i in range(300)]
    assert [s.count for s in snapshot.sources] == [300, 0, 0, 0, 0, 0, 0, 0]


def test_explosions_are_not_earthquakes(net):
    net["earthquake.usgs.gov"] = {"features": [quake(type="mining explosion")]}
    assert of(run(), "usgs") == []


def test_small_and_simultaneous_outages_are_left_out(net):
    net["api.ioda.inetintel.cc.gatech.edu"] = {"data": [
        outage(),
        outage("NG", "Nigeria", hours=125, percent=1.4),  # long but tiny
        outage("VE", "Venezuela", hours=1, percent=10),   # short
        *(outage(f"X{i}", percent=12, start=UNIX - 50000) for i in range(10))]}
    assert [e.place for e in of(run(), "ioda")] == ["Honduras"]
