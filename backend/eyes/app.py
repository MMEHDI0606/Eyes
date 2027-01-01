"""Eyes API and pipeline runner. Start with: uvicorn eyes.app:app"""
import asyncio
import csv
import io
import json
import logging
import os
import re
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from . import (baseline, config, coverage, events as event_sources, gaps, ingest_bluesky,
               ingest_mastodon, live, llm, newsletter)
from .api_models import (ArticleOut, CoverageOut, Events, GapDetail, GapList, GapSummary,
                         Headline, IngestionStatus, LiveFeed, Method, Parameter, Sample,
                         SeriesPoint, Source, Subscription, Wire)
from .counter import Counter
from .models import LAG, NETWORKS, OPEN_GAP
from .store import Store, iso

log = logging.getLogger("eyes.app")

FLUSH_SECONDS = 30
EVALUATE_SECONDS = min(300, config.WINDOW_SECONDS)
LIVE_SECONDS = 60
EVENTS_SECONDS = 600
NEWSLETTER_SECONDS = 600
# The UTC hour from which the day's issue is sent. Unset, issues are only sent by hand.
NEWSLETTER_HOUR = os.getenv("EYES_NEWSLETTER_HOUR")
WIRE_HEADLINES = 300
# Headlines given to the model in one call: their translations must fit well inside the
# 8000 tokens llm.translate allows for an answer.
WIRE_TRANSLATED_PER_CALL = 50
# The wire is refreshed 96 times a day and shares llm.DAILY_CALLS with everything else.
WIRE_TRANSLATE_CALLS = 2
SERIES_BUCKETS = 72
COVERAGE_SHOWN = 10
ADDRESS = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
ASK_AGAIN = timedelta(hours=1)
# Anyone can type anyone's address into the form. Resend's free plan sends 100 emails a day,
# and the day's issues need most of them.
CONFIRMATIONS_A_DAY = 40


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


_translated: dict[str, str] = {}  # headline URL -> English title, for headlines on the wire


async def refresh_wire() -> None:
    now = datetime.now(timezone.utc)
    try:
        answered, found = await coverage.headlines(now)
    except coverage.Unreachable as e:
        log.warning("news wire not refreshed: %s", e)
        return
    found = found[:WIRE_HEADLINES]
    for url in _translated.keys() - {item.url for _, item in found}:
        del _translated[url]

    def publish():
        app.state.wire = Wire(
            fetched_at=iso(now), feeds_answered=answered, feeds_total=len(coverage.FEEDS),
            headlines=[Headline(title=item.title, title_en=_translated.get(item.url),
                                url=item.url, publisher=feed["name"], lang=feed["lang"],
                                published_at=iso(item.published))
                       for feed, item in found])

    # Shown before the model is asked, which can take minutes, and again after it.
    publish()
    foreign = [item for feed, item in found if item.url not in _translated
               and feed["lang"].lower().split("-")[0] not in ("", "en")]
    for start in range(0, len(foreign), WIRE_TRANSLATED_PER_CALL)[:WIRE_TRANSLATE_CALLS]:
        chunk = foreign[start:start + WIRE_TRANSLATED_PER_CALL]
        for item, title in zip(chunk, await llm.translate([i.title for i in chunk], None) or []):
            _translated[item.url] = title
    publish()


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

    feed = live.Feed()

    async def refresh_live():
        await live.learn_habits(store, datetime.now(timezone.utc))
        # Shown before the news checks, which can take minutes, and again after them.
        app.state.live = feed.snapshot(store, datetime.now(timezone.utc))
        await feed.work(store, datetime.now(timezone.utc))
        app.state.live = feed.snapshot(store, datetime.now(timezone.utc))

    async def refresh_events():
        app.state.events = await event_sources.refresh(
            getattr(app.state, "events", None), datetime.now(timezone.utc))

    async def send_newsletter():
        now = datetime.now(timezone.utc)
        if NEWSLETTER_HOUR and newsletter.configured() and now.hour >= int(NEWSLETTER_HOUR):
            sent = await newsletter.send_issue(store, now)
            if sent:
                log.info("newsletter sent to %d", sent)

    tasks = [asyncio.create_task(t) for t in (
        ingest_bluesky.run(counter, stop), ingest_mastodon.run(counter, stop),
        _every(FLUSH_SECONDS, stop, flush), _every(EVALUATE_SECONDS, stop, evaluate),
        _every(LIVE_SECONDS, stop, refresh_live),
        _every(coverage.FEED_CACHE_SECONDS, stop, refresh_wire),
        _every(EVENTS_SECONDS, stop, refresh_events),
        _every(NEWSLETTER_SECONDS, stop, send_newsletter))]
    yield
    stop.set()
    await asyncio.wait(tasks, timeout=10)
    for t in tasks:
        t.cancel()
    counter.flush(datetime.now(timezone.utc))


