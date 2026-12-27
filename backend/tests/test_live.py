import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from eyes import config, live, llm
from eyes.app import app
from eyes.models import Article, CoverageCheck, Mention
from eyes.store import Store

NOW = datetime(2026, 12, 26, 14, 20, tzinfo=timezone.utc)
CURRENT = config.bucket_start(NOW)


class Check:
    """Stub coverage.check: publishers per topic display; a source is left out when None."""
    def __init__(self, **hosts):
        self.hosts = hosts
        self.calls = []

    async def __call__(self, display, lang, now):
        self.calls.append(display)
        found = self.hosts.get(display.lstrip("#"), {})
        return [CoverageCheck(source, display, "", now,
                              [Article("t", f"https://{h}/1", h, now) for h in hosts])
                for source in ("gdelt", "rss") if (hosts := found.get(source, ())) is not None]


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    for name in ("GEMINI_API_KEY", "EYES_LLM_URL", "CLOUDFLARE_ACCOUNT_ID"):
        monkeypatch.delenv(name, raising=False)


def topic(store, name, bucket, bluesky, mastodon=5, sensitive=0, usual=2, history=6, media=0):
    for b in config.previous_buckets(CURRENT, history):
        store.upsert_count(b, "bluesky", name, f"#{name}", "en", usual)
    store.upsert_count(bucket, "bluesky", name, f"#{name}", "en", bluesky, sensitive, media)
    if mastodon:
        store.upsert_count(bucket, "mastodon", name, f"#{name}", "en", mastodon)
    store.add_samples([Mention("bluesky", "did:x", name, f"#{name}", "es", NOW,
                               f"https://p.example/{name}", f"hola {name}",
                               f"https://img.example/{name}.jpg")])


@pytest.fixture
def store():
    s = Store(":memory:")
    for b in config.previous_buckets(CURRENT, 6):
        for n in ("bluesky", "mastodon"):
            s.mark_observed(b, n, config.WINDOW_SECONDS, 100)
    return s


def refresh(store, check=None, feed=None, now=NOW):
    feed = feed or live.Feed()
    asyncio.run(feed.work(store, now, check or Check()))
    return feed.snapshot(store, now)


def test_rising_topics_with_their_news_state(store):
    previous = config.previous_buckets(CURRENT, 1)[0]
    topic(store, "quiet", CURRENT, 9)                 # 14 with mastodon: under the minimum
    topic(store, "usual", CURRENT, 13, usual=18)      # 18 with mastodon: its normal level
    topic(store, "slight", CURRENT, 25, usual=18)     # above normal, but not double
    topic(store, "onenet", CURRENT, 40, mastodon=0)   # one network
    topic(store, "marked", CURRENT, 40, sensitive=30)
    topic(store, "pictures", CURRENT, 40, media=34)
    topic(store, "unseen", CURRENT, 30)
    topic(store, "known", CURRENT, 25)
    topic(store, "halfchecked", CURRENT, 20)
    topic(store, "lasthour", previous, 60)
    check = Check(known={"gdelt": ("a.example", "b.example"), "rss": ("c.example",)},
                  halfchecked={"gdelt": None})
    feed = refresh(store, check)

    assert [(i.topic, i.news, i.publishers) for i in feed.items] == [
        ("lasthour", "not_covered", 0), ("unseen", "not_covered", 0),
        ("halfchecked", "pending", None),            # three checks a pass, highest first
        ("known", "covered", 3)]
    assert check.calls == ["#lasthour", "#unseen", "#known"]
    assert (feed.baseline_windows, feed.baseline_needed, feed.brief) == (6, 3, None)
    unseen = feed.items[1]
    assert (unseen.authors, unseen.networks, unseen.baseline_median, unseen.window_started_at) == (
        35, {"bluesky": 30, "mastodon": 5}, 2.0, CURRENT)
    assert unseen.posts[0].media == "https://img.example/unseen.jpg"
    assert feed.items[0].window_started_at == previous


def test_topic_that_was_as_busy_on_two_days_a_week_or_more_ago_is_not_rising(store):
    for name, earlier, days in (("habit", 20, (7, 14)), ("once", 20, (7,)),
                                ("grown", 12, (7, 14)), ("story", 20, (1, 2, 6))):
        for d in days:
            store.upsert_count(config.bucket_start(NOW - timedelta(days=d)), "bluesky", name,
                               f"#{name}", "en", earlier)
        topic(store, name, CURRENT, 30)
    store.record_peaks("")
    assert {i.topic for i in live.Feed().snapshot(store, NOW).items} == {"once", "grown", "story"}


def test_tag_in_use_every_day_is_not_rising(store):
    asked = []

    async def history(tag):
        asked.append(tag)
        return {"story": [40, 3, 1, 2, 0, 0, 0], "habit": [20, 22, 19, 25, 21, 9, 23]}.get(tag)

    async def down(tag):
        return None

    for name, bluesky in (("story", 40), ("habit", 30), ("unanswered", 20)):
        topic(store, name, CURRENT, bluesky)
    asyncio.run(live.learn_habits(store, NOW, history))
    assert [i.topic for i in live.Feed().snapshot(store, NOW).items] == ["story", "unanswered"]
    # An answer is kept for an hour, and stays in use after that while there is no new one.
    asyncio.run(live.learn_habits(store, NOW + timedelta(minutes=30), history))
    assert asked == ["story", "habit", "unanswered", "unanswered"]
    later = NOW + timedelta(minutes=61)
    asyncio.run(live.learn_habits(store, later, down))
    assert [i.topic for i in live.Feed().snapshot(store, later).items] == ["story", "unanswered"]
    asyncio.run(live.learn_habits(store, later, history))
    assert asked[4:] == ["story", "habit", "unanswered"]


