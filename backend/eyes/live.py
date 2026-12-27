"""The live feed: topics rising in the counting window that is still filling, with the
state of their news check. A topic here is rising; it becomes a coverage gap only
through eyes.gaps."""
import json
from datetime import datetime, timedelta
from sqlite3 import Row

from . import baseline, config, coverage, gaps, ingest_mastodon, llm
from .api_models import LiveFeed, LiveItem, Sample
from .models import NETWORKS
from .store import Store, iso

MAX_ITEMS = 30
MAX_CHECKS = 3  # news checks per pass; one can take 40 s when GDELT is busy
CHECK_EVERY = timedelta(minutes=30)
RETRY_EVERY = timedelta(minutes=10)  # after a check that could not reach every source
MAX_DESCRIBED = 2  # topics given model calls per pass
DESCRIBE_EVERY = timedelta(hours=6)
BRIEF_EVERY = timedelta(minutes=15)
BRIEF_TOPICS = 8
POSTS = 6
ORDER = {"not_covered": 0, "pending": 1, "covered": 2}


def _rising(store: Store, bucket: str) -> list[tuple[Row, float, float]]:
    """(counts row, robust z, baseline median) for each topic passing the live rule in
    one bucket. The count of a bucket that is still filling is tested against full
    buckets, so a topic can only pass late, never early."""
    out = []
    for row in store.bucket_topics(bucket):
        if row["authors"] < config.LIVE_MIN_AUTHORS:
            break  # most active first
        present = sum(n >= config.MIN_AUTHORS_PER_NETWORK
                      for n in json.loads(row["by_network"]).values())
        if present < config.NETWORKS_REQUIRED or gaps.left_out(row):
            continue
        history = baseline.history_for(store, row["topic"], bucket,
                                       config.LIVE_MIN_BASELINE_WINDOWS)
        if history is None:
            break
        z, median = baseline.robust_z(row["authors"], history), baseline.stats(history)[0]
        if (z >= config.SPIKE_Z and row["authors"] >= config.LIVE_MIN_RATIO * median
                and store.busy_days(row["topic"], bucket, row["authors"]) < config.REPEAT_DAYS):
            out.append((row, z, median))
    return out


async def learn_habits(store: Store, now: datetime, history=ingest_mastodon.tag_days) -> None:
    """Fetch the daily use of every rising tag, which the feed needs to leave out the
    ones in use every day."""
    current = config.bucket_start(now)
    await gaps.learn_habits(
        store, [row["topic"] for bucket in (current, *config.previous_buckets(current, 1))
                for row, _, _ in _rising(store, bucket)], now, history)


def _news(store: Store, topic: str, now: datetime) -> tuple[str, int | None, str | None, bool]:
    """(state, publishers, newest check, whether a check is due) from recent checks."""
    recent = store.coverage_checks(topic, now - CHECK_EVERY)
    if not recent:
        return "pending", None, None, True
    found = gaps.outlets([a for r in recent for a in json.loads(r["articles"])])
    newest = recent[0]["checked_at"]
    if found > config.COVERAGE_FLOOR:
        return "covered", found, newest, False
    if {r["source"] for r in recent}.issuperset(coverage.SOURCES):
        return "not_covered", found, newest, False
    return "pending", None, newest, newest <= iso(now - RETRY_EVERY)


def _ranked(store: Store, now: datetime) -> tuple[int, list[tuple[str, Row, float, float]]]:
    """(observed windows of history, rising topics as (bucket, counts row, z, median),
    highest z first)."""
    current = config.bucket_start(now)
    window = config.previous_buckets(current, config.BASELINE_WINDOWS)
    observed = store.observed_buckets(window[0])
    have = sum(observed.get(b, set()).issuperset(NETWORKS) for b in window)
    # The window before is kept so the feed does not empty when the hour turns.
    rising: dict[str, tuple[str, Row, float, float]] = {}
    for bucket in (current, window[-1]):
        for row, z, median in _rising(store, bucket):
            if not gaps.habit(store, row["topic"]):
                rising.setdefault(row["topic"], (bucket, row, z, median))
    return have, sorted(rising.values(), key=lambda r: -r[2])[:MAX_ITEMS]


