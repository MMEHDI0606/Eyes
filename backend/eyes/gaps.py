"""Turns spikes into coverage gaps and follows each gap until coverage arrives."""
import json
import logging
from datetime import datetime, timedelta
from sqlite3 import Row
from urllib.parse import urlsplit

from . import baseline, config, coverage, ingest_mastodon, llm
from .models import LAG, NETWORKS, OPEN_GAP
from .store import Store, iso

log = logging.getLogger("eyes.gaps")

MAX_CHECKS = 5  # coverage checks per evaluate call; one can take 40 s when GDELT is busy
RECHECK_EVERY = timedelta(minutes=30)
RECHECK_FOR = timedelta(hours=48)
FLAGGED = "public_affairs"  # the label a topic needs from the model to be flagged
HISTORY_EVERY = timedelta(hours=1)  # a story can make a habit's tag rise within the day


def _outlet(url: str, publisher: str) -> str:
    """GDELT names an outlet by domain and RSS by title, so the article's host
    identifies it across sources when there is one."""
    return (urlsplit(url).hostname or publisher).removeprefix("www.")


def outlets(articles: list[dict]) -> int:
    return len({_outlet(a["url"], a["publisher"]) for a in articles})


def left_out(row: Row) -> bool:
    """Whether a topic is neither shown nor flagged for what its posts are: many marked
    sensitive by their authors, or mostly pictures."""
    return (row["sensitive"] >= config.SENSITIVE_SHARE * row["authors"]
            or row["media"] >= config.MEDIA_SHARE * (row["authors"] - row["sensitive"]))


def habit(store: Store, topic: str) -> bool:
    """Whether the topic's tag is in use every day, by the daily accounts stored for it.
    A tag with none stored is not taken for one."""
    days = store.tag_days(topic) or []
    return any(days) and sum(d >= config.HABIT_SHARE * max(days)
                             for d in days[1:]) >= config.HABIT_DAYS


async def learn_habits(store: Store, topics: list[str], now: datetime, history) -> None:
    """Fetch and store the daily accounts of each tag that has none newer than
    HISTORY_EVERY."""
    for topic in topics:
        if store.tag_days(topic, iso(now - HISTORY_EVERY)) is None:
            days = await history(topic)
            if days is None:
                break  # the server is not answering: older answers stay in use
            store.set_tag_days(topic, now, days)
    store.commit()


async def run_check(store: Store, topic: str, display: str, lang: str, now: datetime,
                 check) -> tuple[int, bool, datetime | None]:
    """Run and store a coverage check: (publishers, every source reachable, when the
    number of publishers passed the coverage floor)."""
    checks = await check(display, lang, now)
    for c in checks:
        store.add_coverage_check(topic, c)
    store.commit()
    outlets: set[str] = set()
    passed_floor = None
    for a in sorted((a for c in checks for a in c.articles), key=lambda a: a.seen_at):
        outlets.add(_outlet(a.url, a.publisher))
        if passed_floor is None and len(outlets) > config.COVERAGE_FLOOR:
            passed_floor = a.seen_at
    return (len(outlets), {c.source for c in checks}.issuperset(coverage.SOURCES),
            passed_floor)


def _settled(recent: list[Row]) -> bool:
    """These checks already found coverage, or reached every source."""
    articles = [a for r in recent for a in json.loads(r["articles"])]
    return (outlets(articles) > config.COVERAGE_FLOOR
            or {r["source"] for r in recent}.issuperset(coverage.SOURCES))


async def translate_samples(store: Store, topic: str, lang: str) -> None:
    """Store English translations of the topic's sample posts that have none."""
    foreign = [s for s in store.samples_for(topic) if s["lang"] != "en" and not s["text_en"]]
    if foreign:
        for s, text in zip(foreign, await llm.translate([s["text"] for s in foreign], lang) or []):
            store.set_translation(s["url"], text)
        store.commit()


async def _enrich(store: Store, gap_id: int, topic: str, display: str, lang: str) -> None:
    samples = store.samples_for(topic)
    if not samples:
        return
    await translate_samples(store, topic, lang)
    summary = await llm.summarize(display, [s["text"] for s in samples])
    if summary:
        store.update_gap(gap_id, summary=summary)


