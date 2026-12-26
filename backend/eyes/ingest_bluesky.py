"""Bluesky ingestion from Jetstream v2 (https://bsky.network/docs/jetstream/)."""
import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone

import websockets

from . import config, topics
from .counter import Counter
from .models import Mention

log = logging.getLogger("eyes.ingest_bluesky")

COLLECTION = "app.bsky.feed.post"  # reposts are app.bsky.feed.repost
URL = ("wss://jetstream.us-east.bsky.network/xrpc/network.bsky.jetstream.subscribeEvents"
       f"?collections={COLLECTION}&kinds=commit")
MAX_BACKOFF_SECONDS = 60


def _time(value: str) -> datetime:
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _is_new_post(event: dict) -> bool:
    return event.get("operation") == "create" and event.get("collection") == COLLECTION


def _media(did: str, embed: dict) -> str:
    """Preview image address of a post's first image or video, "" if it has none."""
    try:
        if embed["$type"] == "app.bsky.embed.recordWithMedia":
            embed = embed["media"]
        if embed["$type"] == "app.bsky.embed.images":
            blob = embed["images"][0]["image"]["ref"]["$link"]
            return f"https://cdn.bsky.app/img/feed_thumbnail/plain/{did}/{blob}@jpeg"
        if embed["$type"] == "app.bsky.embed.video":
            return f"https://video.bsky.app/watch/{did}/{embed['video']['ref']['$link']}/thumbnail.jpg"
    except (KeyError, IndexError, TypeError):
        pass
    return ""


def mentions_from_event(event: dict) -> list[Mention]:
    """Mentions in one Jetstream event (the frame's `payload`). Empty for anything that
    is not a new post, and for records that break the post schema, which nobody enforces."""
    if not _is_new_post(event):
        return []
    try:
        record = event["record"]
        did, text = event["did"], record["text"]
        tags = list(record.get("tags") or [])
        for facet in record.get("facets") or []:
            tags += [f["tag"] for f in facet["features"]
                     if f["$type"] == "app.bsky.richtext.facet#tag"]
        found = topics.extract(text, tags)
        if not found:
            return []
        lang = (record.get("langs") or ["und"])[0].split("-")[0].lower() or "und"
        created_at = _time(record["createdAt"])
        # Self-labels: adult content, graphic media, or "do not show to logged-out users".
        sensitive = bool((record.get("labels") or {}).get("values"))
    except (KeyError, TypeError, ValueError, AttributeError):
        return []
    url = f"https://bsky.app/profile/{did}/post/{event['rkey']}"
    media = "" if sensitive else _media(did, record.get("embed") or {})
    return [Mention("bluesky", did, key, display, lang, created_at, url, text, media, sensitive)
            for key, display in found]


async def _consume(counter: Counter) -> None:
    resume_at: datetime | None = None
    backoff = 1
    while True:
        url = URL
        if resume_at:
            # A time cursor is clamped to what the server still holds; a sequence number
            # that is too old would be refused. Posts older than two buckets are useless.
            oldest = datetime.now(timezone.utc) - timedelta(seconds=2 * config.WINDOW_SECONDS)
            url += f"&cursor={int(max(resume_at, oldest).timestamp() * 1_000_000)}"
        try:
            async with websockets.connect(
                    url, subprotocols=["xrpc.v1.json"], close_timeout=2) as ws:
                log.info("connected to Jetstream")
                async for frame in ws:
                    event = json.loads(frame).get("payload", {})
                    if not _is_new_post(event):
                        continue
                    backoff = 1
                    resume_at = _time(event.get("witnessedAt") or event["time"])
                    # Stream time, so that posts replayed after a reconnect fill the gap.
                    counter.saw("bluesky", resume_at)
                    for mention in mentions_from_event(event):
                        counter.add(mention)
            reason = "closed by server"
        except (OSError, websockets.WebSocketException) as e:
            reason = repr(e)
        log.warning("Jetstream disconnected (%s), retrying in %ds", reason, backoff)
        await asyncio.sleep(backoff)
        backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)


async def run(counter: Counter, stop: asyncio.Event) -> None:
    """Read new posts until `stop` is set, reconnecting forever."""
    async with asyncio.TaskGroup() as group:
        consumer = group.create_task(_consume(counter))
        await stop.wait()
        consumer.cancel()
