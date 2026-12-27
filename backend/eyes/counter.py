"""In-memory distinct-author counts per bucket, flushed to the store about once a minute."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from . import config
from .models import NETWORKS, Mention
from .store import Store

MAX_GAP_SECONDS = 30  # silence longer than this is time the network was not observed
SAMPLES_PER_BUCKET = 5  # kept per topic and network
SAMPLE_RETENTION = timedelta(hours=48)


@dataclass(slots=True)
class _Topic:
    display: str
    lang: str
    authors: set[int] = field(default_factory=set)  # hashes: full ids cost several times more
    sensitive: int = 0  # authors whose post was marked sensitive
    media: int = 0  # authors whose post carried a picture or video
    samples: list[Mention] = field(default_factory=list)


class Counter:
    """Not thread-safe: call every method from the event loop thread."""

    def __init__(self, store: Store):
        self.store = store
        self._topics: dict[tuple[str, str, str], _Topic] = {}  # (bucket, network, topic)
        self._changed: set[tuple[str, str, str]] = set()
        self._observed: dict[tuple[str, str], list[float]] = {}  # -> [seconds, posts]
        self._last_seen: dict[str, datetime] = {}

    def add(self, mention: Mention) -> None:
        """Count the mention's author once per bucket, network and topic. Posts dated
        more than one bucket away from now come from bad clocks and are ignored."""
        now = datetime.now(timezone.utc)
        window = config.WINDOW_SECONDS
        if abs(mention.created_at.timestamp() // window - now.timestamp() // window) > 1:
            return
        key = (config.bucket_start(mention.created_at), mention.network, mention.topic)
        topic = self._topics.get(key)
        if topic is None:
            topic = self._topics[key] = _Topic(mention.display, mention.lang)
        author = hash(mention.author)
        if author in topic.authors:
            return
        topic.authors.add(author)
        self._changed.add(key)
        if topic.lang == "und":
            topic.lang = mention.lang
        if mention.media:
            topic.media += 1
        if mention.sensitive:
            topic.sensitive += 1  # counted, never shown
        # Quieter topics, nearly all of them, hold no text.
        elif (len(topic.authors) >= config.MIN_AUTHORS_PER_NETWORK
                and len(topic.samples) < SAMPLES_PER_BUCKET):
            topic.samples.append(mention)

    def saw(self, network: str, now: datetime, posts: int = 1) -> None:
        """Record that `posts` posts were read from a network at `now`. The time since
        the previous call counts as observed unless the gap is too long."""
        self._bucket(network, now)[1] += posts
        last = self._last_seen.get(network, now)
        self._last_seen[network] = max(last, now)
        if (now - last).total_seconds() > MAX_GAP_SECONDS:
            return
        while last < now:
            bucket_end = (config.parse_bucket(config.bucket_start(last))
                          + timedelta(seconds=config.WINDOW_SECONDS))
            end = min(now, bucket_end)
            self._bucket(network, last)[0] += (end - last).total_seconds()
            last = end

    def _bucket(self, network: str, at: datetime) -> list[float]:
        return self._observed.setdefault((config.bucket_start(at), network), [0.0, 0])

    def flush(self, now: datetime) -> None:
        """Write what changed in the current and previous bucket, and forget older ones."""
        current = config.bucket_start(now)
        (previous,) = config.previous_buckets(current, 1)
        for held in (self._topics, self._observed):
            for key in [k for k in held if k[0] < previous]:
                del held[key]
        self._changed &= self._topics.keys()

        written = {key for key in self._changed if key[0] <= current}
        for key in written:
            topic = self._topics[key]
            authors = len(topic.authors)
            if authors >= config.MIN_STORED_AUTHORS:
                self.store.upsert_count(*key, topic.display, topic.lang, authors,
                                        topic.sensitive, topic.media)
            # Samples from every network once the topic is active on them together, so
            # a small network is shown beside a large one.
            bucket, _, name = key
            everywhere = [self._topics[k] for n in NETWORKS
                          if (k := (bucket, n, name)) in self._topics]
            if sum(len(t.authors) for t in everywhere) >= config.SAMPLE_MIN_AUTHORS:
                for t in everywhere:
                    self.store.add_samples(t.samples)
        for (bucket, network), (seconds, posts) in self._observed.items():
            if bucket <= current:
                self.store.mark_observed(bucket, network, round(seconds), posts)
        self.store.record_peaks(previous)
        self.store.prune_peaks(str(now.date() - timedelta(days=config.REPEAT_LOOKBACK_DAYS)))
        self.store.prune_samples(now - SAMPLE_RETENTION)
        self.store.prune_counts(config.previous_buckets(current, config.BASELINE_WINDOWS + 2)[0])
        self.store.commit()
        self._changed -= written
