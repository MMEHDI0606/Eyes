"""The Eyes API over a seeded temporary database, for the Playwright tests.

Usage: python fixture_api.py PORT. Every topic, author and link here is invented.
"""
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from eyes import config  # noqa: E402
from eyes.api_models import (Event, Events, EventSource, Headline, LiveFeed, LiveItem,  # noqa: E402
                             Sample, Wire)
from eyes.app import app  # noqa: E402
from eyes.models import LAG, OPEN_GAP, Article, CoverageCheck, Mention  # noqa: E402
from eyes.store import Store, iso  # noqa: E402

HOURS_OBSERVED = 80
MASTODON_MISSING = range(10, 16)  # hours ago
IMAGE = Path(__file__).resolve().parents[1] / "assets" / "images" / "icon.png"


def seed(store: Store, now: datetime, image_url: str) -> int:
    """Fills the store and returns the id of the running gap."""
    current = config.bucket_start(now)
    # buckets[h] is the window h hours before the current one
    buckets = [current, *reversed(config.previous_buckets(current, HOURS_OBSERVED))]

    for h, bucket in enumerate(buckets):
        store.mark_observed(bucket, "bluesky", config.WINDOW_SECONDS, 5000)
        if h not in MASTODON_MISSING:
            store.mark_observed(bucket, "mastodon", config.WINDOW_SECONDS, 800)

    def ago(hours: float) -> datetime:
        return now - timedelta(hours=hours)

    def counts(topic: str, display: str, lang: str, spike: range,
               bluesky: int, mastodon: int) -> None:
        for h, bucket in enumerate(buckets):
            spiking = h in spike
            store.upsert_count(bucket, "bluesky", topic, display, lang,
                               bluesky if spiking else 3 + h % 3)
            if h not in MASTODON_MISSING and (spiking or h % 4 == 0):
                store.upsert_count(bucket, "mastodon", topic, display, lang,
                                   mastodon if spiking else 3)

    def sample(topic: str, display: str, network: str, author: str, lang: str,
               hours: float, text: str, media: str = "") -> str:
        url = f"https://example.org/{network}/{author}/{topic}"
        store.add_samples([Mention(network, author, topic, display, lang, ago(hours), url, text,
                                   media=media)])
        return url

    # (a) open, spike still running
    topic, display = "paperlanternferry", "#PaperLanternFerry"
    counts(topic, display, "en", range(0, 5), 64, 9)
    running = store.insert_gap(topic=topic, display=display, lang="en", state=OPEN_GAP,
                               flagged_at=ago(2.1), robust_z=21.4, authors=73,
                               networks={"bluesky": 64, "mastodon": 9}, publishers=1)
    sample(topic, display, "bluesky", "rowan.example.org", "en", 2.5,
           "The paper lanterns are out on the ferry again #PaperLanternFerry", media=image_url)
    sample(topic, display, "mastodon", "wren@example.org", "en", 3,
           "Counted forty lanterns from the pier #PaperLanternFerry")
    store.add_coverage_check(topic, CoverageCheck(
        source="gdelt", query='"Paper Lantern Ferry"',
        query_url="https://example.org/search?q=Paper+Lantern+Ferry", checked_at=ago(2.1),
        articles=[Article("Lantern ferry returns to the pier", "https://example.com/ferry",
                          "example.com", ago(6))]))
    store.add_coverage_check(topic, CoverageCheck(
        source="rss", query="paper lantern ferry", query_url="", checked_at=ago(2.1)))

    # (b) open, right-to-left hashtag and posts
    topic, display = "حديقة_الغيوم", "#حديقة_الغيوم"
    counts(topic, display, "ar", range(3, 8), 40, 5)
    store.insert_gap(topic=topic, display=display, lang="ar", state=OPEN_GAP,
                     flagged_at=ago(5.1), robust_z=12.6, authors=45,
                     networks={"bluesky": 40, "mastodon": 5}, publishers=0)
    for author, network, text, text_en in (
            ("noor.example.org", "bluesky", "الغيوم فوق الحديقة جميلة اليوم",
             "The clouds over the garden are beautiful today"),
            ("salma@example.org", "mastodon", "رسمنا الغيوم في الحديقة",
             "We drew the clouds in the garden")):
        store.set_translation(sample(topic, display, network, author, "ar", 6, text), text_en)
    sample(topic, display, "bluesky", "zoya.example.org", "ur", 6.5, "باغ میں بادل بہت خوبصورت ہیں")
    store.add_coverage_check(topic, CoverageCheck(
        source="rss", query="حديقة الغيوم", query_url="", checked_at=ago(5.1)))

    # (c) lag, covered 3.5 hours after the flag
    topic, display = "glassorchardfund", "#GlassOrchardFund"
    flagged = ago(30.1)
    covered = flagged + timedelta(hours=3.5)
    counts(topic, display, "en", range(22, 33), 51, 7)
    gap = store.insert_gap(topic=topic, display=display, lang="en", state=OPEN_GAP,
                           flagged_at=flagged, robust_z=15.2, authors=58,
                           networks={"bluesky": 51, "mastodon": 7}, publishers=0)
    store.update_gap(gap, state=LAG, covered_at=covered, lag_hours=3.5, publishers=4,
                     updated_at=ago(26), spike_ended_at=ago(22),
                     topic_class="public_affairs",
                     summary="Posts discuss a fund for glass orchards opening to applicants.")
    sample(topic, display, "mastodon", "tamsin@example.org", "en", 31,
           "Applications for the orchard fund are open #GlassOrchardFund")
    store.add_coverage_check(topic, CoverageCheck(
        source="gdelt", query='"Glass Orchard Fund"',
        query_url="https://example.org/search?q=Glass+Orchard+Fund", checked_at=flagged))
    store.add_coverage_check(topic, CoverageCheck(
        source="gdelt", query='"Glass Orchard Fund"',
        query_url="https://example.org/search?q=Glass+Orchard+Fund", checked_at=ago(26),
        articles=[Article(f"Orchard fund report {i}", f"https://{publisher}/orchard", publisher,
                          covered + timedelta(minutes=5 * i))
                  for i, publisher in enumerate(("news.example.com", "daily.example.com",
                                                 "post.example.org", "wire.example.org"))]))

    # (d) open, spike over
    topic, display = "quietharborloop", "#QuietHarborLoop"
    counts(topic, display, "en", range(45, 53), 33, 4)
    gap = store.insert_gap(topic=topic, display=display, lang="en", state=OPEN_GAP,
                           flagged_at=ago(50.1), robust_z=8.8, authors=37,
                           networks={"bluesky": 33, "mastodon": 4}, publishers=2)
    store.update_gap(gap, spike_ended_at=ago(45), updated_at=ago(45))
    store.commit()
    return running


