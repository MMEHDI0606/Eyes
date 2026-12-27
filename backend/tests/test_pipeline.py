"""The whole path at the default thresholds: posts -> counts -> spike -> coverage
check -> gap -> lag -> API. Only the network is replaced."""
import asyncio
import csv
import io
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from eyes import app as app_module, config, counter as counter_module, gaps
from eyes.app import app
from eyes.counter import Counter
from eyes.models import Article, CoverageCheck, Mention
from eyes.store import Store

START = datetime(2026, 12, 20, 0, 0, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


class Clock(datetime):
    current = START

    @classmethod
    def now(cls, tz=None):
        return cls.current


@pytest.fixture
def clock(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.setattr(counter_module, "datetime", Clock)
    monkeypatch.setattr(app_module, "datetime", Clock)
    monkeypatch.setattr(Clock, "current", START)
    return Clock


def run_hour(counter, clock, hour, authors):
    """One hour of ingestion on both networks. authors: topic -> network -> count."""
    start = START + hour * HOUR
    for second in range(0, 3600, 30):
        clock.current = start + timedelta(seconds=second)
        for network in ("bluesky", "mastodon"):
            counter.saw(network, clock.current)
    for topic, by_network in authors.items():
        for network, n in by_network.items():
            for i in range(n):
                counter.add(Mention(network, f"{network}-{i}", topic, f"#{topic}", "en",
                                    clock.current, f"https://{network}.example/{topic}/{hour}/{i}",
                                    f"post {i} about #{topic}"))
    clock.current = start + HOUR
    counter.flush(clock.current)


def test_posts_become_a_gap_then_a_lag(clock):
    store = app.state.store = Store(":memory:")
    counter = Counter(store)
    publishers = ["one.example"]

    async def check(display, lang, now):
        articles = [Article("t", f"https://{p}/a", p, now - timedelta(minutes=30))
                    for p in publishers]
        return [CoverageCheck("gdelt", display, "https://search.example/?q=x", now, articles),
                CoverageCheck("rss", display, "", now, [])]

    async def history(tag):
        return [0] * 7

    def evaluate():
        return asyncio.run(gaps.evaluate(store, clock.current, check, history))

    quiet = {"steady": {"bluesky": 60, "mastodon": 8},      # always busy: never a spike
             "rising": {"bluesky": 4}}
    for hour in range(30):
        run_hour(counter, clock, hour, quiet)
        assert evaluate() == []

    spike = quiet | {"rising": {"bluesky": 40, "mastodon": 6},
                     "onenet": {"bluesky": 80},             # one network only
                     "small": {"bluesky": 20, "mastodon": 6}}  # under 30 authors
    run_hour(counter, clock, 30, spike)
    assert evaluate() == []                                  # one window is not enough
    run_hour(counter, clock, 31, spike)
    (gap_id,) = evaluate()

    client = TestClient(app)
    (gap,) = client.get("/api/gaps?state=open_gap").json()["gaps"]
    assert (gap["display"], gap["authors"], gap["networks"], gap["publishers"]) == (
        "#rising", 46, {"bluesky": 40, "mastodon": 6}, 1)
    assert gap["robust_z"] >= config.SPIKE_Z
    detail = client.get(f"/api/gaps/{gap_id}").json()
    assert detail["baseline_median"] == 4.0
    assert [p["authors"] for p in detail["series"][-3:-1]] == [{"bluesky": 40, "mastodon": 6}] * 2
    assert {s["network"] for s in detail["samples"]} == {"bluesky", "mastodon"}
    assert detail["coverage"][0]["query_url"] or detail["coverage"][1]["query_url"]

    publishers += ["two.example", "three.example"]           # coverage arrives
    run_hour(counter, clock, 32, quiet)
    assert evaluate() == [gap_id]
    (lag,) = client.get("/api/gaps?state=lag").json()["gaps"]
    assert lag["lag_hours"] == 0.5 and lag["publishers"] == 3 and lag["spike_ended_at"]
    assert client.get("/api/gaps?state=open_gap").json()["gaps"] == []
    rows = list(csv.DictReader(io.StringIO(client.get("/api/archive.csv").text)))
    assert [(r["display"], r["state"], r["lag_hours"]) for r in rows] == [("#rising", "lag", "0.5")]