app = FastAPI(title="Eyes", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type"])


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


# The live endpoints serve snapshots that background tasks keep on app.state.

@app.get("/api/live")
async def live_feed() -> LiveFeed:
    return getattr(app.state, "live", None) or LiveFeed(
        generated_at=None, window_started_at=None, baseline_windows=0,
        baseline_needed=config.LIVE_MIN_BASELINE_WINDOWS, items=[])


@app.get("/api/wire")
async def wire(limit: int = 100) -> Wire:
    snapshot = getattr(app.state, "wire", None) or Wire(
        fetched_at=None, feeds_answered=0, feeds_total=0, headlines=[])
    return snapshot.model_copy(update={"headlines": snapshot.headlines[:limit]})


@app.get("/api/events")
async def events(kind: str | None = None, limit: int = 200) -> Events:
    snapshot = getattr(app.state, "events", None) or Events(sources=[], events=[])
    chosen = [e for e in snapshot.events if kind in (None, e.kind)]
    return snapshot.model_copy(update={"events": chosen[:limit]})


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
            Parameter(name="low_min_authors", value=c.LOW_MIN_AUTHORS,
                      meaning="Distinct authors per window from which a topic can be "
                              "flagged when the model labels it as public affairs."),
            Parameter(name="networks_required", value=c.NETWORKS_REQUIRED,
                      meaning="Networks the topic must appear on in each window."),
            Parameter(name="min_authors_per_network", value=c.MIN_AUTHORS_PER_NETWORK,
                      meaning="Distinct authors for a network to count as present."),
            Parameter(name="coverage_floor", value=c.COVERAGE_FLOOR,
                      meaning="A topic with this many distinct publishers or fewer "
                              "counts as not covered."),
            Parameter(name="coverage_lookback_hours", value=c.COVERAGE_LOOKBACK_HOURS,
                      meaning="How far back the news baselines are searched."),
            Parameter(name="live_min_authors", value=c.LIVE_MIN_AUTHORS,
                      meaning="Distinct authors a topic needs to appear on the live feed."),
            Parameter(name="live_min_ratio", value=c.LIVE_MIN_RATIO,
                      meaning="On the live feed a topic must also reach this many times "
                              "its median."),
            Parameter(name="live_min_baseline_windows", value=c.LIVE_MIN_BASELINE_WINDOWS,
                      meaning="Observed windows required before the live feed shows anything."),
            Parameter(name="sensitive_share", value=c.SENSITIVE_SHARE,
                      meaning="A topic is left out when this share of its authors marked "
                              "their own posts as sensitive."),
            Parameter(name="media_share", value=c.MEDIA_SHARE,
                      meaning="A topic is left out when this share of its authors attached "
                              "a picture or video."),
            Parameter(name="repeat_share", value=c.REPEAT_SHARE,
                      meaning="A topic was as busy on an earlier day when its busiest "
                              "window that day had this share of its authors now."),
            Parameter(name="repeat_days", value=c.REPEAT_DAYS,
                      meaning="A topic that was as busy on this many earlier days is not "
                              "rising."),
            Parameter(name="repeat_after_days", value=c.REPEAT_AFTER_DAYS,
                      meaning="Earlier days count only when they are at least this many "
                              "days back."),
            Parameter(name="repeat_lookback_days", value=c.REPEAT_LOOKBACK_DAYS,
                      meaning="How many days back a topic's busiest windows are kept."),
            Parameter(name="habit_share", value=c.HABIT_SHARE,
                      meaning="A tag was in use on an earlier day when the largest Mastodon "
                              "server counted this share of the accounts of its busiest "
                              "day of the last seven."),
            Parameter(name="habit_days", value=c.HABIT_DAYS,
                      meaning="A tag in use on this many of the six days before today is "
                              "not rising."),
        ],
        sources=[
            Source(name="Bluesky Jetstream", role="social",
                   url="https://docs.bsky.app/blog/jetstream",
                   note="Public stream of all Bluesky posts. Posts only; reposts are not counted."),
            Source(name="Mastodon", role="social",
                   url="https://docs.joinmastodon.org/methods/timelines/",
                   note=f"Public timelines polled on {len(ingest_mastodon.INSTANCES)} instances, "
                        "which show the posts their members follow, and on "
                        f"{len(ingest_mastodon.MEMBERS_ONLY)} that show only their own "
                        f"members' posts, and on {len(ingest_mastodon.MISSKEY)} Misskey "
                        "servers. This is a sample of Mastodon, not all of it. "
                        "Accounts that mark themselves as bots are not counted. The daily "
                        "use of a rising tag is read from mastodon.social."),
            Source(name="GDELT DOC 2.0", role="coverage",
                   url="https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/",
                   note="Global online news index, searched for each flagged topic. "
                        "Source: the GDELT Project (gdeltproject.org)."),
            Source(name="Publisher RSS feeds", role="coverage",
                   url="https://github.com/koala73/worldmonitor",
                   note="Feeds from wire services and national outlets; the list is derived "
                        "from the World Monitor catalog (AGPL-3.0). Their newest headlines "
                        "are also shown as the news wire."),
            *(Source(name=s.name, role="events", url=s.url,
                     note="Shown in the world events panel as the source reports them. "
                          "Not used in scoring.")
              for s in event_sources.SOURCES),
        ])