def live_feed(now: datetime, gap_id: int, image_url: str) -> LiveFeed:
    window = config.bucket_start(now)
    previous = config.previous_buckets(window, 1)[0]

    def post(network: str, author: str, topic: str, minutes: int, text: str, lang: str = "en",
             text_en: str | None = None, media: str | None = None) -> Sample:
        return Sample(url=f"https://example.org/{network}/{author}/{topic}", network=network,
                      author=author, lang=lang, text=text, text_en=text_en,
                      created_at=iso(now - timedelta(minutes=minutes)), media=media)

    def item(topic: str, display: str, news: str, bluesky: int, mastodon: int, posts: list[Sample],
             lang: str = "en", window_started_at: str = window, publishers: int | None = None,
             gap_id: int | None = None, summary: str | None = None,
             topic_class: str | None = None) -> LiveItem:
        return LiveItem(topic=topic, display=display, lang=lang, window_started_at=window_started_at,
                        authors=bluesky + mastodon,
                        networks={"bluesky": bluesky, "mastodon": mastodon}, baseline_median=4.0,
                        robust_z=9.5, news=news, publishers=publishers,
                        checked_at=iso(now - timedelta(minutes=4)),
                        gap_id=gap_id, summary=summary, topic_class=topic_class, posts=posts)

    return LiveFeed(
        generated_at=iso(now), window_started_at=window, baseline_windows=80, baseline_needed=3,
        brief="People are posting about lanterns on a ferry and a kite festival. "
              "Several posts describe a garden seen from a train.",
        items=[
            item("paperlanternferry", "#PaperLanternFerry", "not_covered", 31, 6, [
                post("bluesky", "rowan.example.org", "paperlanternferry", 3,
                     "The lanterns on the ferry are lit #PaperLanternFerry", media=image_url),
                post("mastodon", "wren@example.org", "paperlanternferry", 5,
                     "Forty lanterns from the pier tonight #PaperLanternFerry"),
                post("bluesky", "linnet.example.org", "paperlanternferry", 9,
                     "The third post about the lanterns #PaperLanternFerry"),
            ], publishers=1, gap_id=gap_id, topic_class="public_affairs",
                 summary="Posts describe paper lanterns on an evening ferry."),
            item("jardindelluvia", "#JardinDeLluvia", "not_covered", 18, 4, [
                post("mastodon", "ines@example.org", "jardindelluvia", 66,
                     "El jardín se ve desde el tren #JardinDeLluvia", lang="es",
                     text_en="The garden can be seen from the train #JardinDeLluvia"),
            ], lang="es", window_started_at=previous, publishers=0, topic_class="other"),
            item("طائرات_ورقية", "#طائرات_ورقية", "pending", 16, 3, [
                post("bluesky", "noor.example.org", "kites", 2, "الطائرات الورقية فوق الشاطئ",
                     lang="ar", text_en="Kites over the beach"),
            ], lang="ar", topic_class="entertainment"),
            item("tealcup", "#TealCup", "pending", 15, 3, [
                post("bluesky", "piper.example.org", "tealcup", 4, "The final starts at six #TealCup"),
            ], topic_class="sport"),
            item("mintmonday", "#MintMonday", "covered", 17, 5, [
                post("bluesky", "shop.example.org", "mintmonday", 8, "Mint tins at half price #MintMonday"),
            ], publishers=5, topic_class="promotion"),
            item("bridgecounting", "#BridgeCounting", "covered", 22, 7, [
                post("mastodon", "tamsin@example.org", "bridgecounting", 7,
                     "Counting the bridges again #BridgeCounting"),
            ], publishers=12),
        ])


