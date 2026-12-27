"""JSON shapes served by the Eyes API. The web frontend is built against these.

GET /api/gaps?state=open_gap|lag&limit=N   -> GapList
GET /api/gaps/{id}                          -> GapDetail
GET /api/archive.csv                        -> every gap as CSV (GapSummary columns)
GET /api/method                             -> Method
GET /api/live                               -> LiveFeed
GET /api/wire?limit=N                       -> Wire
GET /api/events?kind=K&limit=N              -> Events

POST /api/subscribe  {"email": "..."}       -> 202; a confirmation link is emailed
POST /api/subscribe/confirm?token=T         -> 204, or 404 for an unknown token
POST /api/unsubscribe?token=T               -> 204
"""
from pydantic import BaseModel


class GapSummary(BaseModel):
    id: int
    topic: str
    display: str                  # topic as written, e.g. "#SomeTag"
    lang: str
    state: str                    # "open_gap" | "lag"
    flagged_at: str               # UTC ISO, e.g. "2026-12-26T14:00:00Z"
    updated_at: str
    spike_ended_at: str | None    # null while the spike is still running
    robust_z: float
    authors: int                  # distinct authors in the flagged bucket, all networks
    networks: dict[str, int]      # authors by network, e.g. {"bluesky": 41, "mastodon": 6}
    publishers: int               # distinct publishers found in the lookback window
    covered_at: str | None        # first article time, once coverage arrived
    lag_hours: float | None       # hours from flag to first coverage, for state "lag"
    topic_class: str | None       # "public_affairs" | "sport" | ... ; null if unclassified
    summary: str | None           # one-line model summary; null if no model is configured


class IngestionStatus(BaseModel):
    network: str
    last_bucket: str | None       # newest bucket with data
    observed_fraction: float      # share of the last 24 hours that ingestion covered, 0..1


class GapList(BaseModel):
    generated_at: str
    window_seconds: int
    ingestion: list[IngestionStatus]
    gaps: list[GapSummary]


class SeriesPoint(BaseModel):
    bucket: str                   # UTC start of the counting window
    authors: dict[str, int]       # authors by network; a network missing = not observed
    observed: list[str]           # networks ingestion covered in this bucket


class Sample(BaseModel):
    url: str
    network: str
    author: str
    lang: str
    text: str
    text_en: str | None           # English translation when one exists
    created_at: str
    media: str | None = None      # preview image of the post's first attachment


class ArticleOut(BaseModel):
    title: str
    url: str
    publisher: str
    seen_at: str


class CoverageOut(BaseModel):
    source: str                   # "gdelt" | "rss"
    query: str
    query_url: str                # link to repeat the search; "" if none
    checked_at: str
    publishers: int
    first_seen: str | None
    articles: list[ArticleOut]


class GapDetail(BaseModel):
    gap: GapSummary
    baseline_median: float
    baseline_mad: float
    series: list[SeriesPoint]     # oldest first, up to the last 72 buckets
    samples: list[Sample]         # unverified posts, newest first
    coverage: list[CoverageOut]   # newest first


class Parameter(BaseModel):
    name: str
    value: float
    meaning: str


class Source(BaseModel):
    name: str
    role: str                     # "social" | "coverage" | "events"
    url: str
    note: str


class Method(BaseModel):
    parameters: list[Parameter]
    sources: list[Source]


# ---- live dashboard ---------------------------------------------------------------

class LiveItem(BaseModel):
    """A topic rising in the window that is still filling."""
    topic: str
    display: str
    lang: str
    window_started_at: str        # the window counted: the one still filling, or the one before
    authors: int                  # distinct authors in that window so far
    networks: dict[str, int]
    baseline_median: float        # authors per full window, over the observed history
    robust_z: float
    news: str                     # "pending" | "not_covered" | "covered"
    publishers: int | None        # distinct publishers found; null while pending
    checked_at: str | None        # newest news check
    gap_id: int | None            # the recorded coverage gap for this topic, if any
    topic_class: str | None       # "public_affairs" | "sport" | ... ; null if unclassified
    summary: str | None           # one-line model summary; null if no model is configured
    posts: list[Sample]           # unverified posts, newest first


class LiveFeed(BaseModel):
    generated_at: str | None      # null until the first pass has run
    window_started_at: str | None
    baseline_windows: int         # observed windows available as history
    baseline_needed: int          # windows needed before anything can be called rising
    brief: str | None = None      # model-written sentences about what is rising now
    items: list[LiveItem]         # not covered first, then pending, then covered


class Headline(BaseModel):
    title: str
    title_en: str | None          # model translation; null for English and until translated
    url: str
    publisher: str
    lang: str
    published_at: str


class Wire(BaseModel):
    fetched_at: str | None        # null until the feeds have been read once
    feeds_answered: int
    feeds_total: int
    headlines: list[Headline]     # newest first


class Event(BaseModel):
    id: str                       # unique across sources, e.g. "usgs:us7000abcd"
    source: str                   # EventSource.source
    # "earthquake" | "disaster" | "outbreak" | "internet_outage" | "blocking" | "conflict"
    kind: str
    title: str
    url: str                      # the source's own page for the event
    time: str                     # UTC ISO; when it happened or was published
    place: str | None
    lat: float | None
    lon: float | None
    severity: str | None          # as the source states it, e.g. "M 5.5", "Orange alert"
    country: str | None = None    # ISO 3166-1 alpha-2, from sources that report by country


class EventSource(BaseModel):
    source: str                   # "usgs" | "gdacs" | "eonet" | "who" | "ioda" | "ooni" | "gdelt" | "wikipedia"
    name: str
    url: str
    ok: bool                      # false when the newest fetch failed; older events are kept
    fetched_at: str | None        # newest successful fetch
    count: int


class Events(BaseModel):
    sources: list[EventSource]
    events: list[Event]           # newest first


class Subscription(BaseModel):
    email: str