class Feed:
    """Holds the model's answers between passes, so a topic is described once."""

    def __init__(self):
        self._described: dict[str, tuple[datetime, str | None, str | None]] = {}
        self._brief: tuple[datetime, str | None] | None = None

    def snapshot(self, store: Store, now: datetime) -> LiveFeed:
        """The feed from what is stored. Reads only, so it is ready at once."""
        have, ranked = _ranked(store, now)
        items = []
        for bucket, row, z, median in ranked:
            state, publishers, checked_at, _ = _news(store, row["topic"], now)
            gap = store.active_gap(row["topic"])
            _, topic_class, summary = self._described.get(row["topic"], (None, None, None))
            items.append(LiveItem(
                topic=row["topic"], display=row["display"], lang=row["lang"],
                window_started_at=bucket, authors=row["authors"],
                networks=json.loads(row["by_network"]), baseline_median=median, robust_z=z,
                news=state, publishers=publishers, checked_at=checked_at,
                gap_id=gap["id"] if gap else None, topic_class=topic_class, summary=summary,
                posts=[Sample(**dict(s)) for s in store.samples_for(row["topic"], POSTS)]))
        items.sort(key=lambda i: (ORDER[i.news], -i.robust_z))
        # Tags used together arrive as separate topics with the same posts: show one.
        shown: set[str] = set()
        distinct = []
        for item in items:
            urls = {p.url for p in item.posts}
            if not urls or len(urls & shown) * 2 < len(urls):
                distinct.append(item)
                shown |= urls
        items = distinct
        return LiveFeed(
            generated_at=iso(now), window_started_at=config.bucket_start(now),
            baseline_windows=have, baseline_needed=config.LIVE_MIN_BASELINE_WINDOWS,
            brief=self._brief[1] if self._brief and items else None, items=items)

    async def work(self, store: Store, now: datetime, check=coverage.check) -> None:
        """The slow part of a pass: news checks that are due, then model calls. The
        next snapshot shows the results."""
        _, ranked = _ranked(store, now)
        due = [row for _, row, _, _ in ranked if _news(store, row["topic"], now)[3]]
        for row in due[:MAX_CHECKS]:
            await gaps.run_check(store, row["topic"], row["display"], row["lang"], now, check)

        self._described = {t: d for t, d in self._described.items()
                           if d[0] > now - DESCRIBE_EVERY}
        # Every checked topic gets a class. One the news has not covered comes first, and
        # also gets a summary and translations.
        news = {row["topic"]: _news(store, row["topic"], now)[0] for _, row, _, _ in ranked}
        new = sorted((row for _, row, _, _ in ranked if row["topic"] not in self._described
                      and news[row["topic"]] != "pending"),
                     key=lambda row: news[row["topic"]] != "not_covered")
        for row in new[:MAX_DESCRIBED]:
            texts = [s["text"] for s in store.samples_for(row["topic"])]
            if not texts:
                continue
            answer = topic_class = await llm.classify(row["display"], texts)
            summary = None
            if news[row["topic"]] == "not_covered":
                answer = summary = await llm.summarize(row["display"], texts)
                await gaps.translate_samples(store, row["topic"], row["lang"])
            # Without an answer the topic is asked about again after RETRY_EVERY.
            asked = now if answer else now - DESCRIBE_EVERY + RETRY_EVERY
            self._described[row["topic"]] = (asked, topic_class, summary)

        items = [i for i in self.snapshot(store, now).items
                 if i.topic_class == gaps.FLAGGED][:BRIEF_TOPICS]
        if not items:
            self._brief = None  # a brief of topics that have left is not kept
        elif self._brief is None or self._brief[0] <= now - BRIEF_EVERY:
            self._brief = (now, await llm.brief([
                {"hashtag": i.display, "authors": i.authors, "news": i.news,
                 "posts": [p.text for p in i.posts[:3]]} for i in items]))