async def _flag(store: Store, row: Row, z: float, large: bool, now: datetime,
                check) -> int | None:
    """`large` is whether the topic passes the spike rule with MIN_AUTHORS."""
    topic, display, lang = row["topic"], row["display"], row["lang"]
    publishers, reachable, _ = await run_check(store, topic, display, lang, now, check)
    if publishers > config.COVERAGE_FLOOR or not reachable:
        return None
    samples = store.samples_for(topic)
    topic_class = await llm.classify(display, [s["text"] for s in samples]) if samples else None
    # Without a label a large topic is still flagged, so Eyes works with no model.
    if topic_class != FLAGGED and (topic_class or not large):
        return None
    gap_id = store.insert_gap(
        topic=topic, display=display, lang=lang, state=OPEN_GAP, flagged_at=now, robust_z=z,
        authors=row["authors"], networks=json.loads(row["by_network"]), publishers=publishers)
    store.update_gap(gap_id, topic_class=topic_class)
    store.commit()
    log.info("coverage gap %d: %s, %d authors, %d publishers",
             gap_id, display, row["authors"], publishers)
    await _enrich(store, gap_id, topic, display, lang)
    return gap_id


async def _recheck(store: Store, gap: Row, now: datetime, check) -> int | None:
    """Re-check an open gap. Its id when coverage arrived."""
    publishers, _, covered_at = await run_check(
        store, gap["topic"], gap["display"], gap["lang"], now, check)
    if covered_at is None:
        return None
    lag = (covered_at - datetime.fromisoformat(gap["flagged_at"])).total_seconds() / 3600
    store.update_gap(gap["id"], state=LAG, covered_at=covered_at, lag_hours=max(lag, 0.0),
                     publishers=publishers, updated_at=now)
    return gap["id"]


async def evaluate(store: Store, now: datetime, check=coverage.check,
                   history=ingest_mastodon.tag_days) -> list[int]:
    """One detection pass. Returns ids of gaps created or changed."""
    (bucket,) = config.previous_buckets(config.bucket_start(now), 1)
    changed: list[int] = []
    spiking: set[str] = set()
    # Most active first, as bucket_topics sorts. Topics whose recent check could not
    # reach every source wait behind all other work so they cannot use up every call.
    candidates: list[tuple[Row, float, bool]] = []
    retries: list[tuple[Row, float, bool]] = []
    for row in store.bucket_topics(bucket):
        if row["authors"] < config.LOW_MIN_AUTHORS:
            break
        if left_out(row):
            continue
        is_spiking, z = baseline.spiking(store, row["topic"], bucket, config.LOW_MIN_AUTHORS)
        if not is_spiking:
            continue
        spiking.add(row["topic"])
        gap = store.active_gap(row["topic"])
        if gap:
            store.update_gap(gap["id"], robust_z=z, authors=row["authors"],
                             networks=json.loads(row["by_network"]), updated_at=now)
            changed.append(gap["id"])
        elif store.busy_days(row["topic"], bucket, row["authors"]) < config.REPEAT_DAYS:
            recent = store.coverage_checks(row["topic"], now - RECHECK_EVERY)
            if not _settled(recent):
                large = baseline.spiking(store, row["topic"], bucket)[0]
                (retries if recent else candidates).append((row, z, large))

    # Missing ingestion data is not evidence that a spike ended.
    if store.observed_buckets(bucket).get(bucket, set()).issuperset(NETWORKS):
        for gap in store.active_gaps():
            if gap["topic"] not in spiking:
                store.update_gap(gap["id"], spike_ended_at=now, updated_at=now)
                changed.append(gap["id"])

    due = []
    for gap in store.list_gaps(OPEN_GAP, limit=1000):
        if gap["flagged_at"] < iso(now - RECHECK_FOR):
            break  # newest first
        checks = store.coverage_checks(gap["topic"], now - RECHECK_FOR)
        last = checks[0]["checked_at"] if checks else ""
        if last <= iso(now - RECHECK_EVERY):
            due.append((last, gap))
    due.sort(key=lambda pair: pair[0])  # longest unchecked first
    store.commit()

    await learn_habits(store, [c[0]["topic"] for c in candidates + retries], now, history)
    candidates = [c for c in candidates if not habit(store, c[0]["topic"])]
    retries = [r for r in retries if not habit(store, r[0]["topic"])]
    work = [*((_flag, *c) for c in candidates),
            *((_recheck, gap) for _, gap in due),
            *((_flag, *r) for r in retries)]
    for step, *args in work[:MAX_CHECKS]:
        gap_id = await step(store, *args, now, check)
        if gap_id is not None:
            changed.append(gap_id)
    store.commit()
    return list(dict.fromkeys(changed))