def wire(now: datetime) -> Wire:
    def headline(minutes: int, lang: str, publisher: str, title: str,
                 title_en: str | None = None) -> Headline:
        return Headline(title=title, title_en=title_en, url=f"https://{publisher}/{minutes}",
                        publisher=publisher, lang=lang,
                        published_at=iso(now - timedelta(minutes=minutes)))

    return Wire(fetched_at=iso(now), feeds_answered=128, feeds_total=131, headlines=[
        headline(6, "en", "news.example.com", "Town library extends its opening hours"),
        headline(14, "fr", "journal.example.org", "La bibliothèque ouvre plus longtemps"),
        headline(31, "ar", "sahifa.example.org", "المكتبة تفتح أبوابها مساء"),
        headline(75, "en", "daily.example.com", "New timetable for the harbour tram"),
        headline(90, "ar", "akhbar.example.org", "افتتاح حديقة جديدة قرب الميناء",
                 "A new garden opens near the harbour"),
    ])


def events(now: datetime) -> Events:
    def event(source: str, kind: str, hours: float, title: str, place: str | None,
              severity: str | None, lat: float | None = None, lon: float | None = None,
              country: str | None = None) -> Event:
        return Event(id=f"{source}:{kind}", source=source, kind=kind, title=title,
                     url=f"https://example.org/{source}/{kind}", time=iso(now - timedelta(hours=hours)),
                     place=place, lat=lat, lon=lon, severity=severity, country=country)

    def origin(source: str, name: str, ok: bool = True) -> EventSource:
        return EventSource(source=source, name=name, url=f"https://example.org/{source}", ok=ok,
                           fetched_at=iso(now - timedelta(minutes=0 if ok else 90)), count=1)

    return Events(
        sources=[origin("usgs", "Example earthquake feed"), origin("gdacs", "Example disaster feed"),
                 origin("who", "Example outbreak feed"), origin("ioda", "Example outage feed", ok=False),
                 origin("ooni", "Example blocking feed"), origin("gdelt", "Example fighting feed"),
                 origin("wikipedia", "Example war list")],
        events=[
            event("usgs", "earthquake", 0.5, "M 5.5 earthquake, 40 km off Example Bay", "Example Bay",
                  "M 5.5", -6.2, 130.1),
            event("gdacs", "disaster", 3, "Flood in Example Valley", "Example Valley", "Orange alert",
                  23.7, 90.4),
            event("ioda", "internet_outage", 5, "Connectivity drop in Example Province",
                  "Example Province", None),
            event("gdelt", "conflict", 6, "Shelling reported: Example Town", "Example Town",
                  "12 news reports in a day", 15.6, 32.5),
            event("ooni", "blocking", 20, "Example App failing in tests: Example Republic",
                  "Example Republic", "95% of tests failed", country="BD"),
            event("wikipedia", "conflict", 22, "Deaths in armed conflict in 2025: Colombia",
                  "Colombia", "2,304 deaths in 2025"),
            event("who", "outbreak", 60, "Measles in Example District", None, None),
        ])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        port = int(sys.argv[1])
        now = datetime.now(timezone.utc)
        image_url = f"http://127.0.0.1:{port}/fixture/post.png"
        app.add_api_route("/fixture/post.png", lambda: FileResponse(IMAGE))
        app.state.store = Store(str(Path(folder) / "eyes.db"))
        gap_id = seed(app.state.store, now, image_url)
        app.state.live = live_feed(now, gap_id, image_url)
        app.state.wire = wire(now)
        app.state.events = events(now)
        uvicorn.run(app, host="127.0.0.1", port=port, lifespan="off",
                    log_level="warning")
