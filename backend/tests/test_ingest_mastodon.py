import asyncio
import json
from datetime import datetime, timezone

import httpx
import pytest

from eyes import ingest_mastodon
from eyes.ingest_mastodon import mentions_from_note, mentions_from_status

STATUS = {
    "id": "115785000000000000", "created_at": "2026-12-26T10:50:03.000Z", "language": "en-GB",
    "uri": "https://b.example/users/Ann/statuses/1", "url": "https://b.example/@Ann/1",
    "content": '<p>Tom &amp; Jo<br />said <a href="https://b.example/tags/SomeTag" '
               'class="mention hashtag" rel="tag">#<span>SomeTag</span></a></p>'
               "<p>#خبریں</p>",
    "reblog": None, "account": {"id": "9", "acct": "Ann@b.example", "username": "Ann"},
    "tags": [{"name": "sometag", "url": "https://a.example/tags/sometag"}]}


def test_status_becomes_mentions_with_plain_text():
    mentions = mentions_from_status(STATUS, "a.example")
    assert [(m.topic, m.display) for m in mentions] == [
        ("sometag", "#SomeTag"), ("خبریں", "#خبریں")]
    m = mentions[0]
    assert m.text == "Tom & Jo\nsaid #SomeTag\n#خبریں"
    assert (m.network, m.author, m.lang) == ("mastodon", "ann@b.example", "en")
    assert m.url == "https://b.example/@Ann/1"
    assert m.created_at == datetime(2026, 12, 26, 10, 50, 3, tzinfo=timezone.utc)


def test_same_author_has_one_id_on_every_instance():
    local = STATUS | {"account": {"acct": "Ann"}, "language": None}
    (m, *_) = mentions_from_status(local, "b.example")
    assert m.author == mentions_from_status(STATUS, "a.example")[0].author
    assert m.lang == "und"


def test_reblogs_ignored():
    assert mentions_from_status(STATUS | {"reblog": STATUS}, "a.example") == []


def test_accounts_bridged_from_bluesky_ignored():
    bridged = STATUS | {"account": {"acct": "ann.example@bsky.brid.gy"}}
    assert mentions_from_status(bridged, "a.example") == []


def test_accounts_marked_as_bots_ignored():
    bot = STATUS | {"account": STATUS["account"] | {"bot": True}}
    assert mentions_from_status(bot, "a.example") == []
    assert mentions_from_status(STATUS | {"account": STATUS["account"] | {"bot": False}}, "a.example")


class FakeCounter:
    def __init__(self):
        self.posts, self.authors, self.stop = [], [], asyncio.Event()

    def saw(self, network, now, posts=1):
        self.posts.append(posts)
        if len(self.posts) == 3:
            self.stop.set()

    def add(self, mention):
        self.authors.append(mention.author)


