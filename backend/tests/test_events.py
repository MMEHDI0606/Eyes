import asyncio
import copy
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


@pytest.fixture
def net(monkeypatch):
    """Answers by host; a test replaces a body, or puts an exception or response there."""
    answers = {
        "earthquake.usgs.gov": {"features": [quake()]},
        "www.gdacs.org": {"features": [FLOOD]},
        "eonet.gsfc.nasa.gov": {"events": [ICEBERG]},
        "www.who.int": {"value": [MERS]},
        "api.ioda.inetintel.cc.gatech.edu": {"data": [outage()]},
    }

    def handler(request):
        assert request.headers["User-Agent"] == events.USER_AGENT
        answer = answers[request.url.host]
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    monkeypatch.setattr(events, "_transport", httpx.MockTransport(handler))
    return answers


def run(previous=None, now=NOW):
    return asyncio.run(events.refresh(previous, now))


def of(snapshot, source):
    return [e for e in snapshot.events if e.source == source]


def test_every_source_is_parsed(net):
    snapshot = run()
    assert [(s.source, s.ok, s.fetched_at, s.count) for s in snapshot.sources] == [
        (id, True, "2026-12-26T22:00:00Z", 1) for id in ("usgs", "gdacs", "eonet", "who", "ioda")]
    assert {e.source: tuple(e.model_dump(exclude={"source"}).values())
            for e in snapshot.events} == {
        "usgs": ("usgs:us7000u8pv", "earthquake", "M 5.3 - South Sandwich Islands region",
                 "https://earthquake.usgs.gov/earthquakes/eventpage/us7000u8pv",
                 "2026-12-26T21:00:00Z", "South Sandwich Islands region",
                 -58.7072, -25.5328, "M 5.3"),
        "gdacs": ("gdacs:FL1104253", "disaster", "Flood in Indonesia",
                  "https://www.gdacs.org/report.aspx?eventid=1104253&eventtype=FL",
                  "2026-12-25T01:00:00Z", "Indonesia", -7.3032, 110.0044, "Orange alert"),
        "eonet": ("eonet:EONET_5359", "disaster", "Iceberg A76C",
                  "https://worldview.earthdata.nasa.gov/?e=EONET_5359,2026-12-24",
                  "2026-12-24T00:00:00Z", None, -57.58, -20.23, "Sea and Lake Ice, 100 NM^2"),
        "who": ("who:2026-DON638", "outbreak", "Middle East respiratory syndrome (MERS) - China",
                "https://www.who.int/emergencies/disease-outbreak-news/item/2026-DON638",
                "2026-12-10T16:27:18Z", None, None, None, None),
        "ioda": (f"ioda:HN-bgp-{UNIX - 36000}", "internet_outage", "Internet connectivity drop: Honduras",
                 "https://ioda.inetintel.cc.gatech.edu/country/HN",
                 "2026-12-26T12:00:00Z", "Honduras", None, None, "7% below normal"),
    }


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
    snapshot = run()
    assert [e.id for e in snapshot.events] == [f"usgs:q{i}" for i in range(300)]
    assert [s.count for s in snapshot.sources] == [300, 0, 0, 0, 0]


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
