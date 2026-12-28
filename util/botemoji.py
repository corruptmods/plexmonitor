"""The bot's own emoji: the pieces of its progress bars, and its icons.

Discord lets a bot own emoji (an "application emoji"), usable anywhere it
posts, with nothing to upload to a server. The modern look draws with them,
so a coloured progress bar is plain text in the message: moving it
costs no more than changing a number, and no picture is ever attached.

They are uploaded once, the first time the bot runs with them, slowly and in
the background; after that every start only reads the list. Until they are
all there (or if Discord refuses them) callers get "" and draw with ordinary
characters instead.

A bar is a row of identical pills, each empty, half full or full: px0,
p<colour>1 and p<colour>2. They keep a small gap on purpose. A bar drawn as one solid line shows faint
seams wherever two emoji meet, on any screen whose scale isn't a whole number,
and no picture can prevent that; with gaps there is nothing to join up.

The dashboard's graph is drawn the same way: each emoji is two columns of it,
one for every pair of heights (pc00 to pc44).

Names are short because Discord counts the whole <:name:id> tag towards the
6000 characters a message may hold. Changing how one looks needs a new
PREFIX, or the ones already uploaded would be kept.
"""

from __future__ import annotations

import asyncio
import io
import logging
from typing import Any, Dict, List, Optional, Tuple

import discord

try:
    from PIL import Image, ImageDraw
    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False

logger = logging.getLogger("plexmonitor.emoji")

PREFIX = "p"
COLOURS: Dict[str, Tuple[int, int, int]] = {
    "g": (35, 165, 90),         # direct play, online
    "a": (240, 178, 50),        # transcoding
    "b": (88, 145, 245),        # downloading
}
OFFLINE = (242, 63, 67)
# Grey that shows on both the dark and the light theme.
TRACK = (128, 132, 142, 90)

SIZE = 96                       # as uploaded; Discord draws them at ~22px
SCALE = 4                       # drawn this much bigger, then shrunk
BAR = 0.36                      # the bar's height, as part of a tile
GAP = 0.10                      # between two pills, likewise
CHART_LEVELS = 4                # heights of a graph column, besides empty
# Between two uploads. There are a few dozen, once, and nothing waits for
# them, so there is no reason to hurry Discord.
UPLOAD_GAP = 3.0
RETRY_AFTER = 1800.0
RETRIES = 5


