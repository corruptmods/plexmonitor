"""The bot's own emoji: the pieces of its progress bars, and its icons.

Discord lets a bot own emoji (an "application emoji"), usable anywhere it
posts, with nothing to upload to a server. The modern look draws with them,
so a smooth, coloured progress bar is plain text in the message: moving it
costs no more than changing a number, and no picture is ever attached.

They are uploaded once, the first time the bot runs with them, slowly and in
the background; after that every start only reads the list. Until they are
all there (or if Discord refuses them) callers get "" and draw with ordinary
characters instead.

A bar is a row of square tiles that join up. Each tile shows an empty, half
or full stretch of it, and knows whether it is an end:

  p<colour><place><fill>   place l/m/r; fill 1 (half), 2 (full, the bar's tip
                           is here), 3 (full, the bar goes on)
  px<place>0               empty (the same for every colour)

Names are short because Discord counts the whole <:name:id> tag towards the
6000 characters a message may hold. Changing how one looks needs a new
PREFIX, or the ones already uploaded would be kept.
"""

from __future__ import annotations

import asyncio
import io
import logging
from typing import Any, Dict, Optional, Tuple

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
# Between two uploads. There are about thirty, once, and nothing waits for
# them, so there is no reason to hurry Discord.
UPLOAD_GAP = 2.0
RETRY_AFTER = 1800.0
RETRIES = 5


def _tile(colour: Optional[Tuple[int, int, int]], place: str, fill: int):
    big = SIZE * SCALE
    height = round(big * BAR)
    top = (big - height) // 2
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    # Shapes run past the tile's edge where the bar goes on, so neighbours
    # meet without a gap.
    left = 0 if place == "l" else -big
    right = big if place == "r" else big * 2

    def pill(x0: int, x1: int, ink) -> None:
        # On its own layer: drawing straight onto the picture would replace
        # what is under a see-through colour rather than cover it.
        layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle(
            [x0, top, x1 - 1, top + height - 1], radius=height // 2, fill=ink)
        image.alpha_composite(layer)
    pill(left, right, TRACK)
    if colour and fill:
        end = {1: big // 2, 2: big, 3: big * 2}[fill]
        pill(left, min(end, right), (*colour, 255))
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


def _png(image) -> bytes:
    buffer = io.BytesIO()
    image.resize((SIZE, SIZE), Image.LANCZOS).save(buffer, "PNG")
    return buffer.getvalue()


def names() -> Dict[str, tuple]:
    """Every emoji the bot needs: name -> how to draw it."""
    wanted: Dict[str, tuple] = {}
    for place in "lmr":
        wanted[f"{PREFIX}x{place}0"] = (_tile, None, place, 0)
        for key, colour in COLOURS.items():
            # The last tile has nothing after it to go on to.
            for fill in ((1, 2) if place == "r" else (1, 2, 3)):
                wanted[f"{PREFIX}{key}{place}{fill}"] = (
                    _tile, colour, place, fill)
    for key in ("g", "a"):
        wanted[f"{PREFIX}{key}play"] = (_play, COLOURS[key])
        wanted[f"{PREFIX}{key}hold"] = (_pause, COLOURS[key])
    wanted[f"{PREFIX}_on"] = (_dot, COLOURS["g"])
    wanted[f"{PREFIX}_off"] = (_dot, OFFLINE)
    return wanted


class BotEmoji:
    """Knows the bot's emoji once Discord has them. `ready` is False until
    all of them are there: half a bar is worse than a plain one."""

    def __init__(self) -> None:
        self._tags: Dict[str, str] = {}
        self.ready = False

    def tag(self, name: str) -> str:
        """`name` without the prefix -> "<:name:id>", or "" if not ready."""
        return self._tags.get(PREFIX + name, "") if self.ready else ""

    def bar(self, percent: Any, colour: str, tiles: int) -> str:
        """A bar of `tiles` tiles, or "" if not ready."""
        if not self.ready or tiles < 2:
            return ""
        halves = filled(percent, tiles * 2)
        out = []
        for index in range(tiles):
            place = "l" if index == 0 else "r" if index == tiles - 1 else "m"
            left = halves - index * 2
            if left <= 0:
                out.append(self.tag(f"x{place}0"))
            else:
                fill = min(left, 2 if place == "r" else 3)
                out.append(self.tag(f"{colour}{place}{fill}"))
        return "".join(out)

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
        wanted = names()
        have = {e.name: str(e) for e in await client.fetch_application_emojis()
                if e.name in wanted}
        missing = [name for name in wanted if name not in have]
        if missing:
            logger.info("Uploading %d emoji for the bot's bars and icons "
                        "(this happens once)", len(missing))
        for index, name in enumerate(missing):
            if index:
                await asyncio.sleep(UPLOAD_GAP)
            draw, *how = wanted[name]
            image = await asyncio.to_thread(lambda: _png(draw(*how)))
            made = await client.create_application_emoji(name=name,
                                                         image=image)
            have[name] = str(made)
        self._tags = have
        self.ready = True
        logger.info("The bot's emoji are ready (%d, %d new)", len(have),
                    len(missing))
        return True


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