@app.post("/api/subscribe", status_code=202)
async def subscribe(body: Subscription) -> None:
    """Emails a confirmation link. The answer does not tell whether the address is known."""
    email = body.email.strip().lower()
    if len(email) > 254 or not ADDRESS.fullmatch(email):
        raise HTTPException(422, "not an email address")
    if not newsletter.configured():
        raise HTTPException(503, "the newsletter is not set up")
    store: Store = app.state.store
    now = datetime.now(timezone.utc)
    known = store.subscriber(email)
    if known and (known["confirmed_at"] or known["asked_at"] > iso(now - ASK_AGAIN)):
        return
    if store.asked_since(now - timedelta(hours=24)) >= CONFIRMATIONS_A_DAY:
        raise HTTPException(429, "too many sign-ups today")
    token = known["token"] if known else secrets.token_urlsafe(24)
    try:
        await newsletter.send_confirmation(email, token)
    except httpx.HTTPError as e:
        log.warning("confirmation email not sent: %s", type(e).__name__)
        raise HTTPException(502, "the confirmation email could not be sent")
    store.ask_subscriber(email, token, now)
    store.commit()


@app.post("/api/subscribe/confirm", status_code=204)
async def confirm(token: str) -> None:
    store: Store = app.state.store
    if not store.confirm_subscriber(token, datetime.now(timezone.utc)):
        raise HTTPException(404, "no such link")
    store.commit()


@app.post("/api/unsubscribe", status_code=204)
async def unsubscribe(token: str) -> None:
    store: Store = app.state.store
    store.remove_subscriber(token)
    store.commit()
