import csv
import io
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from eyes import config
from eyes.app import app
from eyes.models import Article, CoverageCheck, Mention, OPEN_GAP
from eyes.store import Store


def seeded_client() -> tuple[TestClient, int]:
    """The app without its lifespan, so no ingestion starts."""
    s = app.state.store = Store(":memory:")
    now = datetime.now(timezone.utc)
    current = config.bucket_start(now)
    for b in config.previous_buckets(current, 30):
        for n in ("bluesky", "mastodon"):
            s.mark_observed(b, n, config.WINDOW_SECONDS, 100)
        s.upsert_count(b, "bluesky", "tag", "#Tag", "en", 2)
    last = config.previous_buckets(current, 1)[0]
    s.upsert_count(last, "bluesky", "tag", "#Tag", "en", 50)
    s.upsert_count(last, "mastodon", "tag", "#Tag", "en", 6)
    gid = s.insert_gap(topic="tag", display="#Tag", lang="en", state=OPEN_GAP,
                       flagged_at=now, robust_z=9.5, authors=56,
                       networks={"bluesky": 50, "mastodon": 6}, publishers=1)
    s.add_samples([Mention("bluesky", "did:plc:x", "tag", "#Tag", "en", now,
                           "https://p.example/1", "post text")])
    s.add_coverage_check("tag", CoverageCheck(
        source="gdelt", query="Tag", query_url="https://g.example/?q=Tag", checked_at=now,
        articles=[Article("title", "https://a.example/1", "a.example",
                          now - timedelta(hours=2))]))
    return TestClient(app), gid


def test_gap_list_reports_gaps_and_ingestion():
    client, gid = seeded_client()
    body = client.get("/api/gaps").json()
    assert [g["id"] for g in body["gaps"]] == [gid]
    assert body["gaps"][0]["networks"] == {"bluesky": 50, "mastodon": 6}
    assert {i["network"] for i in body["ingestion"]} == {"bluesky", "mastodon"}
    assert all(0 < i["observed_fraction"] <= 1 for i in body["ingestion"])
    assert client.get("/api/gaps?state=lag").json()["gaps"] == []
    assert client.get("/api/gaps?state=bogus").status_code == 422


def test_gap_detail_has_series_baseline_samples_and_coverage():
    client, gid = seeded_client()
    body = client.get(f"/api/gaps/{gid}").json()
    assert len(body["series"]) == 72
    spike = body["series"][-2]
    assert spike["authors"] == {"bluesky": 50, "mastodon": 6}
    assert spike["observed"] == ["bluesky", "mastodon"]
    quiet = body["series"][-5]
    assert quiet["authors"] == {"bluesky": 2, "mastodon": 0}
    assert body["series"][0] == {"bucket": body["series"][0]["bucket"],
                                 "authors": {}, "observed": []}
    assert body["baseline_median"] == 2.0
    assert body["samples"][0]["url"] == "https://p.example/1"
    assert body["coverage"][0]["articles"][0]["publisher"] == "a.example"
    assert client.get("/api/gaps/999").status_code == 404


def test_archive_csv_and_method():
    client, gid = seeded_client()
    rows = list(csv.DictReader(io.StringIO(client.get("/api/archive.csv").text)))
    assert [r["id"] for r in rows] == [str(gid)]
    assert rows[0]["display"] == "#Tag"
    method = client.get("/api/method").json()
    assert {p["name"]: p["value"] for p in method["parameters"]}["spike_z"] == config.SPIKE_Z
    assert {s["role"] for s in method["sources"]} == {"social", "coverage", "events"}
