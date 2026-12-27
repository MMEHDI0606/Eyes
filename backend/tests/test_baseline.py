import pytest

from eyes import baseline, config
from eyes.store import Store

LAST = "2026-12-26T13:00:00Z"
PREV = config.previous_buckets(LAST, 1)[0]


def seeded(observed=48, networks=("bluesky", "mastodon")) -> Store:
    s = Store(":memory:")
    for b in [*config.previous_buckets(LAST, observed), LAST]:
        for n in networks:
            s.mark_observed(b, n, config.WINDOW_SECONDS, 100)
    return s


def put(s, bucket, bluesky, mastodon):
    for network, n in (("bluesky", bluesky), ("mastodon", mastodon)):
        if n:
            s.upsert_count(bucket, network, "tag", "#Tag", "en", n)


def test_stats_and_z():
    assert baseline.stats([1, 2, 3, 4, 100]) == (3.0, 1.0)
    assert baseline.robust_z(10, [1, 2, 3, 4, 100]) == pytest.approx(7 / 1.4826)


def test_z_with_zero_mad_uses_floor():
    assert baseline.robust_z(30, [0] * 50) == 30.0
    assert baseline.robust_z(5, [5] * 50) == 0.0


def test_history_needs_minimum_observed_buckets():
    assert baseline.history_for(
        seeded(config.MIN_BASELINE_WINDOWS - 1), "tag", LAST) is None
    history = baseline.history_for(seeded(config.MIN_BASELINE_WINDOWS), "tag", LAST)
    assert history == [0] * config.MIN_BASELINE_WINDOWS


def test_history_ignores_buckets_not_observed_on_every_network():
    s = seeded(30)
    unobserved = config.previous_buckets(LAST, 40)[0]
    s.mark_observed(unobserved, "bluesky", config.WINDOW_SECONDS, 100)
    put(s, unobserved, 500, 0)
    put(s, PREV, 7, 2)
    assert baseline.history_for(s, "tag", LAST) == [0] * 29 + [9]
    assert baseline.history_for(seeded(48, ("bluesky",)), "tag", LAST) is None


def test_spike():
    s = seeded()
    put(s, PREV, 30, 5)
    put(s, LAST, 40, 5)
    assert baseline.spiking(s, "tag", LAST) == (True, 45.0)


@pytest.mark.parametrize("prev, last", [
    ((60, 0), (60, 0)),    # one network only
    ((60, 2), (60, 2)),    # second network below the presence minimum
    ((0, 0), (60, 10)),    # one bucket only
    ((20, 5), (60, 10)),   # first bucket below the author minimum
])
def test_not_a_spike(prev, last):
    s = seeded()
    put(s, PREV, *prev)
    put(s, LAST, *last)
    assert baseline.spiking(s, "tag", LAST)[0] is False


def test_spike_with_a_lower_author_minimum():
    s = seeded()
    put(s, PREV, 20, 5)
    put(s, LAST, 60, 10)
    assert baseline.spiking(s, "tag", LAST, 25) == (True, 70.0)
    assert baseline.spiking(s, "tag", LAST, 26)[0] is False


def test_steady_busy_topic_is_not_a_spike():
    s = seeded()
    for b in [*config.previous_buckets(LAST, 48), LAST]:
        put(s, b, 60, 10)
    assert baseline.spiking(s, "tag", LAST) == (False, 0.0)


def test_unscorable_topic_is_not_a_spike():
    s = seeded(5)
    put(s, PREV, 60, 10)
    put(s, LAST, 60, 10)
    assert baseline.spiking(s, "tag", LAST) == (False, 0.0)
