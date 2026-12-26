"""Shared data shapes passed between ingestion, detection and the API."""
from dataclasses import dataclass, field
from datetime import datetime

NETWORKS = ("bluesky", "mastodon")

# Gap states. A topic that spikes while already covered is never stored as a gap.
OPEN_GAP = "open_gap"  # spiking, coverage at or below the floor
LAG = "lag"            # coverage arrived after the flag; lag_hours records the delay

TOPIC_CLASSES = ("public_affairs", "sport", "entertainment", "promotion", "other")


@dataclass(frozen=True)
class Mention:
    """One author mentioning one topic in one post."""
    network: str          # one of NETWORKS
    author: str           # stable id on that network: a DID, or user@instance
    topic: str            # normalized key from eyes.topics
    display: str          # topic as written, e.g. "#SomeTag"
    lang: str             # primary language subtag ("en", "ar", ...), "und" if unknown
    created_at: datetime  # UTC, timezone-aware
    url: str              # public link to the post
    text: str             # plain post text
    media: str = ""       # preview image of the first attachment, "" if none
    sensitive: bool = False  # the author marked the post as sensitive


@dataclass
class Article:
    title: str
    url: str
    publisher: str        # domain or outlet name; coverage counts distinct publishers
    seen_at: datetime     # UTC publication or first-seen time


@dataclass
class CoverageCheck:
    """Result of asking one news baseline about one topic."""
    source: str           # "gdelt" | "rss"
    query: str            # the search terms used
    query_url: str        # a link a reader can open to repeat the search ("" if none)
    checked_at: datetime
    articles: list[Article] = field(default_factory=list)

    @property
    def publishers(self) -> int:
        return len({a.publisher for a in self.articles})

    @property
    def first_seen(self) -> datetime | None:
        return min((a.seen_at for a in self.articles), default=None)