def _tile(colour: Optional[Tuple[int, int, int]], fill: int):
    big = SIZE * SCALE
    height, gap = big * BAR, big * GAP
    top = (big - height) / 2
    box = [gap / 2, top, big - gap / 2, top + height]
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(image).rounded_rectangle(box, radius=height / 2,
                                            fill=TRACK)
    if colour and fill:
        full = Image.new("RGBA", image.size, (0, 0, 0, 0))
        ImageDraw.Draw(full).rounded_rectangle(box, radius=height / 2,
                                               fill=(*colour, 255))
        image.paste(full.crop((0, 0, big * fill // 2, big)), (0, 0))
    return image


def _play(colour):
    big = SIZE * SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    # Towards the left, in line with the text under it.
    points = [(big * .14, big * .22), (big * .66, big * .50),
              (big * .14, big * .78)]
    draw.polygon(points, fill=(*colour, 255))
    # Rounded corners: the outline again, with round joins.
    width = round(big * .10)
    draw.line(points + points[:2], fill=(*colour, 255), width=width,
              joint="curve")
    for x, y in points:
        draw.ellipse([x - width / 2, y - width / 2,
                      x + width / 2, y + width / 2], fill=(*colour, 255))
    return image


def _pause(colour):
    big = SIZE * SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for x in (.09, .39):
        draw.rounded_rectangle([big * x, big * .20, big * (x + .18),
                                big * .80], radius=big * .06,
                               fill=(*colour, 255))
    return image


def _dot(colour):
    big = SIZE * SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse([big * .10, big * .10, big * .90, big * .90],
                 fill=(*colour, 70))
    draw.ellipse([big * .26, big * .26, big * .74, big * .74],
                 fill=(*colour, 255))
    return image


def _columns(left: int, right: int):
    """Two columns of the graph, side by side with even gaps, so any two of
    these emoji line up."""
    big = SIZE * SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    half, floor = big / 2, big * .97
    for index, level in enumerate((left, right)):
        height = big * (.10 + .19 * level)
        x = half * index + half * .08
        draw.rounded_rectangle(
            [x, floor - height, x + half * .84, floor], radius=big * .07
            if level else big * .05,
            fill=(*COLOURS["g"], 255) if level else TRACK)
    return image


def _png(image) -> bytes:
    buffer = io.BytesIO()
    image.resize((SIZE, SIZE), Image.LANCZOS).save(buffer, "PNG")
    return buffer.getvalue()


def chart_names() -> Dict[str, tuple]:
    """The graph's emoji: name -> how to draw it."""
    steps = range(CHART_LEVELS + 1)
    return {f"{PREFIX}c{a}{b}": (_columns, a, b) for a in steps for b in steps}


def names() -> Dict[str, tuple]:
    """The emoji for bars and icons: name -> how to draw it."""
    wanted: Dict[str, tuple] = {}
    wanted[f"{PREFIX}x0"] = (_tile, None, 0)
    for key, colour in COLOURS.items():
        for fill in (1, 2):
            wanted[f"{PREFIX}{key}{fill}"] = (_tile, colour, fill)
    for key in ("g", "a"):
        wanted[f"{PREFIX}{key}play"] = (_play, COLOURS[key])
        wanted[f"{PREFIX}{key}hold"] = (_pause, COLOURS[key])
    wanted[f"{PREFIX}_on"] = (_dot, COLOURS["g"])
    wanted[f"{PREFIX}_off"] = (_dot, OFFLINE)
    return wanted


class BotEmoji:
    """Knows the bot's emoji once Discord has them. `ready` is False until
    all of them are there: half a bar is worse than a plain one. The graph's
    are counted apart (`charts`), so an update that adds them doesn't take
    the bars away until they are uploaded."""

    def __init__(self) -> None:
        self._tags: Dict[str, str] = {}
        self.ready = False
        self.charts = False

    def tag(self, name: str) -> str:
        """`name` without the prefix -> "<:name:id>", or "" if not ready."""
        return self._tags.get(PREFIX + name, "") if self.ready else ""

    def bar(self, percent: Any, colour: str, tiles: int) -> str:
        """A bar of `tiles` tiles, or "" if not ready."""
        if not self.ready or tiles < 2:
            return ""
        full, half = divmod(filled(percent, tiles * 2), 2)
        return (self.tag(f"{colour}2") * full + self.tag(f"{colour}1") * half
                + self.tag("x0") * (tiles - full - half))

    def chart(self, heights: List[int]) -> str:
        """A graph with one column per height (0 to CHART_LEVELS, an even
        number of them), or "" if not ready."""
        if not self.charts:
            return ""
        return "".join(self._tags.get(f"{PREFIX}c{a}{b}", "")
                       for a, b in zip(heights[::2], heights[1::2]))

    async def sync(self, client: discord.Client) -> None:
        """Read the bot's emoji, and upload the ones it lacks. Never raises;
        meant to run once, in the background."""
        if not AVAILABLE:
            logger.info("Pillow isn't installed -- drawing bars with "
                        "ordinary characters")
            return
        for attempt in range(RETRIES):
            if attempt:
                await asyncio.sleep(RETRY_AFTER)
            try:
                if await self._sync_once(client):
                    return
            except asyncio.CancelledError:
                raise
            except (discord.HTTPException, discord.DiscordException,
                    asyncio.TimeoutError, OSError) as exc:
                logger.warning("Could not set up the bot's emoji (%s) -- "
                               "drawing with ordinary characters%s", exc,
                               "" if attempt + 1 == RETRIES
                               else ", trying again later")

    async def _sync_once(self, client: discord.Client) -> bool:
        icons, charts = names(), chart_names()
        wanted = {**icons, **charts}
        have = {e.name: str(e) for e in await client.fetch_application_emojis()
                if e.name in wanted}
        missing = [name for name in wanted if name not in have]
        if missing:
            logger.info("Uploading %d emoji for the bot's bars, icons and "
                        "graph (this happens once)", len(missing))
        self._note(have, icons, charts)
        for index, name in enumerate(missing):
            if index:
                await asyncio.sleep(UPLOAD_GAP)
            draw, *how = wanted[name]
            image = await asyncio.to_thread(lambda: _png(draw(*how)))
            made = await client.create_application_emoji(name=name,
                                                         image=image)
            have[name] = str(made)
            self._note(have, icons, charts)
        logger.info("The bot's emoji are ready (%d, %d new)", len(have),
                    len(missing))
        return True

    def _note(self, have, icons, charts) -> None:
        self._tags = have
        self.ready = all(name in have for name in icons)
        self.charts = all(name in have for name in charts)


def filled(percent: Any, steps: int) -> int:
    """How many of `steps` a percentage fills: none only at 0 and all only
    at 100, so a bar never looks finished, or unstarted, when it isn't."""
    try:
        value = max(0.0, min(100.0, float(percent)))
    except (TypeError, ValueError):
        value = 0.0
    if value != value or value <= 0:
        return 0
    if value >= 100:
        return steps
    return max(1, min(steps - 1, int(value / 100 * steps)))
