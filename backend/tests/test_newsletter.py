import asyncio
import json
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import httpx
import pytest

from eyes import llm, newsletter
from eyes.store import Store, iso

NOW = datetime(2026, 12, 27, 6, 0, tzinfo=timezone.utc)


def topic(name, **changes):
    return {"topic": name, "display": f"#{name}", "lang": "en", "authors": 40, "networks": {},
            "robust_z": 9.0, "publishers": 0, "topic_class": "public_affairs",
            "summary": f"Posters say {name}."} | changes


def gap(name, at, **changes):
    return topic(name, id=7, state="open_gap", flagged_at=iso(at), updated_at=iso(at),
                 spike_ended_at=None, covered_at=None, lag_hours=None) | changes


def rising(name, **changes):
    return topic(name, window_started_at=iso(NOW), baseline_median=0, news="not_covered",
                 checked_at=None, gap_id=None, posts=[]) | changes


def feed(name):
    """Six stories of the last day and one older, each with two paragraphs."""
    items = "".join(
        f"<item><title>{name} story {n}</title><link>https://{name}/{n}</link>"
        f"<description>&lt;p&gt;Told by {name}. {'More words. ' * 30}&lt;/p&gt; &lt;p&gt;Second part&lt;/p&gt;</description><pubDate>"
        f"{format_datetime(NOW - timedelta(hours=h))}</pubDate></item>"
        for n, h in enumerate((1, 2, 3, 4, 5, 6, 30)))
    return f"<rss><channel>{items}</channel></rss>"


