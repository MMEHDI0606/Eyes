"""The Eyes API over a seeded temporary database, for the Playwright tests.

Usage: python fixture_api.py PORT. Every topic, author and link here is invented.
"""
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from eyes import config  # noqa: E402
from eyes.app import app  # noqa: E402
from eyes.models import LAG, OPEN_GAP, Article, CoverageCheck, Mention  # noqa: E402
from eyes.store import Store  # noqa: E402

HOURS_OBSERVED = 80
MASTODON_MISSING = range(10, 16)  # hours ago


def seed(store: Store, now: datetime) -> None:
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
               hours: float, text: str) -> str:
        url = f"https://example.org/{network}/{author}/{topic}"
        store.add_samples([Mention(network, author, topic, display, lang, ago(hours), url, text)])
        return url

    # (a) open, spike still running
    topic, display = "paperlanternferry", "#PaperLanternFerry"
    counts(topic, display, "en", range(0, 5), 64, 9)
    store.insert_gap(topic=topic, display=display, lang="en", state=OPEN_GAP,
                     flagged_at=ago(2.1), robust_z=21.4, authors=73,
                     networks={"bluesky": 64, "mastodon": 9}, publishers=1)
    sample(topic, display, "bluesky", "rowan.example.org", "en", 2.5,
           "The paper lanterns are out on the ferry again #PaperLanternFerry")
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


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        app.state.store = Store(str(Path(folder) / "eyes.db"))
        seed(app.state.store, datetime.now(timezone.utc))
        uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), lifespan="off",
                    log_level="warning")
