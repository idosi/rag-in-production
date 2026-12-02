"""Tests for exercise 3h-1. Make them green one TODO at a time, commit after each green step."""

import math
import threading

import pytest
from spend_pg import PgSpendTracker, crossed_levels

DAY = 1_764_633_600.0  # 2025-12-02 00:00 UTC; any fixed time works


class FakeClock:
    def __init__(self, t=DAY + 3600):
        self.t = t

    def __call__(self):
        return self.t


def tracker(connect, budget=1.00, clock=None):
    t = PgSpendTracker(connect(), daily_budget=budget, clock=clock or FakeClock())
    t.init_schema()
    return t


# ---------- TODO 1: crossed_levels (no database) ----------


def test_1_one_level_crossed():
    assert crossed_levels(0.40, 0.60, 1.00) == [0.5]


def test_2_one_big_cost_crosses_two_levels():
    assert crossed_levels(0.10, 0.90, 1.00) == [0.5, 0.8]


def test_3_landing_on_the_line_counts_once():
    assert crossed_levels(0.30, 0.50, 1.00) == [0.5]
    assert crossed_levels(0.50, 0.60, 1.00) == []  # starts on the line: not again


def test_4_levels_are_relative_to_the_budget_and_no_limit_never_warns():
    assert crossed_levels(3.00, 4.10, 5.00) == [0.8]  # line = 4.00
    assert crossed_levels(0.00, 1.00, 2.00) == [0.5]
    assert crossed_levels(0.00, 1_000.0, math.inf) == []


# ---------- TODO 2 + 3: record and spent_today ----------


def test_5_record_adds_up(connect):
    t = tracker(connect)
    t.record(0.25)
    t.record(0.10)
    assert t.spent_today() == pytest.approx(0.35)


def test_6_nothing_recorded_today_is_zero(connect):
    assert tracker(connect).spent_today() == 0.0


def test_7_negative_cost_raises_and_writes_nothing(connect):
    t = tracker(connect)
    with pytest.raises(ValueError):
        t.record(-0.01)
    assert t.spent_today() == 0.0


def test_8_two_instances_share_one_counter(connect):
    a = tracker(connect)  # instance A, its own connection
    b = tracker(connect)  # instance B, another connection
    a.record(0.30)
    b.record(0.40)
    assert a.spent_today() == pytest.approx(0.70)
    assert b.spent_today() == pytest.approx(0.70)


def test_9_a_restart_does_not_reset_the_count(connect):
    tracker(connect).record(0.60)
    after_restart = tracker(connect)  # new object, new connection: like a new container
    assert after_restart.spent_today() == pytest.approx(0.60)


def test_10_a_new_utc_day_starts_from_zero(connect):
    clock = FakeClock()
    t = tracker(connect, clock=clock)
    t.record(0.90)
    clock.t += 86400
    assert t.spent_today() == 0.0
    clock.t -= 86400
    assert t.spent_today() == pytest.approx(0.90)  # yesterday's row is kept (history)


def test_11_record_returns_the_levels_crossed_even_across_instances(connect):
    a = tracker(connect)
    b = tracker(connect)
    assert a.record(0.45) == []
    assert b.record(0.10) == [0.5]  # B pushed the SHARED total over 50%
    assert a.record(0.30) == [0.8]  # 0.55 -> 0.85
    assert b.record(0.05) == []


# ---------- TODO 4: allow ----------


def test_12_allow_is_false_for_every_instance_once_the_shared_budget_is_used(connect):
    a = tracker(connect, budget=0.70)
    b = tracker(connect, budget=0.70)
    a.record(0.30)
    assert b.allow()
    b.record(0.40)  # exactly the budget
    assert not a.allow()
    assert not b.allow()


# ---------- the hard one: many instances at the same moment ----------


def test_13_parallel_records_lose_nothing_and_each_level_fires_once(connect):
    """8 "instances" x 50 records of $0.01 at the same time = exactly $4.00.

    A version that SELECTs the total, adds in Python and UPDATEs it back loses updates
    here (two read 1.23, both write 1.24). And every level must be reported exactly once
    in total, by whichever instance crossed it.
    """
    trackers = [tracker(connect, budget=4.00) for _ in range(8)]
    seen: list[float] = []
    seen_lock = threading.Lock()

    def work(t):
        for _ in range(50):
            levels = t.record(0.01)
            with seen_lock:
                seen.extend(levels)

    threads = [threading.Thread(target=work, args=(t,)) for t in trackers]
    for th in threads:
        th.start()
    for th in threads:
        th.join()

    assert trackers[0].spent_today() == pytest.approx(4.00)
    assert sorted(seen) == [0.5, 0.8, 1.0]
