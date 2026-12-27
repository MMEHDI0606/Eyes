import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from eyes import config, gaps, llm
from eyes.models import LAG, OPEN_GAP, Article, CoverageCheck, Mention
from eyes.store import Store

NOW = datetime(2026, 12, 26, 14, 5, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


class Check:
    """Stub coverage.check: hosts per source, None for an unreachable source."""
    def __init__(self, gdelt=(), rss=()):
        self.hosts = {"gdelt": gdelt, "rss": rss}
        self.seen_at = NOW
        self.calls = []

    async def __call__(self, display, lang, now):
        self.calls.append(display)
        return [CoverageCheck(source, display, "", now,
                              [Article("t", f"https://{h}/1", h, self.seen_at) for h in hosts])
                for source, hosts in self.hosts.items() if hosts is not None]


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)


def observe(s, bucket):
    for n in ("bluesky", "mastodon"):
        s.mark_observed(bucket, n, config.WINDOW_SECONDS, 100)


def spike(s, now, topic="tag", bluesky=40):
    for b in config.previous_buckets(config.bucket_start(now), 2):
        observe(s, b)
        s.upsert_count(b, "bluesky", topic, f"#{topic}", "en", bluesky)
        s.upsert_count(b, "mastodon", topic, f"#{topic}", "en", 5)


@pytest.fixture
def store():
    s = Store(":memory:")
    for b in config.previous_buckets(config.bucket_start(NOW), 60):
        observe(s, b)
    spike(s, NOW)
    return s


def evaluate(s, now, check, days=(0,) * 7):
    async def history(tag):
        return days and list(days)
    return asyncio.run(gaps.evaluate(s, now, check, history))


def test_lifecycle(store):
    check = Check(gdelt=["a.example"], rss=["b.example"])
    (gid,) = evaluate(store, NOW, check)
    gap = store.get_gap(gid)
    assert (gap["state"], gap["authors"], gap["publishers"], gap["robust_z"]) == (
        OPEN_GAP, 45, 2, 45.0)
    assert gap["networks"] == '{"bluesky": 40, "mastodon": 5}'
    assert len(store.coverage_checks("tag", NOW)) == 2

    # Still spiking an hour later: refreshed and re-checked, still a gap.
    spike(store, NOW + HOUR, bluesky=50)
    assert evaluate(store, NOW + HOUR, check) == [gid]
    gap = store.get_gap(gid)
    assert (gap["authors"], gap["state"], gap["updated_at"]) == (
        55, OPEN_GAP, "2026-12-26T15:05:00Z")

    # Coverage arrives. The first article is 90 minutes after the flag.
    check.hosts["gdelt"] = ["a.example", "c.example"]
    check.seen_at = NOW + 1.5 * HOUR
    spike(store, NOW + 2 * HOUR)
    assert evaluate(store, NOW + 2 * HOUR, check) == [gid]
    gap = store.get_gap(gid)
    assert (gap["state"], gap["lag_hours"], gap["publishers"], gap["covered_at"]) == (
        LAG, 1.5, 3, "2026-12-26T15:35:00Z")
    assert gap["spike_ended_at"] is None

    # The spike ends. No more checks for a covered gap.
    observe(store, config.bucket_start(NOW + 2 * HOUR))
    calls = len(check.calls)
    assert evaluate(store, NOW + 3 * HOUR, check) == [gid]
    assert store.get_gap(gid)["spike_ended_at"] == "2026-12-26T17:05:00Z"
    assert len(check.calls) == calls


def test_covered_at_flag_time_is_not_stored(store):
    check = Check(gdelt=["a.example", "b.example"], rss=["c.example"])
    assert evaluate(store, NOW, check) == []
    assert store.list_gaps() == []
    evaluate(store, NOW + timedelta(minutes=5), check)
    assert len(check.calls) == 1  # not asked again within RECHECK_EVERY


def test_one_outlet_in_both_sources_counts_once(store):
    check = Check(gdelt=["a.example", "b.example"], rss=["www.a.example", "b.example"])
    (gid,) = evaluate(store, NOW, check)
    assert store.get_gap(gid)["publishers"] == 2


@pytest.mark.parametrize("hosts", [{"gdelt": None}, {"rss": None}, {"gdelt": None, "rss": None}])
def test_unreachable_baseline_is_not_flagged_and_is_retried(store, hosts):
    check = Check(**hosts)
    assert evaluate(store, NOW, check) == []
    assert store.list_gaps() == []
    check.hosts = {"gdelt": [], "rss": []}
    assert len(evaluate(store, NOW + timedelta(minutes=5), check)) == 1


@pytest.mark.parametrize("bluesky, topic_class, flagged", [
    (40, "sport", False), (40, "entertainment", False), (40, "promotion", False),
    (40, "other", False), (40, "public_affairs", True), (40, None, True),
    # fewer authors than MIN_AUTHORS: flagged only with the label
    (10, "public_affairs", True), (10, "other", False), (10, None, False),
    (9, "public_affairs", False)])
def test_class_decides_flagging(monkeypatch, bluesky, topic_class, flagged):
    store = Store(":memory:")
    for b in config.previous_buckets(config.bucket_start(NOW), 60):
        observe(store, b)
    spike(store, NOW, bluesky=bluesky)

    async def classify(display, texts):
        assert texts == ["hola"]
        return topic_class

    async def translate(texts, lang):
        return ["hello"]

    async def summarize(display, texts):
        return "Posters say hello."

    monkeypatch.setattr(llm, "classify", classify)
    monkeypatch.setattr(llm, "translate", translate)
    monkeypatch.setattr(llm, "summarize", summarize)
    store.add_samples([Mention("bluesky", "did:x", "tag", "#tag", "es", NOW,
                               "https://p.example/1", "hola")])
    ids = evaluate(store, NOW, Check())
    assert bool(ids) is flagged
    if flagged:
        gap = store.get_gap(ids[0])
        assert (gap["topic_class"], gap["summary"]) == (topic_class, "Posters say hello.")
        assert store.samples_for("tag")[0]["text_en"] == "hello"


