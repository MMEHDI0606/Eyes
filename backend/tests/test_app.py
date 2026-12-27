import asyncio
import csv
import io
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from eyes import config, coverage, llm, newsletter
from eyes.app import app, refresh_wire
from eyes.models import Article, CoverageCheck, Mention, OPEN_GAP
from eyes.store import Store, iso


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


@pytest.fixture
def mail(monkeypatch):
    """A client, its store, and the emails the app hands to Resend."""
    sent = []

    def handle(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "e-1"})

    monkeypatch.setattr(newsletter, "_transport", httpx.MockTransport(handle))
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("EYES_NEWSLETTER_FROM", "Eyes <eyes@example.org>")
    store = app.state.store = Store(":memory:")
    return TestClient(app), store, sent


def test_subscribing_emails_a_link_and_only_the_link_confirms(mail):
    client, store, sent = mail
    assert client.post("/api/subscribe", json={"email": " Reader@Example.org "}).status_code == 202
    assert [e["to"] for e in sent] == [["reader@example.org"]]
    token = store.subscriber("reader@example.org")["token"]
    assert f"/subscribe?confirm={token}" in sent[0]["html"]
    assert store.confirmed_subscribers() == []

    assert client.post("/api/subscribe/confirm?token=wrong").status_code == 404
    assert client.post(f"/api/subscribe/confirm?token={token}").status_code == 204
    assert client.post(f"/api/subscribe/confirm?token={token}").status_code == 204
    assert [r["email"] for r in store.confirmed_subscribers()] == ["reader@example.org"]

    assert client.post(f"/api/unsubscribe?token={token}").status_code == 204
    assert client.post(f"/api/unsubscribe?token={token}").status_code == 204
    assert store.subscriber("reader@example.org") is None


def test_subscribing_twice_does_not_email_twice_or_tell_who_is_subscribed(mail):
    client, store, sent = mail
    for _ in range(2):
        assert client.post("/api/subscribe", json={"email": "a@example.org"}).status_code == 202
    assert len(sent) == 1
    store.confirm_subscriber(store.subscriber("a@example.org")["token"], datetime.now(timezone.utc))
    store.db.execute("UPDATE subscribers SET asked_at = '2026-01-01T00:00:00Z'")
    assert client.post("/api/subscribe", json={"email": "a@example.org"}).status_code == 202
    assert len(sent) == 1


def test_unanswered_sign_up_is_asked_again_after_an_hour_with_the_same_link(mail):
    client, store, sent = mail
    client.post("/api/subscribe", json={"email": "a@example.org"})
    token = store.subscriber("a@example.org")["token"]
    store.db.execute("UPDATE subscribers SET asked_at = ?",
                     (iso(datetime.now(timezone.utc) - timedelta(hours=2)),))
    assert client.post("/api/subscribe", json={"email": "a@example.org"}).status_code == 202
    assert len(sent) == 2 and f"confirm={token}" in sent[1]["html"]


def test_sign_ups_are_refused_when_wrong_too_many_or_not_set_up(mail, monkeypatch):
    client, store, sent = mail
    for bad in ("", "reader", "a@b", "a b@example.org", "a@example.org\nBcc: x@example.org"):
        assert client.post("/api/subscribe", json={"email": bad}).status_code == 422
    now = datetime.now(timezone.utc)
    for n in range(40):
        store.ask_subscriber(f"{n}@example.org", f"token-{n}", now)
    assert client.post("/api/subscribe", json={"email": "late@example.org"}).status_code == 429
    monkeypatch.delenv("RESEND_API_KEY")
    assert client.post("/api/subscribe", json={"email": "a@example.org"}).status_code == 503
    assert sent == [] and store.subscriber("late@example.org") is None


def test_sign_up_is_not_recorded_when_the_email_cannot_be_sent(mail, monkeypatch):
    client, store, _ = mail
    monkeypatch.setattr(newsletter, "_transport",
                        httpx.MockTransport(lambda request: httpx.Response(403)))
    assert client.post("/api/subscribe", json={"email": "a@example.org"}).status_code == 502
    assert store.subscriber("a@example.org") is None


@pytest.fixture
def feeds(monkeypatch):
    """Headlines the feeds return, newest first, as (feed language, URL), and what the
    model was asked. The model answers each title in capitals, or fails when told to."""
    state = {"found": [], "asked": [], "shown": [], "fails": False}

    async def headlines(now):
        return 2, [({"name": "Outlet", "lang": lang},
                    coverage.Item(f"title {url}", url, "", now, ""))
                   for lang, url in state["found"]]

    async def translate(texts, lang):
        state["asked"].append((texts, lang))
        state["shown"].append(english())
        return None if state["fails"] else [t.upper() for t in texts]

    monkeypatch.setattr(coverage, "headlines", headlines)
    monkeypatch.setattr(llm, "translate", translate)
    monkeypatch.setattr("eyes.app._translated", {})
    monkeypatch.setattr("eyes.app.WIRE_TRANSLATED_PER_CALL", 2)
    monkeypatch.setattr("eyes.app.WIRE_TRANSLATE_CALLS", 2)
    monkeypatch.setattr(app.state, "wire", None, raising=False)
    return state


def english() -> dict[str, str | None]:
    return {h["url"]: h["title_en"] for h in TestClient(app).get("/api/wire").json()["headlines"]}


def test_wire_headlines_in_other_languages_are_translated_once(feeds):
    feeds["found"] = [("ar", "a"), ("en", "b"), ("en-GB", "c"), ("", "d"), ("FR", "e")]
    asyncio.run(refresh_wire())
    known = dict.fromkeys("bcd") | {"a": "TITLE A", "e": "TITLE E"}
    assert english() == known

    feeds["found"].insert(0, ("de", "f"))
    asyncio.run(refresh_wire())
    assert feeds["asked"] == [(["title a", "title e"], None), (["title f"], None)]
    # Each time the wire was served before the model was asked, with what was known.
    assert feeds["shown"] == [dict.fromkeys("abcde"), known | {"f": None}]
    assert english() == known | {"f": "TITLE F"}


def test_failed_translation_is_tried_again_at_the_next_refresh(feeds):
    feeds["found"], feeds["fails"] = [("ar", "a")], True
    asyncio.run(refresh_wire())
    assert english() == {"a": None}
    feeds["fails"] = False
    asyncio.run(refresh_wire())
    assert [texts for texts, _ in feeds["asked"]] == [["title a"], ["title a"]]
    assert english() == {"a": "TITLE A"}


def test_each_refresh_translates_a_limited_number_of_headlines_newest_first(feeds):
    feeds["found"] = [("es", url) for url in "abcde"]
    asyncio.run(refresh_wire())
    assert [texts for texts, _ in feeds["asked"]] == [["title a", "title b"],
                                                      ["title c", "title d"]]
    assert english()["e"] is None
    asyncio.run(refresh_wire())
    assert [texts for texts, _ in feeds["asked"]][2:] == [["title e"]]
    assert english()["e"] == "TITLE E"


def test_translation_of_a_headline_that_left_the_wire_is_forgotten(feeds):
    feeds["found"] = [("es", "a"), ("es", "b")]
    asyncio.run(refresh_wire())
    feeds["found"] = [("es", "a")]
    asyncio.run(refresh_wire())
    feeds["found"] = [("es", "a"), ("es", "b")]
    asyncio.run(refresh_wire())
    assert [texts for texts, _ in feeds["asked"]] == [["title a", "title b"], ["title b"]]
    assert english() == {"a": "TITLE A", "b": "TITLE B"}
