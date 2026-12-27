"""Mainstream coverage baselines: the GDELT DOC API and a list of news RSS feeds."""
import asyncio
import html
import json
import logging
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode

import httpx

from . import config, llm
from .models import Article, CoverageCheck

log = logging.getLogger("eyes.coverage")

SOURCES = ("gdelt", "rss")
USER_AGENT = "EyesCoverageCheck/1.0"

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_SPACING = 6.0   # seconds between requests; the documented limit is one per 5
GDELT_BACKOFF = 15.0  # extra wait before the single retry after a 429
GDELT_TIMEOUT = 45.0  # responses regularly take 10 to 30 seconds
GDELT_MIN_WORD = 3    # shorter keywords are rejected unless inside a phrase

WIKIDATA_URL = "https://www.wikidata.org/w/api.php"
# Wikimedia refuses clients that do not say who runs them.
WIKIDATA_USER_AGENT = "Eyes/0.1 (+https://github.com/MMEHDI0606/Eyes)"
# Languages whose Wikidata names are searched for a tag, by the script it is written
# in, after the language of the posts themselves.
SCRIPT_LANGS = {"ARABIC": ("ar", "fa", "ur"), "HEBREW": ("he",)}

FEEDS = json.loads(Path(__file__).with_name("feeds.json").read_text("utf-8"))["feeds"]
FEED_TIMEOUT = 20.0
FEED_CONCURRENCY = 30  # larger bursts made DNS lookups fail
FEED_CACHE_SECONDS = 15 * 60
MIN_FEEDS_FRACTION = 0.5  # with fewer feeds than this the RSS baseline is unreachable

_transport: httpx.AsyncBaseTransport | None = None  # replaced in tests
_clock = time.monotonic
_sleep = asyncio.sleep


class Unreachable(Exception):
    """A baseline could not be checked, which says nothing about coverage."""


@dataclass(frozen=True)
class Item:
    title: str
    url: str
    text: str  # title and description, plain and casefolded
    published: datetime
    description: str  # its first paragraph, plain


# ---- query terms --------------------------------------------------------------

def terms(display: str) -> list[str]:
    """Words of a hashtag: '#SomeEventName2' -> ['Some', 'Event', 'Name', '2']."""
    tag = display.lstrip("#＃")
    out = ""
    for i, c in enumerate(tag):
        prev, after = tag[i - 1:i], tag[i + 1:i + 2]
        if prev and (prev.isdigit() != c.isdigit()
                     or prev.islower() and c.isupper()
                     or prev.isupper() and c.isupper() and after.islower()):
            out += " "
        out += c
    return out.replace("_", " ").split() or [tag]


async def english_terms(words: list[str], lang: str) -> list[str] | None:
    """English search words for a tag in another script: the model's translation when
    one is configured, else the English name of the Wikidata item the tag names.
    None when neither knows it."""
    phrase = " ".join(words)
    translated = await llm.translate([phrase], lang)
    if translated and _latin(translated[0]):
        return re.findall(r"\w+", translated[0]) or None
    script = unicodedata.name(next((c for c in phrase if c.isalpha()), " "), "").split(" ")[0]
    async with httpx.AsyncClient(timeout=FEED_TIMEOUT, transport=_transport,
                                 headers={"User-Agent": WIKIDATA_USER_AGENT}) as client:
        for language in dict.fromkeys([lang, *SCRIPT_LANGS.get(script, ())]):
            if language in ("und", "en"):
                continue
            try:
                r = await client.get(WIKIDATA_URL, params={
                    "action": "wbsearchentities", "search": phrase, "language": language,
                    "uselang": "en", "type": "item", "limit": 1, "format": "json"})
                label = r.json()["search"][0]["display"]["label"]
            except (httpx.HTTPError, ValueError, LookupError, TypeError):
                continue  # no item by that name, or the search was busy
            if label["language"] in ("en", "mul") and _latin(label["value"]):
                return re.findall(r"\w+", label["value"]) or None
    return None


# ---- GDELT --------------------------------------------------------------------

_next_gdelt_slot = 0.0


