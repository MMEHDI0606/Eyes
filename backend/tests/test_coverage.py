import asyncio
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from eyes import coverage

NOW = datetime(2026, 12, 26, 14, 5, tzinfo=timezone.utc)
RSS = """<rss version="2.0"><channel><title>x</title>
<item><title>Name of the <![CDATA[<b>Event</b>]]></title><link>https://o.example/1</link>
<description>&lt;p&gt;some words&lt;/p&gt;</description>
<pubDate>Sat, 26 Dec 2026 10:00:00 +0200</pubDate></item>
<item><title>Some event name</title><link>https://o.example/old</link>
<pubDate>Tue, 22 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Some event name</title><link>https://o.example/undated</link></item>
</channel></rss>"""
ATOM = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Unrelated</title>
<link rel="alternate" href="https://a.example/1"/><updated>2026-12-26T09:00:00Z</updated>
<summary>nothing</summary></entry></feed>"""
GDELT = {"articles": [{"url": "https://g.example/1", "title": "t", "domain": "g.example",
                       "seendate": "20261226T063000Z", "language": "English"}]}


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    async def sleep(self, seconds):
        self.now += seconds


@pytest.fixture
def net(monkeypatch):
    """Fake clock, two feeds, and a replaceable handler for every request."""
    clock = Clock()
    handlers = {"gdelt": lambda r: httpx.Response(200, json=GDELT),
                "rss.example": lambda r: httpx.Response(200, text=RSS),
                "atom.example": lambda r: httpx.Response(200, text=ATOM),
                "www.wikidata.org": lambda r: httpx.Response(200, json={"search": []})}
    seen = []

    def handle(request):
        key = "gdelt" if "gdelt" in request.url.host else request.url.host
        seen.append((key, clock.now, request))
        return handlers[key](request)

    monkeypatch.setattr(coverage, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(coverage, "_clock", clock)
    monkeypatch.setattr(coverage, "_sleep", clock.sleep)
    monkeypatch.setattr(coverage, "_next_gdelt_slot", 0.0)
    monkeypatch.setattr(coverage, "_feed_cache", None)
    monkeypatch.setattr(coverage, "FEEDS", [
        {"name": "Outlet R", "url": "https://rss.example/f", "lang": "en"},
        {"name": "Outlet A", "url": "https://atom.example/f", "lang": "en"}])
    handlers["seen"], handlers["clock"] = seen, clock
    return handlers


def run(display="#SomeEventName", lang="en"):
    return asyncio.run(coverage.check(display, lang, NOW))


@pytest.mark.parametrize("display, words", [
    ("#SomeEventName", ["Some", "Event", "Name"]),
    ("#some_event_name", ["some", "event", "name"]),
    ("#Event2026", ["Event", "2026"]),
    ("#ABCNews", ["ABC", "News"]),
    ("#ÉtatUrgence", ["État", "Urgence"]),
    ("#someeventname", ["someeventname"]),
    ("#EVENT", ["EVENT"]),
    ("#خبر", ["خبر"]),
    ("#हिन्दी", ["हिन्दी"]),
    ("#ニュース", ["ニュース"]),
    ("#_", ["_"]),
])
def test_terms(display, words):
    assert coverage.terms(display) == words


def test_gdelt_query():
    assert coverage.gdelt_query(["Some", "Event"]) == "Some Event"
    assert coverage.gdelt_query(["AB", "Event"]) == '("AB Event" OR ABEvent)'
    assert coverage.gdelt_query(["word"]) == "word"


@pytest.mark.parametrize("words, text, hit", [
    (["Some", "Event"], "events of some kind", True),
    (["Some", "Event"], "some other thing", False),
    (["ab", "vote"], "a vote about cables", False),   # short words match whole words
    (["ab", "vote"], "voters in ab today", True),
    (["Xyz", "30"], "the xyz30 summit", True),
    (["Xyz", "30"], "xyz in 1930", False),
    (["i", "Thing"], "the new ithing", True),         # joined spelling
    (["خبر"], "الخبر اليوم", True),
])
def test_matcher(words, text, hit):
    assert coverage.matcher(words)(text) is hit


def test_check_returns_both_sources(net):
    gdelt, rss = run()
    assert (gdelt.source, gdelt.query, gdelt.publishers) == ("gdelt", "Some Event Name", 1)
    assert gdelt.first_seen == datetime(2026, 12, 26, 6, 30, tzinfo=timezone.utc)
    assert "format=html" in gdelt.query_url and "Some+Event+Name" in gdelt.query_url
    assert (rss.source, rss.query_url) == ("rss", "")
    (article,) = rss.articles  # the old and the undated item are excluded
    assert (article.publisher, article.url, article.title) == (
        "Outlet R", "https://o.example/1", "Name of the Event")
    assert article.seen_at == NOW.replace(hour=8, minute=0)


def test_no_matches_is_an_empty_check(net):
    net["gdelt"] = lambda r: httpx.Response(200, json={})
    gdelt, rss = run("#Zzqx")
    assert gdelt.articles == rss.articles == []


@pytest.mark.parametrize("response", [
    lambda r: httpx.Response(200, text="Your search contained a keyword that was too short."),
    lambda r: httpx.Response(429, text="Please limit requests"),
    lambda r: httpx.Response(500),
])
def test_unreachable_gdelt_is_left_out(net, response):
    net["gdelt"] = response
    assert [c.source for c in run()] == ["rss"]


def test_gdelt_cannot_rule_out_coverage_in_other_scripts(net):
    assert [c.source for c in run("#خبر")] == ["gdelt", "rss"]
    net["gdelt"] = lambda r: httpx.Response(200, json={})
    assert [c.source for c in run("#خبر")] == ["rss"]
    assert [c.source for c in run("#État")] == ["gdelt", "rss"]


def wikidata(names):
    """Handler answering a search in one language with that language's entry in `names`."""
    def handle(request):
        value = names.get(request.url.params["language"])
        label = {"value": value, "language": "en"}
        return httpx.Response(200, json={"search": [{"display": {"label": label}}] if value else []})
    return handle


