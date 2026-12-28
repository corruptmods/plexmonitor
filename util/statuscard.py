"""The words on the modern dashboard: titles, episode lists, the queue.

Everything here is plain text on lines of its own. Columns look good on a
desktop, but phones stack them into one long list; lines read the same on
both, and each app wraps them to fit.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Tuple

from util.downloadclient import eta_seconds

_EPISODE = re.compile(r"(.+?)[ ._-]+S(\d{1,4})E(\d{1,4})\b", re.IGNORECASE)
_YEAR = re.compile(r"(.+?)\s+\(?((?:19|20)\d\d)\)?$")
# Episodes of one show further apart than this get a line each time.
GROUP_SPAN = 24 * 3600.0
# Imported together: a season pack arrives as many files within minutes.
TOGETHER = 15 * 60.0
MAX_RUNS = 4


def episode_of(name: Any) -> Tuple[str, int, int] | None:
    """(show, season, episode) from "Show S01E02" or a release name."""
    match = _EPISODE.match(str(name or ""))
    if not match:
        return None
    show = match[1]
    if " " not in show:
        show = show.replace(".", " ").replace("_", " ")
    return show.strip(" -"), int(match[2]), int(match[3])


def title_parts(name: str) -> Tuple[str, str]:
    """A title and what follows it: ("Glasswing", "(2024)")."""
    found = episode_of(name)
    if found:
        return found[0], f"S{found[1]:02d}E{found[2]:02d}"
    match = _YEAR.match(name)
    return (match[1], f"({match[2]})") if match else (name, "")


def episode_runs(episodes: List[Tuple[int, int]]) -> str:
    """[(1, 1), (1, 2), (1, 3), (1, 8)] -> "S01E01–03, E08"."""
    runs: List[List[int]] = []
    for season, number in sorted(set(episodes)):
        if runs and runs[-1][0] == season and runs[-1][2] == number - 1:
            runs[-1][2] = number
        else:
            runs.append([season, number, number])
    parts, last = [], None
    for season, first, final in runs[:MAX_RUNS]:
        text = f"E{first:02d}" + (f"–{final:02d}" if final > first else "")
        parts.append(text if season == last else f"S{season:02d}{text}")
        last = season
    left = sum(final - first + 1 for _s, first, final in runs[MAX_RUNS:])
    return ", ".join(parts) + (f" +{left}" if left else "")


def group_shows(items: List[Dict[str, Any]],
                span: float = GROUP_SPAN) -> List[List[Dict[str, Any]]]:
    """Newest first: the episodes of one show together, where its newest
    one was; everything else on its own."""
    groups: List[List[Dict[str, Any]]] = []
    open_shows: Dict[str, List[Dict[str, Any]]] = {}
    for item in items:
        found = episode_of(item.get("name"))
        key = "".join(c for c in found[0].lower() if c.isalnum()) \
            if found else ""
        group = open_shows.get(key) if key else None
        if group is not None and (float(group[0].get("completed") or 0)
                                  - float(item.get("completed") or 0)
                                  <= span):
            group.append(item)
            continue
        group = [item]
        groups.append(group)
        if key:
            open_shows[key] = group
    return groups


def group_title(group: List[Dict[str, Any]]) -> Tuple[str, str]:
    """What a group is called: its title, and its episodes or year."""
    episodes = [found for item in group
                if (found := episode_of(item.get("name")))]
    if episodes and len(episodes) == len(group):
        return episodes[0][0], episode_runs([e[1:] for e in episodes])
    item = group[0]
    return title_parts(str(item.get("display") or item.get("name")
                           or "Unknown"))


def time_left(text: Any) -> str:
    """"0:18:05" -> "19m", "1:05:00" -> "1h 5m". As given when it isn't
    a time."""
    seconds = eta_seconds(text)
    if seconds is None:
        return str(text or "")
    minutes = int(-(-seconds // 60))
    if minutes <= 1:
        return "1m"
    days, rest = divmod(minutes, 1440)
    hours, minutes = divmod(rest, 60)
    if days:
        return f"{days}d {hours}h"
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def queue_lines(queue: List[Dict[str, Any]], name: Callable[[Any], str],
                bar: Callable[[float], str],
                safe: Callable[[Any], str]) -> str:
    """The queue: a bar for each job that is moving, then one line for each
    that isn't."""
    moving, waiting = [], []
    for job in queue:
        title = name(job.get("name") or "Unknown")
        left, size = time_left(job.get("timeleft")), str(job.get("size") or "")
        status = str(job.get("status") or "")
        try:
            done = float(job.get("progress") or 0)
        except (TypeError, ValueError):
            done = 0.0
        if not status:
            detail = [f"{left} left" if left else "",
                      str(job.get("speed") or ""), size]
            whole = " ".join(part for part in title_parts(title) if part)
            lines = [f"**{safe(whole)}**", bar(done)]
            if any(detail):
                lines.append("-# " + " · ".join(safe(d) for d in detail if d))
            moving.append("\n".join(lines))
            continue
        percent = max(0, min(100, int(done))) if done == done else 0
        # Under "Waiting", that a job is queued goes without saying.
        said = "" if status == "queued" and not percent and any(
            not j.get("status") for j in queue) else status
        if percent:
            said += f" at {percent}%"
        waiting.append(titled(title, [said, left, size], safe))
    parts = list(moving)
    if waiting:
        parts.append(("**Waiting**\n" if moving else "") + "\n".join(waiting))
    return "\n\n".join(parts)


def titled(name: str, details: List[str], safe: Callable[[Any], str]) -> str:
    """One line: the title in bold, the rest of its name, then details."""
    title, rest = title_parts(name)
    head = f"**{safe(title)}**" + (f" {safe(rest)}" if rest else "")
    return " · ".join([head] + [safe(d) for d in details if d])
