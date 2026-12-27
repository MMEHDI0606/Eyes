"""Tunable parameters for Eyes. Every value can be overridden by an environment
variable of the same name prefixed with EYES_ (for example EYES_WINDOW_SECONDS=120).

No topic, hashtag, country or viewpoint may appear in this file or in scoring code.
"""
import os
from datetime import datetime, timedelta, timezone


def _int(name: str, default: int) -> int:
    return int(os.getenv(f"EYES_{name}", default))


def _float(name: str, default: float) -> float:
    return float(os.getenv(f"EYES_{name}", default))


DB_PATH = os.getenv("EYES_DB_PATH", "eyes.db")

# Counting window. All counts, baselines and spike tests are per window ("bucket").
WINDOW_SECONDS = _int("WINDOW_SECONDS", 3600)

# Baseline: median and MAD of a topic over this many previous buckets (7 days of hours).
BASELINE_WINDOWS = _int("BASELINE_WINDOWS", 168)
# Buckets with ingestion data required before a topic can be scored at all.
MIN_BASELINE_WINDOWS = _int("MIN_BASELINE_WINDOWS", 24)

# Spike rule.
SPIKE_Z = _float("SPIKE_Z", 3.5)
CONSECUTIVE_WINDOWS = _int("CONSECUTIVE_WINDOWS", 2)
MIN_AUTHORS = _int("MIN_AUTHORS", 30)  # distinct authors per bucket, summed over networks
# A topic with fewer authors than MIN_AUTHORS passes the spike rule from this many, and is
# then flagged only with the label the model must give it (gaps.FLAGGED). Measured on one
# day of live data: 9 topics passed with 30 authors and 10 more with 15 to 29.
LOW_MIN_AUTHORS = _int("LOW_MIN_AUTHORS", 15)
NETWORKS_REQUIRED = _int("NETWORKS_REQUIRED", 2)
MIN_AUTHORS_PER_NETWORK = _int("MIN_AUTHORS_PER_NETWORK", 3)  # to count a network as present

# Live feed: a topic is shown as rising while its window is still filling. Its count so
# far is tested against full windows, so the test can only be late, never early.
LIVE_MIN_AUTHORS = _int("LIVE_MIN_AUTHORS", 15)
LIVE_MIN_BASELINE_WINDOWS = _int("LIVE_MIN_BASELINE_WINDOWS", 3)
# With a short history the spread of a busy topic is small, and a rise of a few percent
# would pass the spike test. Rising also means this many times the topic's median.
LIVE_MIN_RATIO = _float("LIVE_MIN_RATIO", 2.0)

# A topic is neither shown nor flagged when at least this share of its authors marked
# their own posts as sensitive. Measured on one hour of live data: adult tags had 39% to
# 49% of authors marking their posts, and no other tag with 15 or more authors passed 26%.
SENSITIVE_SHARE = _float("SENSITIVE_SHARE", 0.3)

# A topic is neither shown nor flagged when at least this share of its authors attached a
# picture or video, counted among the authors who did not mark their post as sensitive.
# Measured on 25 minutes of live data, 55 tags with 15 or more authors on both networks:
# photo, art and pet tags had 76% to 97%, as did general tags filled by accounts that post
# links with the article's picture, and tags about politics and war had 25% to 59%.
MEDIA_SHARE = _float("MEDIA_SHARE", 0.75)

# A topic is not rising when it was this busy before: on REPEAT_DAYS earlier days its
# busiest window had at least REPEAT_SHARE of the authors it has now. Tags people use
# every day or every week pass the spike test each time, because they are quiet in most
# windows and so their median is low. Days nearer than REPEAT_AFTER_DAYS do not count,
# so that a story which has run for a few days is not taken for a habit.
REPEAT_SHARE = _float("REPEAT_SHARE", 0.5)
REPEAT_DAYS = _int("REPEAT_DAYS", 2)
REPEAT_AFTER_DAYS = _int("REPEAT_AFTER_DAYS", 7)
REPEAT_LOOKBACK_DAYS = _int("REPEAT_LOOKBACK_DAYS", 28)

# A topic is not rising either when its tag is in use every day: on HABIT_DAYS of the six
# days before today, the largest Mastodon server counted at least HABIT_SHARE of the
# accounts of the tag's busiest day of the seven. Eyes needs weeks to know this from its
# own counts, and that server reports it at once. Measured on 22 tags of one day: ten
# daily prompts and hobby tags had 5 or 6 such days and five stories had 0 to 2. Four
# tags about wars and politics that are busy every day had 6, so a rise inside one of
# those is only seen once the tag has over twice the accounts of its usual day.
HABIT_SHARE = _float("HABIT_SHARE", 0.5)
HABIT_DAYS = _int("HABIT_DAYS", 5)

# Coverage rule.
COVERAGE_FLOOR = _int("COVERAGE_FLOOR", 2)  # distinct publishers at or below this = not covered
COVERAGE_LOOKBACK_HOURS = _int("COVERAGE_LOOKBACK_HOURS", 24)

# A bucket counts as observed for a network when ingestion ran for at least this share of it.
MIN_OBSERVED_FRACTION = _float("MIN_OBSERVED_FRACTION", 0.5)

# Counts below this are not stored, to bound storage; scoring reads them as zero.
MIN_STORED_AUTHORS = _int("MIN_STORED_AUTHORS", 3)

# Sample posts kept per topic for evidence cards.
SAMPLES_PER_TOPIC = _int("SAMPLES_PER_TOPIC", 20)
SAMPLE_MIN_AUTHORS = _int("SAMPLE_MIN_AUTHORS", 10)  # only keep samples for topics this active


def bucket_start(dt: datetime) -> str:
    """UTC start of the bucket containing dt, as 'YYYY-MM-DDTHH:MM:SSZ'."""
    epoch = int(dt.timestamp())
    floored = epoch - epoch % WINDOW_SECONDS
    return datetime.fromtimestamp(floored, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_bucket(bucket: str) -> datetime:
    return datetime.strptime(bucket, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def previous_buckets(bucket: str, n: int) -> list[str]:
    """The n buckets before `bucket`, oldest first."""
    start = parse_bucket(bucket)
    return [
        (start - timedelta(seconds=WINDOW_SECONDS * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for i in range(n, 0, -1)
    ]