def test_tag_in_another_script_is_searched_by_its_english_name(net):
    net["www.wikidata.org"] = wikidata({"ur": "Some Event"})
    net["gdelt"] = lambda r: httpx.Response(200, json={})
    gdelt, rss = run("#خبر", "und")  # no post language: ar and fa are tried before ur
    assert [r.url.params["language"] for key, _, r in net["seen"]
            if key == "www.wikidata.org"] == ["ar", "fa", "ur"]
    assert (gdelt.query, gdelt.articles) == ("Some Event", [])  # searched, none found
    assert rss.query == "خبر / Some Event"
    assert [a.url for a in rss.articles] == ["https://o.example/1"]  # matched in English


def test_english_name_comes_from_the_model_when_one_is_configured(net, monkeypatch):
    async def translate(texts, lang):
        return ["Some event."] if texts == ["خبر"] and lang == "ar" else None

    monkeypatch.setattr(coverage.llm, "translate", translate)
    gdelt, _ = run("#خبر", "ar")
    assert gdelt.query == "Some event"
    assert not [key for key, _, _ in net["seen"] if key == "www.wikidata.org"]


def test_gdelt_timeout_is_unreachable(net):
    def timeout(request):
        raise httpx.ReadTimeout("slow")
    net["gdelt"] = timeout
    assert [c.source for c in run()] == ["rss"]


def test_429_is_retried_once_after_backoff(net):
    responses = [httpx.Response(429), httpx.Response(200, json=GDELT)]
    net["gdelt"] = lambda r: responses.pop(0)
    assert [c.source for c in run()] == ["gdelt", "rss"]
    first, second = [t for key, t, _ in net["seen"] if key == "gdelt"]
    assert second - first >= coverage.GDELT_BACKOFF


def test_unreachable_when_most_feeds_fail(net):
    net["rss.example"] = net["atom.example"] = lambda r: httpx.Response(503)
    assert [c.source for c in run()] == ["gdelt"]
    assert coverage._feed_cache is None  # tried again on the next check


def test_one_broken_feed_is_tolerated(net):
    net["atom.example"] = lambda r: httpx.Response(200, text="<html><p>")
    assert [c.source for c in run()] == ["gdelt", "rss"]


def test_feeds_are_cached_for_fifteen_minutes(net):
    def fetches():
        return sum(key == "rss.example" for key, _, _ in net["seen"])
    run()
    run()
    assert fetches() == 1
    net["clock"].now += coverage.FEED_CACHE_SECONDS
    run()
    assert fetches() == 2


def test_limiter_spaces_concurrent_callers(monkeypatch):
    waits = []

    async def record(seconds):
        waits.append(seconds)

    async def burst():
        await asyncio.gather(*(coverage._gdelt_slot() for _ in range(4)))

    monkeypatch.setattr(coverage, "_clock", lambda: 1000.0)
    monkeypatch.setattr(coverage, "_sleep", record)
    monkeypatch.setattr(coverage, "_next_gdelt_slot", 0.0)
    asyncio.run(burst())
    assert waits == [6.0, 12.0, 18.0]


def test_future_dates_are_clamped_to_now(net):
    later = (NOW + timedelta(hours=5)).isoformat()
    net["atom.example"] = lambda r: httpx.Response(200, text=ATOM.replace(
        "2026-12-26T09:00:00Z", later).replace("Unrelated", "Some event name"))
    _, rss = run()
    assert max(a.seen_at for a in rss.articles) == NOW


def test_feed_list_is_well_formed():
    assert 100 <= len(coverage.FEEDS) <= 150
    assert all(f["name"] and f["lang"] and f["url"].startswith("https://")
               for f in coverage.FEEDS)
    assert len({f["name"] for f in coverage.FEEDS}) == len(coverage.FEEDS)


def test_headlines_are_newest_first_without_future_or_undated_items(net):
    answered, found = asyncio.run(coverage.headlines(NOW))
    assert answered == 2
    assert [(feed["name"], item.url) for feed, item in found] == [
        ("Outlet A", "https://a.example/1"), ("Outlet R", "https://o.example/1"),
        ("Outlet R", "https://o.example/old")]
    _, earlier = asyncio.run(coverage.headlines(NOW - timedelta(hours=5, minutes=30)))
    assert [item.url for _, item in earlier] == [
        "https://o.example/1", "https://o.example/old"]
