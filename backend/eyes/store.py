"""SQLite storage for Eyes. All timestamps are UTC ISO strings ending in 'Z'."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone

from . import config
from .models import CoverageCheck, Mention

SCHEMA = """
CREATE TABLE IF NOT EXISTS counts(
  bucket TEXT NOT NULL, network TEXT NOT NULL, topic TEXT NOT NULL,
  display TEXT NOT NULL, lang TEXT NOT NULL, authors INTEGER NOT NULL,
  sensitive INTEGER NOT NULL DEFAULT 0,  -- authors who marked their post as sensitive
  media INTEGER NOT NULL DEFAULT 0,  -- authors whose post carried a picture or video
  PRIMARY KEY(bucket, network, topic));
CREATE INDEX IF NOT EXISTS counts_topic ON counts(topic, bucket);

-- Each topic's busiest bucket of each UTC day, kept after its counts are dropped.
CREATE TABLE IF NOT EXISTS peaks(
  topic TEXT NOT NULL, day TEXT NOT NULL, authors INTEGER NOT NULL,
  PRIMARY KEY(topic, day));

-- Accounts that used each tag on each of the last seven days, today first, as one
-- Mastodon server counts them.
CREATE TABLE IF NOT EXISTS tag_days(
  topic TEXT PRIMARY KEY, fetched_at TEXT NOT NULL, accounts TEXT NOT NULL);

-- Which buckets ingestion actually ran in. A topic absent from `counts` in an
-- observed bucket had zero authors; in an unobserved bucket it is unknown.
CREATE TABLE IF NOT EXISTS observed(
  bucket TEXT NOT NULL, network TEXT NOT NULL,
  seconds INTEGER NOT NULL, posts INTEGER NOT NULL,
  PRIMARY KEY(bucket, network));

CREATE TABLE IF NOT EXISTS samples(
  url TEXT NOT NULL, topic TEXT NOT NULL, network TEXT NOT NULL,
  author TEXT NOT NULL, lang TEXT NOT NULL, text TEXT NOT NULL,
  created_at TEXT NOT NULL, text_en TEXT, media TEXT, PRIMARY KEY(url, topic));
CREATE INDEX IF NOT EXISTS samples_topic ON samples(topic, created_at);