async def _gdelt_slot() -> None:
    """Wait for this process's next turn. No await between read and write, so
    concurrent callers always reserve different slots."""
    global _next_gdelt_slot
    now = _clock()
    slot = max(now, _next_gdelt_slot)
    _next_gdelt_slot = slot + GDELT_SPACING
    if slot > now:
        await _sleep(slot - now)


def gdelt_query(words: list[str]) -> str:
    """All words in any order. A word too short to search alone forces a phrase, with
    the joined spelling as an alternative ("cop 30" or cop30)."""
    if len(words) == 1:
        return words[0]
    if all(len(w) >= GDELT_MIN_WORD for w in words):
        return " ".join(words)
    return f'("{" ".join(words)}" OR {"".join(words)})'


def _latin(text: str) -> bool:
    return all(unicodedata.name(c, "").startswith("LATIN") for c in text if c.isalpha())


def _gdelt_articles(body: dict) -> list[Article]:
    return [Article(title=a["title"], url=a["url"], publisher=a["domain"],
                    seen_at=datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ")
                    .replace(tzinfo=timezone.utc))
            for a in body.get("articles", [])]  # no matches is an empty object


async def _check_gdelt(words: list[str], now: datetime) -> CoverageCheck:
    query = gdelt_query(words)
    params = {"query": query, "mode": "artlist", "maxrecords": 75, "sort": "dateasc",
              "timespan": f"{config.COVERAGE_LOOKBACK_HOURS}h"}
    async with httpx.AsyncClient(timeout=GDELT_TIMEOUT, transport=_transport,
                                 headers={"User-Agent": USER_AGENT}) as client:
        try:
            await _gdelt_slot()
            r = await client.get(GDELT_URL, params={**params, "format": "json"})
            if r.status_code == 429:
                await _sleep(GDELT_BACKOFF)
                await _gdelt_slot()
                r = await client.get(GDELT_URL, params={**params, "format": "json"})
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise Unreachable(f"gdelt: {type(e).__name__} {str(e).splitlines()[:1]}") from e
    try:
        body = r.json()
    except ValueError as e:  # rejected queries come back as HTTP 200 with a plain sentence
        raise Unreachable(f"gdelt rejected {query!r}: {r.text.strip()[:120]}") from e
    articles = _gdelt_articles(body)
    if not articles and not _latin(query):
        # GDELT indexes English translations, so this says nothing about coverage.
        raise Unreachable(f"gdelt cannot search the script of {query!r}")
    return CoverageCheck("gdelt", query, f"{GDELT_URL}?{urlencode({**params, 'format': 'html'})}",
                         now, articles)


# ---- RSS ----------------------------------------------------------------------

_feed_cache: tuple[float, dict[str, list[Item]]] | None = None  # (fetched at, items by outlet)
_feed_lock = asyncio.Lock()


def _date(text: str) -> datetime | None:
    try:
        dt = parsedate_to_datetime(text)
    except ValueError:
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _plain(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(markup))).split())


def parse_feed(content: bytes) -> list[Item]:
    """Dated items of an RSS 0.9x/1.0/2.0 or Atom document."""
    items = []
    for node in ET.fromstring(content.strip()).iter():
        if node.tag.rpartition("}")[2] not in ("item", "entry"):
            continue
        fields: dict[str, str] = {}
        for child in node:
            name = child.tag.rpartition("}")[2]
            text = "".join(child.itertext()).strip()
            if name == "link" and not text and child.get("rel", "alternate") == "alternate":
                text = child.get("href", "")
            if text:
                fields.setdefault(name, text)
        published = _date(next((fields[k] for k in ("pubDate", "published", "date", "updated")
                                if k in fields), ""))
        if published is None:
            continue
        title = _plain(fields.get("title", ""))
        markup = fields.get("description") or fields.get("summary", "")
        description = _plain(markup)
        first = next(filter(None, map(_plain, markup.split("</p>"))), "")
        items.append(Item(title, fields.get("link") or fields.get("guid", ""),
                          f"{title} {description}".casefold(), published, first))
    return items


