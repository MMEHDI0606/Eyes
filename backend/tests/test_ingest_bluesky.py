import asyncio
import copy
import json
from datetime import datetime, timedelta, timezone

import pytest
import websockets

from eyes import ingest_bluesky
from eyes.ingest_bluesky import mentions_from_event

EVENT = {
    "$type": "network.bsky.jetstream.subscribeEvents#commit",
    "collection": "app.bsky.feed.post", "did": "did:plc:abc", "operation": "create",
    "record": {
        "$type": "app.bsky.feed.post", "createdAt": "2026-12-26T10:51:14.870Z",
        "facets": [
            {"features": [{"$type": "app.bsky.richtext.facet#tag", "tag": "أخبار"}],
             "index": {"byteEnd": 11, "byteStart": 0}},
            {"features": [{"$type": "app.bsky.richtext.facet#link", "uri": "https://a.example"}],
             "index": {"byteEnd": 20, "byteStart": 12}}],
        "langs": ["ar-EG", "en"], "tags": ["Hidden"], "text": "#أخبار #Typed"},
    "rev": "3n5kwwala3h24", "rkey": "3n5kww5aen22w", "seq": 30040442485,
    "time": "2026-12-26T10:51:19.761684Z", "witnessedAt": "2026-12-26T10:51:19.761684Z"}


def changed(record=None, **fields):
    event = copy.deepcopy(EVENT) | fields
    event["record"].update(record or {})
    return event


def test_post_becomes_one_mention_per_topic():
    mentions = mentions_from_event(EVENT)
    assert [(m.topic, m.display) for m in mentions] == [
        ("hidden", "#Hidden"), ("أخبار", "#أخبار"), ("typed", "#Typed")]
    m = mentions[1]
    assert (m.network, m.author, m.lang) == ("bluesky", "did:plc:abc", "ar")
    assert m.url == "https://bsky.app/profile/did:plc:abc/post/3n5kww5aen22w"
    assert m.created_at == datetime(2026, 12, 26, 10, 51, 14, 870000, tzinfo=timezone.utc)


def test_missing_language_is_und():
    for langs in (None, []):
        assert mentions_from_event(changed({"langs": langs}))[0].lang == "und"


def test_reposts_deletes_and_updates_ignored():
    assert mentions_from_event(changed(collection="app.bsky.feed.repost")) == []
    assert mentions_from_event(changed(operation="update")) == []
    delete = {k: v for k, v in changed(operation="delete").items() if k != "record"}
    assert mentions_from_event(delete) == []
    assert mentions_from_event({"$type": "#info", "name": "OutdatedCursor"}) == []


@pytest.mark.parametrize("record", [
    {"createdAt": "yesterday"}, {"createdAt": None}, {"text": None}, {"langs": [1]},
    {"facets": [{}]}, {"facets": "x"}, {"tags": [3]}])
def test_malformed_records_ignored(record):
    assert mentions_from_event(changed(record)) == []


class FakeCounter:
    def __init__(self, enough):
        self.seen, self.topics = [], []
        self.enough, self.stop = enough, asyncio.Event()

    def saw(self, network, now, posts=1):
        self.seen.append(now)
        if len(self.seen) == self.enough:
            self.stop.set()

    def add(self, mention):
        self.topics.append(mention.topic)


def test_run_reconnects_with_cursor_and_stops(monkeypatch):
    witnessed = datetime.now(timezone.utc) - timedelta(seconds=5)
    paths = []

    async def server(ws):
        paths.append(ws.request.path)
        event = changed(witnessedAt=witnessed.isoformat())
        await ws.send(json.dumps({"$type": "message", "payload": event}))
        if len(paths) > 1:
            await ws.wait_closed()

    async def scenario():
        counter = FakeCounter(enough=2)
        async with websockets.serve(server, "127.0.0.1", 0, subprotocols=["xrpc.v1.json"]) as s:
            port = s.sockets[0].getsockname()[1]
            monkeypatch.setattr(ingest_bluesky, "URL", f"ws://127.0.0.1:{port}/?kinds=commit")
            await asyncio.wait_for(ingest_bluesky.run(counter, counter.stop), 15)
        return counter

    counter = asyncio.run(scenario())
    assert counter.seen == [witnessed, witnessed]
    assert "cursor" not in paths[0]
    cursor = int(paths[1].split("cursor=")[1])
    assert abs(cursor - witnessed.timestamp() * 1e6) < 2


def image(link="bafyimage"):
    return {"$type": "app.bsky.embed.images",
            "images": [{"alt": "", "image": {"$type": "blob", "ref": {"$link": link}}}]}


@pytest.mark.parametrize("embed, media", [
    (image(), "https://cdn.bsky.app/img/feed_thumbnail/plain/did:plc:abc/bafyimage@jpeg"),
    ({"$type": "app.bsky.embed.recordWithMedia", "media": image("bafyquoted"), "record": {}},
     "https://cdn.bsky.app/img/feed_thumbnail/plain/did:plc:abc/bafyquoted@jpeg"),
    ({"$type": "app.bsky.embed.video", "video": {"ref": {"$link": "bafyvideo"}}},
     "https://video.bsky.app/watch/did:plc:abc/bafyvideo/thumbnail.jpg"),
    ({"$type": "app.bsky.embed.external", "external": {"uri": "https://a.example"}}, ""),
    ({"$type": "app.bsky.embed.images", "images": []}, ""),
    (None, ""),
])
def test_media_is_the_preview_of_the_first_attachment(embed, media):
    (m, *_) = mentions_from_event(changed({"embed": embed}))
    assert (m.media, m.sensitive) == (media, False)


def test_self_labelled_post_is_sensitive_and_carries_no_media():
    labels = {"$type": "com.atproto.label.defs#selfLabels", "values": [{"val": "porn"}]}
    (m, *_) = mentions_from_event(changed({"embed": image(), "labels": labels}))
    assert (m.media, m.sensitive) == ("", True)