CREATE TABLE IF NOT EXISTS coverage_checks(
  id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, checked_at TEXT NOT NULL,
  source TEXT NOT NULL, query TEXT NOT NULL, query_url TEXT NOT NULL,
  publishers INTEGER NOT NULL, first_seen TEXT, articles TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS coverage_topic ON coverage_checks(topic, checked_at);

CREATE TABLE IF NOT EXISTS gaps(
  id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, display TEXT NOT NULL,
  lang TEXT NOT NULL, state TEXT NOT NULL,
  flagged_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  spike_ended_at TEXT,
  robust_z REAL NOT NULL, authors INTEGER NOT NULL, networks TEXT NOT NULL,
  publishers INTEGER NOT NULL, covered_at TEXT, lag_hours REAL,
  topic_class TEXT, summary TEXT);
CREATE INDEX IF NOT EXISTS gaps_topic ON gaps(topic, flagged_at);

-- Readers of the daily email. An address gets issues once its owner has confirmed it.
CREATE TABLE IF NOT EXISTS subscribers(
  email TEXT PRIMARY KEY, token TEXT NOT NULL UNIQUE,
  asked_at TEXT NOT NULL,  -- when the newest confirmation email was sent
  confirmed_at TEXT);

-- How many readers have been sent each day's issue, so that nobody gets one twice.
CREATE TABLE IF NOT EXISTS issues(day TEXT PRIMARY KEY, sent INTEGER NOT NULL);
"""

# Columns added after the first release, for databases created before them.
ADDED_COLUMNS = (("counts", "sensitive", "INTEGER NOT NULL DEFAULT 0"), ("samples", "media", "TEXT"),
                 ("counts", "media", "INTEGER NOT NULL DEFAULT 0"))

GAP_UPDATABLE = {
    "state", "updated_at", "spike_ended_at", "robust_z", "authors", "networks",
    "publishers", "covered_at", "lag_hours", "topic_class", "summary",
}


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    def __init__(self, path: str | None = None):
        self.db = sqlite3.connect(path or config.DB_PATH, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        for table, column, kind in ADDED_COLUMNS:
            if column not in {r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")}:
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")

    # ---- written by ingestion -------------------------------------------------

    def upsert_count(self, bucket: str, network: str, topic: str, display: str,
                     lang: str, authors: int, sensitive: int = 0, media: int = 0) -> None:
        """Record distinct authors for a topic in a bucket. Safe to call repeatedly
        as the bucket fills: the stored value only ever grows."""
        self.db.execute(
            "INSERT INTO counts VALUES(?,?,?,?,?,?,?,?) "
            "ON CONFLICT(bucket, network, topic) DO UPDATE SET "
            "authors = max(authors, excluded.authors), "
            "sensitive = max(sensitive, excluded.sensitive), media = max(media, excluded.media)",
            (bucket, network, topic, display, lang, authors, sensitive, media))

    def record_peaks(self, since_bucket: str) -> None:
        """Raise each topic's peak of the day to its busiest bucket since `since_bucket`.
        Peaks too low to be compared with a topic on the live feed are not kept."""
        self.db.execute(
            "INSERT INTO peaks SELECT topic, substr(bucket, 1, 10), max(authors) FROM ("
            "SELECT topic, bucket, sum(authors) AS authors FROM counts WHERE bucket >= ? "
            "GROUP BY topic, bucket) GROUP BY 1, 2 HAVING max(authors) >= ? "
            "ON CONFLICT(topic, day) DO UPDATE SET authors = max(authors, excluded.authors)",
            (since_bucket, config.LIVE_MIN_AUTHORS * config.REPEAT_SHARE))

    def prune_peaks(self, before_day: str) -> None:
        self.db.execute("DELETE FROM peaks WHERE day < ?", (before_day,))

    def mark_observed(self, bucket: str, network: str, seconds: int, posts: int) -> None:
        """Record how long ingestion ran in a bucket and how many posts it read."""
        self.db.execute(
            "INSERT INTO observed VALUES(?,?,?,?) "
            "ON CONFLICT(bucket, network) DO UPDATE SET "
            "seconds = max(seconds, excluded.seconds), posts = max(posts, excluded.posts)",
            (bucket, network, seconds, posts))

    def add_samples(self, mentions: list[Mention]) -> None:
        self.db.executemany(
            "INSERT OR IGNORE INTO samples(url, topic, network, author, lang, text, "
            "created_at, media) VALUES(?,?,?,?,?,?,?,?)",
            [(m.url, m.topic, m.network, m.author, m.lang, m.text, iso(m.created_at),
              m.media or None) for m in mentions])

    def prune_samples(self, before: datetime) -> None:
        """Drop samples older than `before` unless their topic has a gap."""
        self.db.execute(
            "DELETE FROM samples WHERE created_at < ? "
            "AND topic NOT IN (SELECT topic FROM gaps)", (iso(before),))

    def prune_counts(self, before_bucket: str) -> None:
        """Drop counts older than a bucket unless their topic has a gap."""
        self.db.execute(
            "DELETE FROM counts WHERE bucket < ? "
            "AND topic NOT IN (SELECT topic FROM gaps)", (before_bucket,))

    def commit(self) -> None:
        self.db.commit()

    # ---- read by detection ----------------------------------------------------

    def observed_buckets(self, since_bucket: str) -> dict[str, set[str]]:
        """bucket -> networks that were observed for at least MIN_OBSERVED_FRACTION of it."""
        floor = config.WINDOW_SECONDS * config.MIN_OBSERVED_FRACTION
        out: dict[str, set[str]] = {}
        for r in self.db.execute(
                "SELECT bucket, network FROM observed WHERE bucket >= ? AND seconds >= ?",
                (since_bucket, floor)):
            out.setdefault(r["bucket"], set()).add(r["network"])
        return out

    def observed_summary(self, since_bucket: str) -> list[sqlite3.Row]:
        """Per network: newest bucket with data, and seconds observed since a bucket."""
        return self.db.execute(
            "SELECT network, max(bucket) AS last_bucket, "
            "sum(CASE WHEN bucket >= ? THEN seconds ELSE 0 END) AS seconds "
            "FROM observed GROUP BY network", (since_bucket,)).fetchall()

    def bucket_topics(self, bucket: str) -> list[sqlite3.Row]:
        """Per topic in one bucket: display, lang, total authors, how many of them marked
        their post as sensitive, and a JSON object of authors by network. Most active first. min(display) prefers the spelling
        with capitals, which coverage needs to split a tag into words."""
        return self.db.execute(
            "SELECT topic, min(display) AS display, max(lang) AS lang, "
            "sum(authors) AS authors, sum(sensitive) AS sensitive, sum(media) AS media, "
            "json_group_object(network, authors) AS by_network "
            "FROM counts WHERE bucket = ? GROUP BY topic ORDER BY authors DESC",
            (bucket,)).fetchall()

    def busy_days(self, topic: str, bucket: str, authors: int) -> int:
        """Days from REPEAT_LOOKBACK_DAYS to REPEAT_AFTER_DAYS before the day of `bucket`
        on which the topic's busiest bucket had at least REPEAT_SHARE of `authors`."""
        day = config.parse_bucket(bucket).date()
        return self.db.execute(
            "SELECT count(*) FROM peaks WHERE topic = ? AND day >= ? AND day <= ? AND authors >= ?",
            (topic, str(day - timedelta(days=config.REPEAT_LOOKBACK_DAYS)),
             str(day - timedelta(days=config.REPEAT_AFTER_DAYS)),
             config.REPEAT_SHARE * authors)).fetchone()[0]

    def set_tag_days(self, topic: str, now: datetime, accounts: list[int]) -> None:
        """Store a tag's daily accounts, and forget tags not asked about in a week."""
        self.db.execute("DELETE FROM tag_days WHERE fetched_at < ?",
                        (iso(now - timedelta(days=7)),))
        self.db.execute("INSERT OR REPLACE INTO tag_days VALUES(?,?,?)",
                        (topic, iso(now), json.dumps(accounts)))

    def tag_days(self, topic: str, since: str = "") -> list[int] | None:
        """A tag's daily accounts, today first, when they were fetched at or after `since`."""
        row = self.db.execute("SELECT accounts FROM tag_days WHERE topic = ? AND fetched_at >= ?",
                              (topic, since)).fetchone()
        return json.loads(row["accounts"]) if row else None

    def topic_series(self, topic: str, since_bucket: str) -> list[sqlite3.Row]:
        """Rows (bucket, network, authors) for a topic, oldest first."""
        return self.db.execute(
            "SELECT bucket, network, authors FROM counts "
            "WHERE topic = ? AND bucket >= ? ORDER BY bucket", (topic, since_bucket)).fetchall()

    def samples_for(self, topic: str, limit: int = config.SAMPLES_PER_TOPIC) -> list[sqlite3.Row]:
        return self.db.execute(
            "SELECT * FROM samples WHERE topic = ? ORDER BY created_at DESC LIMIT ?",
            (topic, limit)).fetchall()

    def set_translation(self, url: str, text_en: str) -> None:
        self.db.execute("UPDATE samples SET text_en = ? WHERE url = ?", (text_en, url))

    # ---- coverage -------------------------------------------------------------

    def add_coverage_check(self, topic: str, check: CoverageCheck) -> None:
        first = check.first_seen
        self.db.execute(
            "INSERT INTO coverage_checks(topic, checked_at, source, query, query_url, "
            "publishers, first_seen, articles) VALUES(?,?,?,?,?,?,?,?)",
            (topic, iso(check.checked_at), check.source, check.query, check.query_url,
             check.publishers, iso(first) if first else None,
             json.dumps([{"title": a.title, "url": a.url, "publisher": a.publisher,
                          "seen_at": iso(a.seen_at)} for a in check.articles])))

    def coverage_checks(self, topic: str, since: datetime) -> list[sqlite3.Row]:
        """Coverage checks for a topic since a time, newest first."""
        return self.db.execute(
            "SELECT * FROM coverage_checks WHERE topic = ? AND checked_at >= ? "
            "ORDER BY checked_at DESC", (topic, iso(since))).fetchall()

    # ---- gaps -----------------------------------------------------------------

    def insert_gap(self, *, topic: str, display: str, lang: str, state: str,
                   flagged_at: datetime, robust_z: float, authors: int,
                   networks: dict[str, int], publishers: int) -> int:
        now = iso(flagged_at)
        cur = self.db.execute(
            "INSERT INTO gaps(topic, display, lang, state, flagged_at, updated_at, "
            "robust_z, authors, networks, publishers) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (topic, display, lang, state, now, now, robust_z, authors,
             json.dumps(networks), publishers))
        return cur.lastrowid

    def update_gap(self, gap_id: int, **fields) -> None:
        unknown = set(fields) - GAP_UPDATABLE
        if unknown:
            raise ValueError(f"not updatable: {sorted(unknown)}")
        for key in ("updated_at", "spike_ended_at", "covered_at"):
            if isinstance(fields.get(key), datetime):
                fields[key] = iso(fields[key])
        if isinstance(fields.get("networks"), dict):
            fields["networks"] = json.dumps(fields["networks"])
        assignments = ", ".join(f"{k} = ?" for k in fields)
        self.db.execute(f"UPDATE gaps SET {assignments} WHERE id = ?", (*fields.values(), gap_id))

    def get_gap(self, gap_id: int) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM gaps WHERE id = ?", (gap_id,)).fetchone()

    def active_gap(self, topic: str) -> sqlite3.Row | None:
        """The gap for this topic whose spike has not ended yet, if any."""
        return self.db.execute(
            "SELECT * FROM gaps WHERE topic = ? AND spike_ended_at IS NULL "
            "ORDER BY flagged_at DESC LIMIT 1", (topic,)).fetchone()

    def active_gaps(self) -> list[sqlite3.Row]:
        return self.db.execute(
            "SELECT * FROM gaps WHERE spike_ended_at IS NULL ORDER BY flagged_at DESC").fetchall()

    def list_gaps(self, state: str | None = None, limit: int = 200) -> list[sqlite3.Row]:
        if state:
            return self.db.execute(
                "SELECT * FROM gaps WHERE state = ? ORDER BY flagged_at DESC LIMIT ?",
                (state, limit)).fetchall()
        return self.db.execute(
            "SELECT * FROM gaps ORDER BY flagged_at DESC LIMIT ?", (limit,)).fetchall()

    # ---- newsletter -----------------------------------------------------------

    def subscriber(self, email: str) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM subscribers WHERE email = ?", (email,)).fetchone()

    def ask_subscriber(self, email: str, token: str, now: datetime) -> None:
        """Record that a confirmation email went out, and forget addresses that never
        answered one in a week."""
        self.db.execute("DELETE FROM subscribers WHERE confirmed_at IS NULL AND asked_at < ?",
                        (iso(now - timedelta(days=7)),))
        self.db.execute(
            "INSERT INTO subscribers(email, token, asked_at) VALUES(?,?,?) "
            "ON CONFLICT(email) DO UPDATE SET asked_at = excluded.asked_at",
            (email, token, iso(now)))

    def asked_since(self, since: datetime) -> int:
        return self.db.execute("SELECT count(*) FROM subscribers WHERE asked_at >= ?",
                               (iso(since),)).fetchone()[0]

    def confirm_subscriber(self, token: str, now: datetime) -> bool:
        return self.db.execute(
            "UPDATE subscribers SET confirmed_at = coalesce(confirmed_at, ?) WHERE token = ?",
            (iso(now), token)).rowcount > 0

    def remove_subscriber(self, token: str) -> None:
        self.db.execute("DELETE FROM subscribers WHERE token = ?", (token,))

    def confirmed_subscribers(self) -> list[sqlite3.Row]:
        return self.db.execute("SELECT email, token FROM subscribers "
                               "WHERE confirmed_at IS NOT NULL ORDER BY confirmed_at, email").fetchall()

    def issue_sent(self, day: str) -> int:
        row = self.db.execute("SELECT sent FROM issues WHERE day = ?", (day,)).fetchone()
        return row["sent"] if row else 0

    def record_issue(self, day: str, sent: int) -> None:
        self.db.execute("INSERT INTO issues VALUES(?,?) "
                        "ON CONFLICT(day) DO UPDATE SET sent = sent + excluded.sent", (day, sent))
