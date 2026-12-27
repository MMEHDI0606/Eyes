"""Robust baseline and spike test over per-bucket author counts."""
from statistics import median

from . import config
from .models import NETWORKS
from .store import Store


def stats(history: list[int]) -> tuple[float, float]:
    """(median, median absolute deviation)."""
    mid = median(history)
    return float(mid), float(median(abs(v - mid) for v in history))


def robust_z(value: int, history: list[int]) -> float:
    mid, mad = stats(history)
    # The floor of one author keeps topics that are normally absent (MAD 0) finite.
    return (value - mid) / max(1.4826 * mad, 1.0)


def history_for(store: Store, topic: str, bucket: str,
                minimum: int | None = None) -> list[int] | None:
    """Summed authors for each fully observed bucket in the baseline before `bucket`,
    oldest first. None when fewer than `minimum` buckets (MIN_BASELINE_WINDOWS unless
    given) were observed, which is too few to score the topic."""
    window = config.previous_buckets(bucket, config.BASELINE_WINDOWS)
    observed = store.observed_buckets(window[0])
    totals = {b: 0 for b in window if observed.get(b, set()).issuperset(NETWORKS)}
    if len(totals) < (config.MIN_BASELINE_WINDOWS if minimum is None else minimum):
        return None
    for row in store.topic_series(topic, window[0]):
        if row["bucket"] in totals:
            totals[row["bucket"]] += row["authors"]
    return list(totals.values())


def spiking(store: Store, topic: str, last_complete_bucket: str,
            min_authors: int | None = None) -> tuple[bool, float]:
    """Whether every one of the last CONSECUTIVE_WINDOWS complete buckets passes the
    spike rule with `min_authors` (MIN_AUTHORS unless given), and the z of the last one
    (0.0 when the topic cannot be scored)."""
    if min_authors is None:
        min_authors = config.MIN_AUTHORS
    run = [*config.previous_buckets(last_complete_bucket, config.CONSECUTIVE_WINDOWS - 1),
           last_complete_bucket]
    history = history_for(store, topic, run[0])
    if history is None:
        return False, 0.0
    authors: dict[str, dict[str, int]] = {b: {} for b in run}
    for row in store.topic_series(topic, run[0]):
        if row["bucket"] in authors:
            authors[row["bucket"]][row["network"]] = row["authors"]

    def passes(by_network: dict[str, int]) -> bool:
        total = sum(by_network.values())
        present = sum(n >= config.MIN_AUTHORS_PER_NETWORK for n in by_network.values())
        return (total >= min_authors and present >= config.NETWORKS_REQUIRED
                and robust_z(total, history) >= config.SPIKE_Z)

    return (all(passes(authors[b]) for b in run),
            robust_z(sum(authors[last_complete_bucket].values()), history))