async def _fetch_feed(client: httpx.AsyncClient, limit: asyncio.Semaphore,
                      feed: dict) -> list[Item] | None:
    try:
        async with limit, asyncio.timeout(FEED_TIMEOUT):
            r = await client.get(feed["url"])
        r.raise_for_status()
        return parse_feed(r.content)
    except (httpx.HTTPError, httpx.InvalidURL, TimeoutError, ET.ParseError) as e:
        log.info("feed %s failed: %s", feed["name"], type(e).__name__)
        return None


async def _feed_items() -> dict[str, list[Item]]:
    global _feed_cache
    async with _feed_lock:
        if _feed_cache and _clock() - _feed_cache[0] < FEED_CACHE_SECONDS:
            return _feed_cache[1]
        async with httpx.AsyncClient(timeout=FEED_TIMEOUT, transport=_transport,
                                     follow_redirects=True,
                                     headers={"User-Agent": USER_AGENT}) as client:
            limit = asyncio.Semaphore(FEED_CONCURRENCY)
            results = await asyncio.gather(*(_fetch_feed(client, limit, f) for f in FEEDS))
        items = {f["name"]: r for f, r in zip(FEEDS, results) if r is not None}
        log.info("fetched %d of %d feeds", len(items), len(FEEDS))
        if len(items) < len(FEEDS) * MIN_FEEDS_FRACTION:
            raise Unreachable(f"rss: only {len(items)} of {len(FEEDS)} feeds answered")
        _feed_cache = (_clock(), items)
        return items


async def headlines(now: datetime) -> tuple[int, list[tuple[dict, Item]]]:
    """(feeds that answered, their items as (feed, item), newest first). Items dated
    after `now` are left out: some feeds publish with their clocks set ahead."""
    feeds = {f["name"]: f for f in FEEDS}
    by_outlet = await _feed_items()
    newest: dict[str, tuple[dict, Item]] = {}
    for outlet, items in by_outlet.items():
        for item in items:
            if item.url and item.title and item.published <= now:
                newest.setdefault(item.url, (feeds[outlet], item))
    return len(by_outlet), sorted(newest.values(), key=lambda pair: pair[1].published,
                                  reverse=True)


def _pattern(word: str) -> str:
    """Whole word when short, word start when longer (plurals, case endings), anywhere
    in the text for scripts without letter case, which attach prefixes or omit spaces."""
    word = word.casefold()
    if word.isdigit():
        return rf"(?<!\d){word}(?!\d)"
    if word.upper() == word.lower():
        return re.escape(word)
    letter = r"[^\W\d_]"
    return rf"(?<!{letter}){re.escape(word)}" + (rf"(?!{letter})" if len(word) <= 3 else "")


def matcher(words: list[str]):
    """Predicate over Item.text: every word in any order, or the tag written as one word."""
    each = [re.compile(_pattern(w)) for w in words]
    joined = re.compile(_pattern("".join(words)))
    return lambda text: all(p.search(text) for p in each) or bool(joined.search(text))


async def _check_rss(spellings: list[list[str]], now: datetime) -> CoverageCheck:
    matchers = [matcher(words) for words in spellings]
    since = now - timedelta(hours=config.COVERAGE_LOOKBACK_HOURS)
    articles = [Article(i.title, i.url, outlet, min(i.published, now))
                for outlet, items in (await _feed_items()).items()
                for i in items if i.published >= since and any(m(i.text) for m in matchers)]
    return CoverageCheck("rss", " / ".join(" ".join(words) for words in spellings), "",
                         now, articles)


async def check(display: str, lang: str, now: datetime) -> list[CoverageCheck]:
    """One check per source in SOURCES order. A source that could not be checked is
    missing from the list; a check without articles means it was searched and had none.
    A tag in another script is searched in GDELT by its English name, and in the feeds
    by both spellings."""
    words = terms(display)
    english = None if _latin(display) else await english_terms(words, lang)
    results = await asyncio.gather(
        _check_gdelt(english or words, now),
        _check_rss([words, english] if english else [words], now),
        return_exceptions=True)
    checks = []
    for result in results:
        if isinstance(result, Unreachable):
            log.warning("baseline unreachable: %s", result)
        elif isinstance(result, BaseException):
            raise result
        else:
            checks.append(result)
    return checks
