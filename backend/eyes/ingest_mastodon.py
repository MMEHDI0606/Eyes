"""Mastodon ingestion by polling public federated timelines, which need no token on the
instances below. Together they see posts from thousands of servers."""
import asyncio
import html
import logging
import re
from datetime import datetime, timezone

import httpx

from . import config, topics
from .counter import Counter
from .models import Mention

log = logging.getLogger("eyes.ingest_mastodon")

# Each must answer /api/v1/timelines/public without auth, and its accounts must live on
# the same domain as its API, or one author would get two ids.
INSTANCES = ("mas.to", "mastodon.world", "mastodonapp.uk", "mstdn.jp", "piaille.fr", "c.im")
# Accounts mirrored from Bluesky: counting them would let one network pass as two.
BRIDGE_SUFFIX = "@bsky.brid.gy"
USER_AGENT = "Eyes/0.1 (+https://github.com/MMEHDI0606/Eyes)"

# The largest server, asked how many of its accounts used a tag on each recent day.
HISTORY_INSTANCE = "mastodon.social"

POLL_SECONDS = 20
RETRY_SECONDS = 60
PAGE_SIZE = 40  # the API maximum
MAX_PAGES = 5  # per poll: at most 75 requests per 5 minutes, the limit is 300
# Remote posts are listed by creation time but arrive later, so read this far behind.
LAG_SECONDS = 30
REMEMBERED_POSTS = 20_000

_LINE_END = re.compile(r"<br\s*/?>|</(?:p|li|blockquote|pre|h\d)>", re.I)
_TAG = re.compile(r"<[^>]+>")


def _plain(content: str) -> str:
    return html.unescape(_TAG.sub("", _LINE_END.sub("\n", content))).strip()


def _status_id(timestamp: float) -> int:
    """The smallest status id for a time: ids hold milliseconds above 16 low bits."""
    return int(timestamp * 1000) << 16


def mentions_from_status(status: dict, instance: str) -> list[Mention]:
    """Mentions in one status read from `instance`. Empty for reblogs and bridged accounts."""
    acct = status["account"]["acct"].lower()
    if status.get("reblog") or acct.endswith(BRIDGE_SUFFIX):
        return []
    text = _plain(status["content"])
    author = acct if "@" in acct else f"{acct}@{instance}"
    lang = (status.get("language") or "und").split("-")[0].lower()
    created_at = datetime.fromisoformat(status["created_at"])
    url = status.get("url") or status["uri"]
    sensitive = bool(status.get("sensitive"))
    media = "" if sensitive else next(
        (a.get("preview_url") or "" for a in status.get("media_attachments") or []
         if a.get("type") in ("image", "gifv", "video")), "")
    return [Mention("mastodon", author, key, display, lang, created_at, url, text, media, sensitive)
            for key, display in topics.extract(text, [t["name"] for t in status["tags"]])]


async def tag_days(tag: str) -> list[int] | None:
    """Accounts that used a tag on each of the last seven days, today first. None when
    the server did not answer."""
    try:
        async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=10) as client:
            response = await client.get(f"https://{HISTORY_INSTANCE}/api/v1/tags/{tag}")
            response.raise_for_status()
            return [int(day["accounts"]) for day in response.json()["history"]]
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
        log.warning("no tag history from %s: %r", HISTORY_INSTANCE, e)
        return None


async def _poll(client: httpx.AsyncClient, instance: str, since: int, counter: Counter,
                seen: dict[str, None]) -> int:
    """Read statuses with ids after `since`, oldest page first. Returns where to resume."""
    now = datetime.now(timezone.utc).timestamp()
    since = max(since, _status_id(now - config.WINDOW_SECONDS))
    until = _status_id(now - LAG_SECONDS)
    for _ in range(MAX_PAGES):
        response = await client.get(
            f"https://{instance}/api/v1/timelines/public",
            params={"limit": PAGE_SIZE, "min_id": since, "max_id": until})
        response.raise_for_status()
        statuses = response.json()
        fresh = [s for s in statuses if s["uri"] not in seen and not s.get("reblog")]
        counter.saw("mastodon", datetime.now(timezone.utc), len(fresh))
        for status in fresh:
            seen[status["uri"]] = None
            for mention in mentions_from_status(status, instance):
                counter.add(mention)
        while len(seen) > REMEMBERED_POSTS:
            del seen[next(iter(seen))]
        if len(statuses) < PAGE_SIZE:
            return until
        since = max(int(s["id"]) for s in statuses)
    return since


async def _follow(client: httpx.AsyncClient, instance: str, delay: float, counter: Counter,
                  seen: dict[str, None]) -> None:
    await asyncio.sleep(delay)
    since = _status_id(datetime.now(timezone.utc).timestamp() - LAG_SECONDS - POLL_SECONDS)
    failing = False
    while True:
        try:
            since = await _poll(client, instance, since, counter, seen)
            if failing:
                log.info("%s is answering again", instance)
            failing = False
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
            if not failing:
                log.warning("%s failed, retrying every %ds: %r", instance, RETRY_SECONDS, e)
            failing = True
        await asyncio.sleep(RETRY_SECONDS if failing else POLL_SECONDS)


async def run(counter: Counter, stop: asyncio.Event) -> None:
    """Poll every instance until `stop` is set."""
    seen: dict[str, None] = {}  # posts already read, from any instance, oldest first
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=15) as client:
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(_follow(client, instance, i * POLL_SECONDS / len(INSTANCES),
                                               counter, seen))
                     for i, instance in enumerate(INSTANCES)]
            await stop.wait()
            for task in tasks:
                task.cancel()