def test_run_pages_dedupes_across_instances_and_survives_a_failing_one(monkeypatch, caplog):
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.host == "bad.example":
            return httpx.Response(503)
        first_page = int(request.url.params["min_id"]) < 10 ** 18
        count = ingest_mastodon.PAGE_SIZE if first_page else 1
        return httpx.Response(200, json=[
            STATUS | {"id": str(10 ** 18 + i), "uri": f"https://b.example/{first_page}/{i}"}
            for i in range(count)])

    real_client = httpx.AsyncClient
    monkeypatch.setattr(ingest_mastodon.httpx, "AsyncClient", lambda **kw: real_client(
        transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(ingest_mastodon, "INSTANCES", ("bad.example", "a.example"))
    monkeypatch.setattr(ingest_mastodon, "MEMBERS_ONLY", ("c.example",))
    monkeypatch.setattr(ingest_mastodon, "POLL_SECONDS", 0.3)
    monkeypatch.setattr(ingest_mastodon, "RETRY_SECONDS", 0.05)

    counter = FakeCounter()
    asyncio.run(asyncio.wait_for(ingest_mastodon.run(counter, counter.stop), 10))
    assert counter.posts[:3] == [40, 1, 0]
    assert set(counter.authors) == {"ann@b.example"}
    assert sum("bad.example" in r.getMessage() for r in caplog.records
               if r.name == "eyes.ingest_mastodon") == 1
    assert sum(r.url.host == "bad.example" for r in requests) > 1
    assert all(r.headers["user-agent"] == ingest_mastodon.USER_AGENT for r in requests)
    assert {r.url.host for r in requests if r.url.params.get("local") == "true"} == {"c.example"}


def test_instance_that_shows_nothing_new_is_asked_less_often(monkeypatch):
    class Done(Exception):
        pass

    waits, answers = [], [True, False, False, False, False, False, True]

    async def poll(client, instance, since, counter, seen):
        if not answers:
            raise Done
        return since, answers.pop(0)

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(ingest_mastodon, "_poll", poll)
    monkeypatch.setattr(ingest_mastodon.asyncio, "sleep", sleep)
    with pytest.raises(Done):
        asyncio.run(ingest_mastodon._follow(None, "a.example", 7, None, {}))
    assert waits == [7, 20, 40, 80, 160, 300, 300, 20]


NOTE = {
    "id": "aabbcc", "createdAt": "2026-12-26T10:50:03.000Z", "text": "Tom & Jo said #SomeTag",
    "cw": None, "renote": None, "tags": ["sometag"], "files": [],
    "user": {"username": "Ann", "host": None, "isBot": False}}


def test_note_becomes_mentions_with_the_ids_mastodon_uses():
    (m,) = mentions_from_note(NOTE, "b.example")
    assert (m.network, m.author, m.topic, m.display, m.lang) == (
        "mastodon", "ann@b.example", "sometag", "#SomeTag", "und")
    assert m.url == "https://b.example/notes/aabbcc"
    assert m.created_at == datetime(2026, 12, 26, 10, 50, 3, tzinfo=timezone.utc)
    remote = NOTE | {"user": NOTE["user"] | {"host": "B.example"},
                     "uri": "https://b.example/users/Ann/statuses/1"}
    assert mentions_from_note(remote, "m.example")[0].author == m.author
    assert mentions_from_note(remote, "m.example")[0].url == remote["uri"]


def test_notes_of_bots_and_bridged_accounts_ignored():
    assert mentions_from_note(NOTE | {"user": NOTE["user"] | {"isBot": True}}, "b.example") == []
    bridged = NOTE | {"user": NOTE["user"] | {"host": "bsky.brid.gy"}}
    assert mentions_from_note(bridged, "b.example") == []


def test_note_with_a_warning_or_a_sensitive_file_carries_no_media():
    files = [{"type": "image/png", "thumbnailUrl": "https://b.example/small.png",
              "isSensitive": False}]
    (m,) = mentions_from_note(NOTE | {"files": files}, "b.example")
    assert (m.media, m.sensitive) == ("https://b.example/small.png", False)
    (m,) = mentions_from_note(NOTE | {"files": files, "cw": ""}, "b.example")
    assert (m.media, m.sensitive) == ("", True)
    (m,) = mentions_from_note(NOTE | {"files": [files[0] | {"isSensitive": True}]}, "b.example")
    assert (m.media, m.sensitive) == ("", True)


def test_misskey_server_is_paged_back_in_time_and_renotes_are_skipped(monkeypatch):
    bodies = []

    def handler(request):
        body = json.loads(request.content)
        bodies.append(body)
        first_page = len(bodies) == 1
        notes = [NOTE | {"id": f"{first_page}{i}", "createdAt": "2026-12-26T10:50:03.000Z"}
                 for i in range(ingest_mastodon.MISSKEY_PAGE_SIZE if first_page else 2)]
        notes[0] = notes[0] | {"text": None, "renote": NOTE}
        notes[1] = notes[1] | {"uri": "https://b.example/seen"}
        return httpx.Response(200, json=notes)

    async def poll():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await ingest_mastodon._poll_misskey(
                client, "m.example", 0, counter, {"https://b.example/seen": None})

    counter = FakeCounter()
    resume, new = asyncio.run(poll())
    assert new and counter.posts == [ingest_mastodon.MISSKEY_PAGE_SIZE - 2, 0]
    assert set(counter.authors) == {"ann@m.example"}
    assert bodies[0]["untilDate"] == resume >> 16 > bodies[0]["sinceDate"]
    assert bodies[1]["untilDate"] == 1798282203000
    assert len(bodies) == 2


def test_instances_are_listed_once():
    instances = (ingest_mastodon.INSTANCES + ingest_mastodon.MEMBERS_ONLY
                 + ingest_mastodon.MISSKEY)
    assert len(set(instances)) == len(instances) > 200


def test_tag_days_are_the_accounts_of_each_day_or_none_without_an_answer(monkeypatch):
    def handler(request):
        if request.url.path == "/api/v1/tags/down":
            return httpx.Response(503)
        return httpx.Response(200, json={"name": "خبریں", "history": [
            {"day": "1798329600", "accounts": "12", "uses": "20"},
            {"day": "1798243200", "accounts": "3", "uses": "4"}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(ingest_mastodon.httpx, "AsyncClient", lambda **kw: real_client(
        transport=httpx.MockTransport(handler), **kw))
    assert asyncio.run(ingest_mastodon.tag_days("خبریں")) == [12, 3]
    assert asyncio.run(ingest_mastodon.tag_days("down")) is None


def test_media_is_the_preview_of_the_first_picture_or_video():
    attachments = [{"type": "audio", "preview_url": None},
                   {"type": "image", "preview_url": "https://b.example/small.png"}]
    (m, *_) = mentions_from_status(STATUS | {"media_attachments": attachments}, "a.example")
    assert (m.media, m.sensitive) == ("https://b.example/small.png", False)
    assert mentions_from_status(STATUS, "a.example")[0].media == ""


def test_status_marked_sensitive_carries_no_media():
    attachments = [{"type": "image", "preview_url": "https://b.example/small.png"}]
    (m, *_) = mentions_from_status(
        STATUS | {"media_attachments": attachments, "sensitive": True}, "a.example")
    assert (m.media, m.sensitive) == ("", True)