def test_lag_runs_to_the_article_that_passed_the_floor(store):
    early = [Article("t", f"https://{h}/1", h, NOW - HOUR) for h in ("a.example", "b.example")]

    async def check(display, lang, now):
        late = [Article("t", "https://c.example/1", "c.example", NOW + 1.5 * HOUR)]
        return [CoverageCheck("gdelt", display, "", now, early + late * (now > NOW)),
                CoverageCheck("rss", display, "", now, [])]

    (gid,) = evaluate(store, NOW, check)
    assert store.get_gap(gid)["publishers"] == 2
    assert evaluate(store, NOW + 2 * HOUR, check) == [gid]
    assert store.get_gap(gid)["lag_hours"] == 1.5


def test_ended_gap_is_still_rechecked_and_lag_is_never_negative(store):
    (gid,) = evaluate(store, NOW, Check())
    observe(store, config.bucket_start(NOW))
    evaluate(store, NOW + HOUR, Check())
    assert store.get_gap(gid)["spike_ended_at"]
    late = Check(gdelt=["a.example", "b.example", "c.example"])
    late.seen_at = NOW - HOUR
    assert evaluate(store, NOW + 5 * HOUR, late) == [gid]
    assert (store.get_gap(gid)["state"], store.get_gap(gid)["lag_hours"]) == (LAG, 0.0)


def test_recheck_interval_and_window(store):
    evaluate(store, NOW, Check())
    check = Check()
    evaluate(store, NOW + timedelta(minutes=20), check)
    assert check.calls == []
    evaluate(store, NOW + timedelta(minutes=30), check)
    assert len(check.calls) == 1
    evaluate(store, NOW + timedelta(hours=49), check)
    assert len(check.calls) == 1


def test_missing_ingestion_does_not_end_a_spike(store):
    (gid,) = evaluate(store, NOW, Check())
    evaluate(store, NOW + HOUR, Check())  # the last complete bucket was never observed
    assert store.get_gap(gid)["spike_ended_at"] is None


def test_unreachable_topics_do_not_block_other_work(store):
    for i in range(gaps.MAX_CHECKS):
        spike(store, NOW, f"t{i}", 100)
    check = Check(gdelt=None)
    evaluate(store, NOW, check)
    evaluate(store, NOW + timedelta(minutes=5), check)
    assert check.calls[gaps.MAX_CHECKS] == "#tag"


def test_checks_per_call_are_bounded_most_active_first(store):
    for i in range(gaps.MAX_CHECKS + 3):
        spike(store, NOW, f"t{i}", 100 + i)
    check = Check()
    assert len(evaluate(store, NOW, check)) == gaps.MAX_CHECKS
    assert check.calls[0] == f"#t{gaps.MAX_CHECKS + 2}"
    assert "#tag" not in check.calls


def test_topic_mostly_marked_sensitive_by_its_authors_is_not_flagged(store):
    for b in config.previous_buckets(config.bucket_start(NOW), 2):
        store.upsert_count(b, "bluesky", "tag", "#tag", "en", 40, 30)
    check = Check()
    assert asyncio.run(gaps.evaluate(store, NOW, check)) == [] and check.calls == []


def test_topic_whose_posts_are_mostly_pictures_is_not_flagged(store):
    for b in config.previous_buckets(config.bucket_start(NOW), 2):
        store.upsert_count(b, "bluesky", "tag", "#tag", "en", 40, 0, 34)
    check = Check()
    assert evaluate(store, NOW, check) == [] and check.calls == []


def busy_before(store, days):
    for d in days:
        store.upsert_count(config.bucket_start(NOW - d * 24 * HOUR), "bluesky", "tag", "#tag",
                           "en", 30)
    store.record_peaks("")


@pytest.mark.parametrize("days, flagged", [((7,), 1), ((1, 2, 6), 1), ((7, 14), 0)])
def test_topic_as_busy_on_two_days_a_week_or_more_ago_is_not_flagged(store, days, flagged):
    busy_before(store, days)
    assert len(evaluate(store, NOW, Check())) == flagged


def test_open_gap_goes_on_when_its_topic_was_as_busy_before(store):
    (gid,) = evaluate(store, NOW, Check())
    busy_before(store, (7, 14))
    spike(store, NOW + HOUR)
    observe(store, config.bucket_start(NOW))
    assert evaluate(store, NOW + HOUR, Check()) == [gid]
    assert store.get_gap(gid)["spike_ended_at"] is None and len(store.list_gaps()) == 1


@pytest.mark.parametrize("days, flagged", [((20,) * 7, 0), ((40, 3, 1, 2, 0, 0, 0), 1), (None, 1)])
def test_tag_in_use_every_day_is_not_flagged(store, days, flagged):
    check = Check()
    assert len(evaluate(store, NOW, check, days)) == flagged and len(check.calls) == flagged


def test_open_gap_goes_on_when_its_tag_is_in_use_every_day(store):
    (gid,) = evaluate(store, NOW, Check())
    store.set_tag_days("tag", NOW, [20] * 7)
    spike(store, NOW + HOUR)
    observe(store, config.bucket_start(NOW))
    assert evaluate(store, NOW + HOUR, Check()) == [gid]
    assert store.get_gap(gid)["spike_ended_at"] is None and len(store.list_gaps()) == 1