def test_snapshot_is_ready_before_any_news_check(store):
    topic(store, "unseen", CURRENT, 30)
    (item,) = live.Feed().snapshot(store, NOW).items
    assert (item.topic, item.news, item.publishers, item.checked_at) == (
        "unseen", "pending", None, None)


def test_checks_are_not_repeated_until_they_are_due(store):
    topic(store, "unseen", CURRENT, 30)
    topic(store, "halfchecked", CURRENT, 20)
    check = Check(halfchecked={"gdelt": None})
    # Reached everything: again after 30 minutes. One source missing: after 10.
    for minutes, calls in ((0, 2), (5, 2), (11, 3), (20, 3), (22, 4), (31, 5)):
        refresh(store, check, now=NOW + timedelta(minutes=minutes))
        assert len(check.calls) == calls, minutes


def test_nothing_is_rising_until_enough_history_exists():
    s = Store(":memory:")
    for b in config.previous_buckets(CURRENT, 2):
        for n in ("bluesky", "mastodon"):
            s.mark_observed(b, n, config.WINDOW_SECONDS, 100)
    topic(s, "unseen", CURRENT, 30, history=2)
    feed = refresh(s)
    assert (feed.items, feed.baseline_windows, feed.baseline_needed) == ([], 2, 3)


def test_model_labels_checked_topics_once_and_briefs_on_public_affairs(store, monkeypatch):
    asked = []

    async def classify(display, texts):
        asked.append(("classify", display, texts))
        return "sport" if display == "#known" else "public_affairs"

    async def summarize(display, texts):
        return "Posters say hello."

    async def translate(texts, lang):
        return [t.replace("hola", "hello") for t in texts]

    async def brief(topics):
        asked.append(("brief", [t["hashtag"] for t in topics], topics[0]["news"]))
        return "People are posting about two things."

    for name, fn in (("classify", classify), ("summarize", summarize),
                     ("translate", translate), ("brief", brief)):
        monkeypatch.setattr(llm, name, fn)
    topic(store, "known", CURRENT, 30)
    topic(store, "unseen", CURRENT, 25)
    topic(store, "unreached", CURRENT, 20)
    check = Check(known={"gdelt": ("a.example", "b.example", "c.example")},
                  unreached={"gdelt": None})
    feed = live.Feed()
    first = refresh(store, check, feed)
    again = refresh(store, check, feed, NOW + timedelta(minutes=1))

    assert asked == [("classify", "#unseen", ["hola unseen"]),
                     ("classify", "#known", ["hola known"]),
                     ("brief", ["#unseen"], "not_covered")]
    for snapshot in (first, again):
        unseen, unreached, known = snapshot.items
        assert (unseen.topic_class, unseen.summary) == ("public_affairs", "Posters say hello.")
        assert unseen.posts[0].text_en == "hello unseen"
        assert (known.topic_class, known.summary) == ("sport", None)
        assert (unreached.news, unreached.topic_class) == ("pending", None)
        assert snapshot.brief == "People are posting about two things."

    store.upsert_count(CURRENT, "bluesky", "unseen", "#unseen", "en", 25, sensitive=25)
    left = refresh(store, check, feed, NOW + timedelta(minutes=2))
    assert ([i.display for i in left.items], left.brief) == (["#unreached", "#known"], None)


def test_tags_carried_by_the_same_posts_are_shown_once(store):
    for name, bluesky in (("first", 40), ("second", 30), ("apart", 20)):
        topic(store, name, CURRENT, bluesky)
    shared = Mention("mastodon", "ann@a.example", "second", "#second", "en", NOW,
                     "https://p.example/first", "hola first")
    store.db.execute("DELETE FROM samples WHERE topic = 'second'")
    store.add_samples([shared])
    assert [i.topic for i in refresh(store).items] == ["first", "apart"]


def test_live_item_links_to_its_recorded_gap(store):
    topic(store, "unseen", CURRENT, 30)
    gap_id = store.insert_gap(topic="unseen", display="#unseen", lang="en", state="open_gap",
                              flagged_at=NOW, robust_z=9.0, authors=35,
                              networks={"bluesky": 30, "mastodon": 5}, publishers=0)
    assert refresh(store).items[0].gap_id == gap_id


def test_endpoints_serve_the_snapshots(store):
    topic(store, "unseen", CURRENT, 30)
    app.state.store = store
    for name in ("live", "wire", "events"):
        if hasattr(app.state, name):
            delattr(app.state, name)
    client = TestClient(app)
    assert client.get("/api/live").json()["generated_at"] is None
    assert client.get("/api/wire").json()["headlines"] == []
    assert client.get("/api/events").json() == {"sources": [], "events": []}
    app.state.live = refresh(store)
    body = client.get("/api/live").json()
    assert [i["display"] for i in body["items"]] == ["#unseen"]
    del app.state.live