@pytest.fixture
def world(monkeypatch):
    state = {"gaps": [], "live": [], "requests": []}

    def handle(request):
        state["requests"].append(request)
        path = request.url.path
        if request.url.host == "api.resend.com":
            return httpx.Response(200, json={"id": "e-1"})
        if path == "/api/gaps":
            return httpx.Response(200, json={"generated_at": iso(NOW), "window_seconds": 3600,
                                             "ingestion": [], "gaps": state["gaps"]})
        if path == "/api/gaps/7":
            return httpx.Response(200, json={"gap": state["gaps"][0], "baseline_median": 4,
                                             "baseline_mad": 1, "series": [], "samples": [],
                                             "coverage": []})
        if path == "/api/wire":
            return httpx.Response(200, json={"fetched_at": iso(NOW), "feeds_answered": 128,
                                             "feeds_total": 133, "headlines": []})
        if path == "/api/live":
            return httpx.Response(200, json={
                "generated_at": iso(NOW), "window_started_at": iso(NOW), "baseline_windows": 30,
                "baseline_needed": 3, "items": state["live"]})
        return httpx.Response(200, text=feed(request.url.host + path.rstrip("/")))

    async def no_model(*args):
        return None

    monkeypatch.setattr(newsletter, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(llm, "pick", no_model)
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("EYES_NEWSLETTER_FROM", "Eyes <eyes@example.org>")
    return state


def stories(html: str) -> list[int]:
    """How many stories each of the four sections holds, in order."""
    parts = html.split("<h2")[1:]
    return [part.count("font-size:20px;line-height:27px") + part.count("font-size:24px;line-height:30px")
            for part in parts]


def test_issue_has_four_sections_of_five(world):
    subject, html = asyncio.run(newsletter.build(NOW))
    assert [part.split(">")[1].split("<")[0] for part in html.split("<h2")[1:]] == [
        "Censored news", "Tech updates", "World", "Business and economy"]
    assert stories(html) == [5, 5, 5, 5]
    assert subject == "meduza.io/rss/en/all story 0"
    assert "Meduza · blocked in Russia" in html
    assert "The Irrawaddy · banned in Myanmar" in html


def test_uncovered_topics_of_the_last_day_come_first_in_the_first_section(world):
    world["gaps"] = [gap("Fresh", NOW - timedelta(hours=3)), gap("Old", NOW - timedelta(hours=25))]
    world["live"] = [rising("Fresh"), rising("Rising"), rising("Match", topic_class="sport"),
                     rising("Puzzle", topic_class="other"), rising("Reported", news="covered")]
    subject, html = asyncio.run(newsletter.build(NOW))
    assert subject == "Not in the news yet: #Fresh"
    assert html.count(">#Fresh<") == 1 and ">#Rising<" in html and "/gap?id=7" in html
    for absent in ("#Old", "#Match", "#Puzzle", "#Reported"):
        assert absent not in html
    assert stories(html) == [5, 5, 5, 5]
    assert html.index(">#Rising<") < html.index("Meduza · blocked in Russia")
    assert html.count(" · blocked in ") + html.count(" · declared ") + html.count(" · banned in ") == 3


def test_topic_bars_are_drawn_to_scale(world):
    world["gaps"] = [gap("Fresh", NOW)]
    _, html = asyncio.run(newsletter.build(NOW))
    assert html.count('<td width="10%" height="14"') == 1  # usually 4 people, now 40
    assert html.count('<td width="100%" height="14"') == 1


def test_headlines_are_recent_mixed_across_outlets_and_not_repeated(world, monkeypatch):
    same = {"A": "https://a.example/feed", "B": "https://b.example/feed"}
    monkeypatch.setattr(newsletter, "SECTIONS", {"First": same, "Second": same})
    _, html = asyncio.run(newsletter.build(NOW))
    first, second = html.split("<h2")[2:]
    assert [f"a.example/feed story {n}" in first for n in range(4)] == [True, True, True, False]
    assert [f"b.example/feed story {n}" in first for n in range(4)] == [True, True, False, False]
    assert "a.example/feed story 3" in second and "b.example/feed story 2" in second
    assert "story 0" not in second and "story 6" not in html  # shown already; 30 hours old
    assert "Told by a.example/feed. More words." in html and "<p>Told" not in html
    assert "Second part" not in html


def test_model_only_chooses_among_the_headlines(world, monkeypatch):
    async def last(titles, count, section):
        return [len(titles) - 1]
    monkeypatch.setattr(llm, "pick", last)
    monkeypatch.setattr(newsletter, "SECTIONS", {"World": {"NPR": "https://npr.example/feed"}})
    _, html = asyncio.run(newsletter.build(NOW))
    assert "npr.example/feed story 5" in html and "npr.example/feed story 0" not in html


def test_text_from_outside_is_escaped(world, monkeypatch):
    world["live"] = [rising("x", display="#<b>x", summary="<script>alert(1)</script>")]
    monkeypatch.setattr(newsletter.coverage, "parse_feed", lambda content: [newsletter.Item(
        "<i>title", "javascript:alert(1)", "example.org", NOW - timedelta(hours=1), "<u>text")])
    _, html = asyncio.run(newsletter.build(NOW))
    assert "<script" not in html and "#<b>" not in html and "javascript:" not in html
    assert "<i>" not in html and "<u>" not in html


def test_issue_goes_once_a_day_to_confirmed_readers_with_their_own_unsubscribe_link(world):
    store = Store(":memory:")
    for name in ("a", "b", "c"):
        store.ask_subscriber(f"{name}@example.org", f"token-{name}", NOW)
    store.confirm_subscriber("token-a", NOW)
    store.confirm_subscriber("token-b", NOW + timedelta(minutes=1))
    assert asyncio.run(newsletter.send_issue(store, NOW)) == 2
    request = world["requests"][-1]
    assert request.url == "https://api.resend.com/emails/batch"
    assert request.headers["authorization"] == "Bearer re_test"
    emails = json.loads(request.content)
    assert [e["to"] for e in emails] == [["a@example.org"], ["b@example.org"]]
    for email, token in zip(emails, ("token-a", "token-b")):
        assert email["from"] == "Eyes <eyes@example.org>"
        assert f'/subscribe?unsubscribe={token}"' in email["html"]
        assert newsletter.UNSUBSCRIBE not in email["html"]
        assert email["headers"]["List-Unsubscribe"].endswith(f"/api/unsubscribe?token={token}>")

    sent = len(world["requests"])
    assert asyncio.run(newsletter.send_issue(store, NOW + timedelta(hours=1))) == 0
    assert len(world["requests"]) == sent
    store.confirm_subscriber("token-c", NOW + timedelta(hours=2))
    assert asyncio.run(newsletter.send_issue(store, NOW + timedelta(hours=3))) == 1
    assert [e["to"] for e in json.loads(world["requests"][-1].content)] == [["c@example.org"]]
    assert asyncio.run(newsletter.send_issue(store, NOW + timedelta(days=1))) == 3


def test_confirmation_email_links_to_the_sign_up_page(world):
    asyncio.run(newsletter.send_confirmation("a@example.org", "token-a"))
    email = json.loads(world["requests"][-1].content)
    assert email["to"] == ["a@example.org"] and "Confirm" in email["subject"]
    assert f'href="{newsletter.SITE_URL}/subscribe?confirm=token-a"' in email["html"]
