"""How many streams ran at once over the last day, for the dashboard's graph.

Kept as the highest count seen in each half hour. The bot adds what it sees
on every poll; where Tautulli is the source, its history fills in the time
before the bot was started, or away. Saved in data/busy.json, so a restart
doesn't empty the graph on setups without Tautulli.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

from util.jsonfile import read_json, write_json

SLOT = 1800                     # seconds one remembered count covers
COLUMN = 5400                   # seconds one column of the graph covers
COLUMNS = 16                    # 16 x 90 minutes: a day
LEVELS = 4                      # heights a column can have, besides empty


class BusyHistory:
    def __init__(self, path: str) -> None:
        self.path = path
        self._slots: Dict[int, int] = {}
        saved = read_json(path, {})
        for key, value in (saved.items() if isinstance(saved, dict) else ()):
            try:
                self._slots[int(key)] = max(0, int(value))
            except (TypeError, ValueError):
                continue

    def note(self, count: int, now: float) -> None:
        """`count` streams are running now."""
        slot = int(now // SLOT)
        if count > self._slots.get(slot, -1):
            self._slots[slot] = count
            self._save(now)

    def fill(self, plays: Iterable[Tuple[float, float]], now: float) -> None:
        """Add plays from a history, as (started, stopped)."""
        events: List[Tuple[float, int]] = []
        oldest = now - (COLUMNS + 1) * COLUMN
        for started, stopped in plays:
            started, stopped = max(started, oldest), min(stopped, now)
            if stopped > started:
                events += [(started, 1), (stopped, -1)]
        # One that ends as another starts isn't two at once.
        events.sort()
        running = 0
        for index, (at, change) in enumerate(events[:-1]):
            running += change
            until = events[index + 1][0]
            if running <= 0 or until <= at:
                continue
            for slot in range(int(at // SLOT), int((until - 1e-6) // SLOT) + 1):
                self._slots[slot] = max(self._slots.get(slot, 0), running)
        self._save(now)

    def _save(self, now: float) -> None:
        first = self._first_slot(now)
        self._slots = {k: v for k, v in self._slots.items() if k >= first}
        write_json(self.path, {str(k): v for k, v in self._slots.items()})

    @staticmethod
    def _first_slot(now: float) -> int:
        return (int(now // COLUMN) + 1 - COLUMNS) * (COLUMN // SLOT)

    def columns(self, now: float) -> List[int]:
        """The highest count in each column, the current one last. Columns
        start at fixed times, so the graph moves once per column."""
        first, per = self._first_slot(now), COLUMN // SLOT
        return [max(self._slots.get(first + column * per + part, 0)
                    for part in range(per)) for column in range(COLUMNS)]

    def peak(self, now: float) -> Optional[Tuple[int, int]]:
        """(count, when) of the busiest half hour shown, the latest one if
        there are several. None when nothing ran."""
        first = self._first_slot(now)
        shown = [(count, slot) for slot, count in self._slots.items()
                 if slot >= first and slot * SLOT <= now and count > 0]
        if not shown:
            return None
        count, slot = max(shown)
        return count, slot * SLOT


def levels(counts: List[int]) -> List[int]:
    """Counts as column heights, 0 to LEVELS. One stream on a quiet day is a
    low column, not a full one."""
    top = max([LEVELS, *counts])
    return [-(-count * LEVELS // top) if count > 0 else 0 for count in counts]


def plays_from_tautulli(rows: Any, now: float) -> List[Tuple[float, float]]:
    """(started, stopped) of each history row. One still playing has no
    usable end yet, so it runs until now."""
    plays = []
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict):
            continue
        try:
            started = float(row.get("started") or 0)
            stopped = float(row.get("stopped") or 0)
        except (TypeError, ValueError):
            continue
        if started <= 0:
            continue
        if row.get("state") or stopped < started:
            stopped = now
        plays.append((started, stopped))
    return plays
