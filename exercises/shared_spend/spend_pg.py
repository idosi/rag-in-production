"""Exercise 3h-1: a daily spend counter that ALL instances share, in Postgres.

THE BUG IT FIXES (src/rag/spend.py)
    SpendTracker keeps `current_spend` in the memory of one process. Cloud Run runs up
    to 2 instances (max-instances 2), each with its own counter:
        instance A spent $0.90 of $1, instance B spent $0.90 of $1  -> real spend $1.80
    and when an instance shuts down (min-instances 0, so after a few idle minutes)
    its counter is gone and the next instance starts again from $0.

THE FIX
    One row per UTC day in a table, and every instance adds to the SAME row:

        day         | spent_usd
        2026-12-02  | 0.734512

    Adding must be ONE SQL statement, so Postgres does the "read + add + write" under a
    row lock. Two instances that add at the same moment wait for each other; none of the
    two additions is lost. (Reading in Python, adding, then writing back = lost update.)

SAME INTERFACE AS SpendTracker
    record(cost), spent_today(), allow()  -> GuardedPipeline does not need to change.
    New: record() RETURNS the warning levels this cost crossed (problem 1: warn at
    50% and 80%, not only when the money is gone). Because Postgres hands us the total
    AFTER our own addition, exactly one instance sees each level being crossed.

RUN THE TESTS (needs Postgres: `make up`)
    uv run pytest exercises/shared_spend -q
"""

import time
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime

import psycopg

# Warn at 50% and 80% of the budget; 100% = the budget is used up (allow() turns False).
LEVELS = (0.5, 0.8, 1.0)

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_spend (
    day       date PRIMARY KEY,           -- the UTC day; one row per day
    spent_usd numeric(12, 6) NOT NULL     -- numeric, not float: money adds up exactly
);
"""


def crossed_levels(
    before: float, after: float, budget: float, levels: Sequence[float] = LEVELS
) -> list[float]:
    """The levels whose line in dollars (level * budget) lies in (before, after].

    `before` is the spend before this cost, `after` the spend after it. A level counts
    when before < line <= after: landing exactly ON the line counts, and the next cost
    (which starts on the line) does not count it again.

        budget 1.00, before 0.40, after 0.60  -> [0.5]
        budget 1.00, before 0.10, after 0.90  -> [0.5, 0.8]   (one big cost, two levels)
        budget inf (no limit)                 -> []
    """
    # TODO 1
    raise NotImplementedError


class PgSpendTracker:
    def __init__(
        self,
        conn: psycopg.Connection,
        daily_budget: float,
        clock: Callable[[], float] = time.time,
        levels: Sequence[float] = LEVELS,
    ):
        # conn is opened with autocommit=True: every statement is committed at once.
        self.conn = conn
        self.daily_budget = daily_budget
        self.clock = clock
        self.levels = levels

    def init_schema(self) -> None:
        self.conn.execute(SCHEMA)

    def _today(self) -> date:
        """Today's UTC date by the injected clock (tests move time without sleeping)."""
        return datetime.fromtimestamp(self.clock(), tz=UTC).date()

    def record(self, cost: float) -> list[float]:
        """Add `cost` to today's row in ONE statement and return the levels it crossed.

        Negative cost -> ValueError, and nothing is written.
        Hints: docs/learning/03h-shared-budget.md, section 5 (INSERT ... ON CONFLICT,
        RETURNING, and a float trap).
        """
        # TODO 2
        raise NotImplementedError

    def spent_today(self) -> float:
        """Today's total over ALL instances. No row for today yet -> 0.0."""
        # TODO 3
        raise NotImplementedError

    def allow(self) -> bool:
        # TODO 4 (one line, same rule as SpendTracker)
        raise NotImplementedError
