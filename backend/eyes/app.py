"""Eyes API and pipeline runner. Start with: uvicorn eyes.app:app"""
import asyncio
import csv
import io
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from . import baseline, config, gaps, ingest_bluesky, ingest_mastodon
from .api_models import (ArticleOut, CoverageOut, GapDetail, GapList, GapSummary,
                         IngestionStatus, Method, Parameter, Sample, SeriesPoint, Source)
from .counter import Counter
from .models import LAG, NETWORKS, OPEN_GAP
from .store import Store, iso

log = logging.getLogger("eyes.app")

FLUSH_SECONDS = 30
EVALUATE_SECONDS = min(300, config.WINDOW_SECONDS)
SERIES_BUCKETS = 72
COVERAGE_SHOWN = 10


async def _every(seconds: int, stop: asyncio.Event, step) -> None:
    while not stop.is_set():
        try:
            await step()
        except Exception:
            log.exception("pipeline step failed")
        try:
            await asyncio.wait_for(stop.wait(), seconds)
        except asyncio.TimeoutError:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # it logs every poll request
    store = app.state.store = Store()
    counter = Counter(store)
    stop = asyncio.Event()

    async def flush():
        counter.flush(datetime.now(timezone.utc))

    async def evaluate():
        changed = await gaps.evaluate(store, datetime.now(timezone.utc))
        store.commit()
        if changed:
            log.info("gaps created or changed: %s", changed)

    tasks = [asyncio.create_task(t) for t in (
        ingest_bluesky.run(counter, stop), ingest_mastodon.run(counter, stop),
        _every(FLUSH_SECONDS, stop, flush), _every(EVALUATE_SECONDS, stop, evaluate))]
    yield
    stop.set()
    await asyncio.wait(tasks, timeout=10)
    for t in tasks:
        t.cancel()
    counter.flush(datetime.now(timezone.utc))


app = FastAPI(title="Eyes", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])


def _summary(row) -> GapSummary:
    return GapSummary(**{**dict(row), "networks": json.loads(row["networks"])})


@app.get("/api/gaps")
async def list_gaps(state: str | None = None, limit: int = 200) -> GapList:
    if state not in (None, OPEN_GAP, LAG):
        raise HTTPException(422, f"state must be {OPEN_GAP} or {LAG}")
    store: Store = app.state.store
    now = datetime.now(timezone.utc)
    day_ago = config.bucket_start(now - timedelta(hours=24))
    seen = {r["network"]: r for r in store.observed_summary(day_ago)}
    return GapList(
        generated_at=iso(now),
        window_seconds=config.WINDOW_SECONDS,
        ingestion=[IngestionStatus(
            network=n,
            last_bucket=seen[n]["last_bucket"] if n in seen else None,
            observed_fraction=min(1.0, seen[n]["seconds"] / 86400) if n in seen else 0.0)
            for n in NETWORKS],
        gaps=[_summary(r) for r in store.list_gaps(state, limit)])


@app.get("/api/gaps/{gap_id}")
async def gap_detail(gap_id: int) -> GapDetail:
    store: Store = app.state.store
    row = store.get_gap(gap_id)
    if row is None:
        raise HTTPException(404, "no such gap")
    flagged = config.parse_bucket(row["flagged_at"])
    end = config.bucket_start(config.parse_bucket(row["spike_ended_at"])
                              if row["spike_ended_at"] else datetime.now(timezone.utc))
    buckets = config.previous_buckets(end, SERIES_BUCKETS - 1) + [end]
    observed = store.observed_buckets(buckets[0])
    counts: dict[str, dict[str, int]] = {}
    for r in store.topic_series(row["topic"], buckets[0]):
        counts.setdefault(r["bucket"], {})[r["network"]] = r["authors"]
    series = [SeriesPoint(
        bucket=b, observed=sorted(observed.get(b, ())),
        authors={n: counts.get(b, {}).get(n, 0)
                 for n in sorted(observed.get(b, set()) | counts.get(b, {}).keys())})
        for b in buckets]
    first_spike_bucket = config.previous_buckets(
        config.bucket_start(flagged), config.CONSECUTIVE_WINDOWS)[0]
    history = baseline.history_for(store, row["topic"], first_spike_bucket)
    median, mad = baseline.stats(history) if history else (0.0, 0.0)
    checks = store.coverage_checks(row["topic"], flagged - timedelta(hours=1))
    return GapDetail(
        gap=_summary(row), baseline_median=median, baseline_mad=mad, series=series,
        samples=[Sample(**dict(s)) for s in store.samples_for(row["topic"])],
        coverage=[CoverageOut(
            source=c["source"], query=c["query"], query_url=c["query_url"],
            checked_at=c["checked_at"], publishers=c["publishers"], first_seen=c["first_seen"],
            articles=[ArticleOut(**a) for a in json.loads(c["articles"])])
            for c in checks[:COVERAGE_SHOWN]])


@app.get("/api/archive.csv")
async def archive() -> Response:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(GapSummary.model_fields))
    writer.writeheader()
    for row in app.state.store.list_gaps(limit=1_000_000):
        writer.writerow(dict(row))
    return Response(out.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="eyes-gaps.csv"'})


@app.get("/api/method")
async def method() -> Method:
    c = config
    return Method(
        parameters=[
            Parameter(name="window_seconds", value=c.WINDOW_SECONDS,
                      meaning="Length of one counting window."),
            Parameter(name="baseline_windows", value=c.BASELINE_WINDOWS,
                      meaning="Previous windows used for a topic's median and MAD."),
            Parameter(name="min_baseline_windows", value=c.MIN_BASELINE_WINDOWS,
                      meaning="Observed windows required before a topic can be scored."),
            Parameter(name="spike_z", value=c.SPIKE_Z,
                      meaning="Robust score a window must reach: "
                              "(authors - median) / (1.4826 x MAD)."),
            Parameter(name="consecutive_windows", value=c.CONSECUTIVE_WINDOWS,
                      meaning="Windows in a row that must pass the spike test."),
            Parameter(name="min_authors", value=c.MIN_AUTHORS,
                      meaning="Distinct authors per window, all networks together."),
            Parameter(name="networks_required", value=c.NETWORKS_REQUIRED,
                      meaning="Networks the topic must appear on in each window."),
            Parameter(name="min_authors_per_network", value=c.MIN_AUTHORS_PER_NETWORK,
                      meaning="Distinct authors for a network to count as present."),
            Parameter(name="coverage_floor", value=c.COVERAGE_FLOOR,
                      meaning="A topic with this many distinct publishers or fewer "
                              "counts as not covered."),
            Parameter(name="coverage_lookback_hours", value=c.COVERAGE_LOOKBACK_HOURS,
                      meaning="How far back the news baselines are searched."),
        ],
        sources=[
            Source(name="Bluesky Jetstream", role="social",
                   url="https://docs.bsky.app/blog/jetstream",
                   note="Public stream of all Bluesky posts. Posts only; reposts are not counted."),
            Source(name="Mastodon", role="social",
                   url="https://docs.joinmastodon.org/methods/timelines/",
                   note="Public timelines polled on six instances. This is a sample of "
                        "Mastodon, not all of it."),
            Source(name="GDELT DOC 2.0", role="coverage",
                   url="https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/",
                   note="Global online news index, searched for each flagged topic. "
                        "Source: the GDELT Project (gdeltproject.org)."),
            Source(name="Publisher RSS feeds", role="coverage",
                   url="https://github.com/koala73/worldmonitor",
                   note="Feeds from wire services and national outlets; the list is derived "
                        "from the World Monitor catalog (AGPL-3.0)."),
        ])
