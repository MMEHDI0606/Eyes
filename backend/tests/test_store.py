from datetime import datetime, timezone

from eyes import config
from eyes.models import Article, CoverageCheck, Mention, OPEN_GAP, LAG
from eyes.store import Store

T0 = datetime(2026, 12, 26, 14, 5, tzinfo=timezone.utc)


def test_counts_only_grow_and_sum_across_networks():
    s = Store(":memory:")
    b = config.bucket_start(T0)
    s.upsert_count(b, "bluesky", "tag", "#Tag", "en", 10)
    s.upsert_count(b, "bluesky", "tag", "#Tag", "en", 7)   # a late, smaller flush
    s.upsert_count(b, "mastodon", "tag", "#Tag", "en", 4)
    (row,) = s.bucket_topics(b)
    assert row["authors"] == 14
    assert [tuple(r) for r in s.topic_series("tag", b)] == [
        (b, "bluesky", 10), (b, "mastodon", 4)]


def test_observed_requires_minimum_fraction():
    s = Store(":memory:")
    b = config.bucket_start(T0)
    s.mark_observed(b, "bluesky", config.WINDOW_SECONDS, 100)
    s.mark_observed(b, "mastodon", 1, 5)
    assert s.observed_buckets(b) == {b: {"bluesky"}}


def test_gap_lifecycle_and_coverage_roundtrip():
    s = Store(":memory:")
    gid = s.insert_gap(topic="tag", display="#Tag", lang="en", state=OPEN_GAP,
                       flagged_at=T0, robust_z=5.0, authors=40,
                       networks={"bluesky": 36, "mastodon": 4}, publishers=0)
    assert s.active_gap("tag")["id"] == gid
    s.add_coverage_check("tag", CoverageCheck(
        source="gdelt", query="tag", query_url="", checked_at=T0,
        articles=[Article("t", "https://a.example/1", "a.example", T0),
                  Article("t2", "https://a.example/2", "a.example", T0)]))
    (check,) = s.coverage_checks("tag", T0)
    assert check["publishers"] == 1
    s.update_gap(gid, state=LAG, covered_at=T0, lag_hours=1.5, spike_ended_at=T0)
    assert s.get_gap(gid)["state"] == LAG
    assert s.active_gap("tag") is None
    assert [g["id"] for g in s.list_gaps(LAG)] == [gid]


def test_samples_dedupe_by_url():
    s = Store(":memory:")
    m = Mention("bluesky", "did:plc:x", "tag", "#Tag", "en", T0, "https://p.example/1", "hi")
    other = Mention("bluesky", "did:plc:x", "other", "#Other", "en", T0, m.url, "hi")
    s.add_samples([m, m, other])
    assert len(s.samples_for("tag")) == 1
    assert len(s.samples_for("other")) == 1


def test_database_from_before_media_and_sensitivity_is_upgraded(tmp_path):
    import sqlite3
    path = str(tmp_path / "old.db")
    old = sqlite3.connect(path)
    old.executescript(
        "CREATE TABLE counts(bucket TEXT NOT NULL, network TEXT NOT NULL, topic TEXT NOT NULL,"
        " display TEXT NOT NULL, lang TEXT NOT NULL, authors INTEGER NOT NULL,"
        " PRIMARY KEY(bucket, network, topic));"
        "CREATE TABLE samples(url TEXT NOT NULL, topic TEXT NOT NULL, network TEXT NOT NULL,"
        " author TEXT NOT NULL, lang TEXT NOT NULL, text TEXT NOT NULL,"
        " created_at TEXT NOT NULL, text_en TEXT, PRIMARY KEY(url, topic));"
        "INSERT INTO counts VALUES('2026-12-26T14:00:00Z','bluesky','tag','#Tag','en',9);")
    old.commit()
    old.close()
    s = Store(path)
    b = config.bucket_start(T0)
    s.upsert_count(b, "mastodon", "tag", "#Tag", "en", 4, 3, 1)
    (row,) = s.bucket_topics(b)
    assert (row["authors"], row["sensitive"], row["media"]) == (13, 3, 1)
    s.add_samples([Mention("bluesky", "a", "tag", "#Tag", "en", T0, "https://p.example/1",
                           "text", "https://img.example/1.jpg")])
    assert s.samples_for("tag")[0]["media"] == "https://img.example/1.jpg"
    Store(path)  # opening it again changes nothing
