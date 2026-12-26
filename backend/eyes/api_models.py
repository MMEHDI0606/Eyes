"""JSON shapes served by the Eyes API. The web frontend is built against these.

GET /api/gaps?state=open_gap|lag&limit=N   -> GapList
GET /api/gaps/{id}                          -> GapDetail
GET /api/archive.csv                        -> every gap as CSV (GapSummary columns)
GET /api/method                             -> Method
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
    role: str                     # "social" | "coverage"
    url: str
    note: str


class Method(BaseModel):
    parameters: list[Parameter]
    sources: list[Source]
