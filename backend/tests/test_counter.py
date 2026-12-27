from datetime import datetime, timedelta, timezone

import pytest

from eyes import config, counter as counter_module
from eyes.counter import Counter
from eyes.models import Mention
from eyes.store import Store

T0 = datetime(2026, 12, 26, 14, 5, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


class Clock(datetime):
    current = T0

    @classmethod
    def now(cls, tz=None):
        return cls.current


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(config, "WINDOW_SECONDS", 3600)
    monkeypatch.setattr(config, "SAMPLE_MIN_AUTHORS", 10)
    monkeypatch.setattr(config, "MIN_STORED_AUTHORS", 1)
    monkeypatch.setattr(counter_module, "datetime", Clock)
    monkeypatch.setattr(Clock, "current", T0)
    return Clock


@pytest.fixture
def store():
    return Store(":memory:")


def mention(author="a", network="bluesky", at=T0, topic="tag", lang="en", url=None, **more):
    return Mention(network, author, topic, f"#{topic}", lang, at,
                   url or f"https://p.example/{network}/{author}", "text", **more)


def rows(store, table):
    return [tuple(r) for r in store.db.execute(f"SELECT * FROM {table} ORDER BY 1, 2, 3")]


def test_distinct_authors_per_network(store):
    c = Counter(store)
    for m in (mention("a"), mention("a", url="https://p.example/2"), mention("b"),
              mention("a", network="mastodon")):
        c.add(m)
    c.flush(T0)
    b = config.bucket_start(T0)
    assert rows(store, "counts") == [(b, "bluesky", "tag", "#tag", "en", 2, 0, 0),
                                     (b, "mastodon", "tag", "#tag", "en", 1, 0, 0)]


def test_bad_clocks_ignored(store):
    c = Counter(store)
    for hours in (-2, 2, -24 * 365 * 200):
        c.add(mention(at=T0 + hours * HOUR))
    c.add(mention(at=T0 - HOUR, topic="late"))
    c.flush(T0)
    assert [r[2] for r in rows(store, "counts")] == ["late"]


def test_next_bucket_waits_until_it_is_current(store, clock):
    c = Counter(store)
    c.add(mention(at=T0 + HOUR))
    c.flush(T0)
    assert rows(store, "counts") == []
    c.flush(T0 + HOUR)
    assert [r[0] for r in rows(store, "counts")] == [config.bucket_start(T0 + HOUR)]


def test_flush_is_idempotent_and_picks_up_new_authors(store):
    c = Counter(store)
    c.saw("bluesky", T0)
    for i in range(12):
        c.add(mention(str(i)))
    c.flush(T0)
    before = [rows(store, t) for t in ("counts", "observed", "samples")]
    c.flush(T0)
    assert [rows(store, t) for t in ("counts", "observed", "samples")] == before
    c.add(mention("new"))
    c.flush(T0)
    assert rows(store, "counts")[0][5] == 13


def test_observed_seconds_skip_long_gaps(store):
    c = Counter(store)
    for offset in (0, 10, 40, 100, 105, 95):  # 60 s of silence, then one late call
        c.saw("bluesky", T0 + timedelta(seconds=offset), posts=2)
    c.saw("mastodon", T0, posts=0)
    c.flush(T0)
    b = config.bucket_start(T0)
    assert rows(store, "observed") == [(b, "bluesky", 45, 12), (b, "mastodon", 0, 0)]


def test_observed_seconds_split_at_bucket_boundary(store):
    c = Counter(store)
    boundary = T0.replace(minute=0) + HOUR
    c.saw("bluesky", boundary - timedelta(seconds=8))
    c.saw("bluesky", boundary + timedelta(seconds=12))
    c.flush(boundary + timedelta(seconds=12))
    assert [r[2] for r in rows(store, "observed")] == [8, 12]


def test_samples_only_for_active_topics(store):
    c = Counter(store)
    for i in range(9):
        c.add(mention(str(i)))
        c.add(mention(str(i), topic="quiet", url=f"https://q.example/{i}"))
    c.flush(T0)
    assert rows(store, "samples") == []
    for i in range(9, 40):
        c.add(mention(str(i)))
    c.flush(T0)
    assert len(store.samples_for("tag")) == counter_module.SAMPLES_PER_BUCKET
    assert store.samples_for("quiet") == []


def test_flush_prunes_old_samples_and_frees_old_buckets(store, clock):
    c = Counter(store)
    store.add_samples([mention(at=T0 - 49 * HOUR)])
    c.add(mention())
    c.saw("bluesky", T0)
    c.flush(T0)
    assert rows(store, "samples") == []
    c.flush(T0 + HOUR)
    assert c._topics and c._observed
    c.flush(T0 + 2 * HOUR)
    assert not (c._topics or c._observed or c._changed)
    assert len(rows(store, "counts")) == 1


def test_counts_below_the_storage_floor_are_not_written(store, monkeypatch):
    monkeypatch.setattr(config, "MIN_STORED_AUTHORS", 3)
    c = Counter(store)
    c.add(mention("a"))
    c.add(mention("b"))
    c.flush(T0)
    assert rows(store, "counts") == []
    c.add(mention("c"))
    c.flush(T0)
    assert rows(store, "counts")[0][5] == 3


def test_flush_prunes_counts_older_than_the_baseline(store, monkeypatch):
    monkeypatch.setattr(config, "BASELINE_WINDOWS", 24)
    old, kept = config.bucket_start(T0 - 30 * HOUR), config.bucket_start(T0 - 20 * HOUR)
    for bucket in (old, kept):
        store.upsert_count(bucket, "bluesky", "tag", "#tag", "en", 5)
    Counter(store).flush(T0)
    assert [r[0] for r in rows(store, "counts")] == [kept]


def test_samples_come_from_every_network_of_an_active_topic(store):
    c = Counter(store)
    for i in range(4):
        c.add(mention(str(i), network="mastodon"))
    c.flush(T0)
    assert rows(store, "samples") == []
    for i in range(8):
        c.add(mention(str(i)))
    c.flush(T0)
    assert sorted({s["network"] for s in store.samples_for("tag")}) == ["bluesky", "mastodon"]


def test_sensitive_posts_are_counted_but_never_kept(store):
    c = Counter(store)
    for i in range(12):
        c.add(mention(str(i), sensitive=i % 3 == 0))
    c.flush(T0)
    (row,) = store.bucket_topics(config.bucket_start(T0))
    assert (row["authors"], row["sensitive"]) == (12, 4)
    assert {s["author"] for s in store.samples_for("tag")}.isdisjoint({"0", "3", "6", "9"})


def test_authors_who_attached_a_picture_are_counted(store):
    c = Counter(store)
    for i in range(6):
        c.add(mention(str(i), media="https://img.example/1.jpg" if i < 4 else ""))
    c.flush(T0)
    (row,) = store.bucket_topics(config.bucket_start(T0))
    assert (row["authors"], row["media"]) == (6, 4)


def test_busiest_bucket_of_each_day_is_kept_for_the_lookback(store, clock):
    c = Counter(store)
    for hour, authors in ((0, 9), (1, 12), (2, 10)):
        clock.current = T0 + hour * HOUR
        for i in range(authors):
            c.add(mention(str(i), at=clock.current))
        for i in range(3):
            c.add(mention(str(i), at=clock.current, topic="quiet"))
        c.flush(clock.current)
    assert rows(store, "peaks") == [("tag", "2026-12-26", 12)]
    c.flush(T0 + timedelta(days=config.REPEAT_LOOKBACK_DAYS))
    assert rows(store, "peaks") == [("tag", "2026-12-26", 12)]
    c.flush(T0 + timedelta(days=config.REPEAT_LOOKBACK_DAYS + 1))
    assert rows(store, "peaks") == []
