# Changelog

## 1.3.1

A cleaner dashboard. Everything it showed is still there.

- **A graph of the last 24 hours**: how many streams ran at once, and the peak.
  Tautulli's history fills it in; without Tautulli it fills up over the first
  day.
- **One icon per stream**: green for direct play, amber for transcoding, two
  bars while paused.
- **The latest addition's artwork** at the bottom, with its name above it. Like
  the posters, it's loaded by its address and never uploaded.
- **Episodes of one show share a line** under Completed Downloads, so the list
  reaches further back.
- **A bar only for downloads that are moving.** Waiting and paused ones get a
  line each. Queued SABnzbd jobs now show their time left.
- Numbers are on lines instead of in columns, which phones stacked into a long
  list.
- The status dot is the bot's own, to match the other icons. The coloured line
  at the bottom is gone; it was the last picture the dashboard attached.
- To hide the graph, set `panels.graph` to `false`; for the latest addition,
  `recent_downloads.artwork`.

The bot uploads 25 more emoji for the graph, once, in the first two minutes.
`"look": "classic"` is unchanged.

## 1.3.0

A new look.

- **Coloured progress bars** and one matching set of icons, drawn with the
  bot's own emoji. It uploads those once, in the first minute after the update;
  until then the bars are plain. Nothing is ever attached
  to a message, and messages are edited no more often than they were.
- **Compact stream cards**: title, who's watching, bar, time, and how it's
  playing.
- **The dashboard** shows its numbers without boxes.
- **Every card is the same width**, whatever its artwork, or without any, and
  made to fit phones as well as desktops.
- Prefer plain bars? Set `"bars": "text"` in `data/config.json`.
- **Prefer the old look?** Set `"look": "classic"` in `data/config.json`. It
  applies on the next refresh, with all its options as you left them.

Posters.

- A title whose ID in Plex has been removed from TMDB is now looked up by its
  name, instead of having no poster.
- Titles Plex tells apart by country, like "Title (US)", are found too.
- Two films of the same name no longer show each other's poster.
- A title with no poster anywhere gets a placeholder
  (`stream_cards.placeholder_url`; `""` for none).

Also: names from players, users and libraries are always shown as plain text on
one line.

## 1.2.2

- **Report a problem covers music** (with Seerr AI's music on): the panel's
  button and `/issue` find albums and artists on Plex too. Seerr files music
  issues on the artist, so the album is named in the report.
- **`/issue` takes a typed title.** Pick from the list as before, or press
  Enter and it searches.
- **Finished downloads are no longer logged as cancelled.** Small, fast ones
  could finish between two checks, or show no time left at the very end.
- **New installs get a webhook secret** in `data/config.json`. Existing ones
  keep working as they are; SETUP.md says how to add one.
- `/issue` is for members of the bot's server, like the other commands.
- Services that redirect to another port on the same host need their real
  address in `.env`. The error in the log says where they point.
- Updated python-socketio and python-dotenv.

## 1.2.1

- Music stream cards are the same width as film and series cards. Album
  covers are square, which Discord shows wider than a poster, so music cards
  now draw their progress bar that much shorter.

## 1.2.0

Music.

- **Stream cards** show the album under the track, the album's cover rather
  than the artist's photo, and the audio format ("Direct play · FLAC"). With
  `artwork: "remote"`, music now has covers too, from the Cover Art Archive.
- **Requesting music** (with Seerr AI's music on): the request panel finds
  albums and artists. Album cards have a Request button; artist cards list
  their albums to pick from.
- **Now on Plex** posts albums when they land, with the cover, a Listen on Plex
  button and who asked for it.
- **The assistant** can search music, show album and artist cards, and knows
  about music requests, recently added albums and what's playing.

Plain Seerr is unchanged: without Seerr AI's music, none of this shows up.

## 1.1.4

Fixes from a security review. One thing to know after updating:

- **People who linked themselves through their Seerr profile confirm it
  once.** The next time they request, report an issue or ask the AI, the bot
  asks "Is the Seerr account … yours?" with **Yes, that's me** / **Not me**.
  Only they can answer. Links made with `/link`, approved by an admin, or set
  in `config.json` don't change. Confirmations are kept in
  `data/seerr_confirmed.json`.

**Changed**

- Unlinking someone (with `/unlink`, or by editing `discord_links` in
  `config.json`) takes effect right away.
- When Discord can't confirm that someone writing to the assistant from a DM
  or another server is in your server, the message is ignored instead of
  answered. They can just ask again.
- Assistant and Seerr AI answers never contain links.
- Names shown on stream cards, and titles in the assistant's "Also" line,
  are always shown exactly as written.
- Each log entry stays on one line, and the logs leave out more of what
  Discord sends.
- The dashboard's page buttons only ever change the current dashboard.

## 1.1.3

**Fixed**

- **Missing posters on stream cards.** Two cases, both with
  `"artwork": "remote"`:
  - Something imported moments before someone started watching it had no
    poster for hours. The bot works from a copy of Radarr's and Sonarr's
    lists that it refreshes every few hours. It now re-reads them the first
    time a title isn't found.
  - A title Radarr and Sonarr don't have at all (a Plex-only show, or a cut
    like "The Office: Superfan Episodes") now gets its poster from Seerr.

## 1.1.2

A sturdiness release: a security review and a bug hunt, with lots of small
fixes. Nothing new to set up.

**Fixed**

- **Download names aren't cut short anymore.** "The Middle" showed as "The
  Mid" and "Godless" as "Go", because a tag like `DL` was matched inside words.
  Tags now only count as whole words after the year or episode number.
- **A client that's down says so.** Downloading shows "Can't reach qBittorrent"
  instead of "Queue is empty", the assistant doesn't claim nothing is
  downloading, and your other clients keep being tracked in the meantime.
- **Pressing Request twice quickly** files one request, not two.
- **"Now on Plex" posts aren't lost** when Discord or Seerr has a bad few
  minutes. The bot keeps trying until the post goes through.
- **Fast downloads show up in Completed Downloads** when it goes by your
  download clients (no Radarr/Sonarr). One that went from half-way to done
  between two refreshes used to count as cancelled.
- **No more frozen leftovers.** Move the dashboard or the stream cards to
  another channel, or turn the separate Completed Downloads message off, and
  the old message is taken down instead of sitting there with its buttons
  still live.
- **Stream cards in their own channel can't hold up the dashboard.** Discord
  limits edits per channel, and the bot now keeps track of each channel
  separately, so a busy cards channel no longer makes the dashboard skip a
  refresh.
- **The dashboard's images stop flickering** after a day of uptime.
- **Stream cards sharing the dashboard's channel** no longer delete the
  dashboard on restart.
- **Popup forms stay open for an hour**, so a slow reply isn't lost.
- **qBittorrent:** a finished torrent being re-checked stays out of
  Downloading. A wrong password is retried once an hour instead of every
  refresh, so qBittorrent won't ban the address Sonarr and Radarr use too.
- **Deluge:** a torrent with an error no longer shows 100%, and the bot
  reconnects by itself when Deluge's daemon restarts.
- **NZBGet:** a job you paused no longer shows 100%.
- **SABnzbd:** Force-priority jobs that keep going in a paused queue show as
  downloading.
- Magnets still fetching their file list no longer show "0.00 MB",
  `DOWNLOAD_VERIFY_SSL` also takes `0`, `no` and `off`, and an address without
  `http://` works.

**Security**

- **The webhook port can't be used to knock the bot offline.** Quiet
  connections are now closed after a few seconds. Before, anyone on your
  network could hold enough open to cut the bot off from Discord.
- **Passwords and API keys never follow a redirect to another server.** If a
  download client, Seerr, Radarr/Sonarr or the AI service points somewhere
  else, the bot stops and logs where.
- **Oversized replies are refused**, so a misbehaving service can't run the
  bot out of memory.
- **Download names show as plain text.** Anyone can name a torrent, so a name
  can't turn into a link or formatting on the dashboard, and the assistant
  treats names as data.
- **Members only, everywhere.** `/recap`, search-as-you-type, the request
  panel and link requests now check that the person is in your server, like
  the assistant already did.
- **Logs:** secrets are blanked in every log line, including from the
  libraries the bot uses, and in more forms (URL-encoded, basic auth).
- **Run the bot as a regular user** by setting `PUID` and `PGID` in `.env`
  (see SETUP). Leave them blank and it runs as root like before.

Rebuild (or pull the new image) and you're done.

## 1.1.1

A small one that makes the "Now on Plex" posts look a lot better. 🍿

- **Posters are tall now.** They used to be cropped to a small square, so you'd
  often see a face or a corner instead of the art. Now the whole poster shows,
  the way it was meant to look.

Everything else in the post is the same: the title, the summary, who asked for
it, and the **Watch on Plex** and **Open in Seerr** buttons.

**Security updates**

- **aiohttp 3.14.5**, which fixes the advisories published for 3.14.3. The one
  that matters most here is the Tautulli webhook listener, which a malicious
  client on your network could tie up or slow down.
- **Pillow 13.0.0**, which fixes its advisories for opening untrusted image
  files. PlexMonitor only draws its own progress bars and never opens outside
  images, so it wasn't really exposed, but there's no reason to stay behind.

Nothing to change on your side: rebuild (or pull the new image) and you're
done.

## 1.1.0

Bring your own download client! 🎉 PlexMonitor now works with every one Seerr
AI supports: **SABnzbd**, **NZBGet**, **qBittorrent**, **Transmission**,
**Deluge** and **rTorrent**. Run one, or mix and match.

**What's new**

- **One Downloading panel for everything.** All your clients show up
  together, with what's actually moving at the top and the total speed.
- **It tells you why something's stuck.** Paused, queued, checking, waiting on
  peers, or unpacking: no more guessing why a download sits at 40%.
- **Completed Downloads covers every client**, not just SABnzbd.
- **Ask the assistant "is Dune still downloading?"** and get a real answer:
  how far along it is and how long is left. (If you use Seerr AI, its own AI
  answers as before.)

**Setting it up**

Add your client's address and login to `.env`. `.env.example` has a short
section for each one. If a client also handles downloads that aren't for
Plex, set `DOWNLOAD_CATEGORIES` to the categories Radarr and Sonarr use.

**Upgrading**

Nothing to change: your SABnzbd setup keeps working as it is. The `sabnzbd`
section of `data/config.json` is now called `downloads`, and the old name
still works. If you update by copying files over the old ones, you can delete
`cogs/sabnzbd.py`. The bot ignores it either way.

## 1.0.0

The first public release. 🎉

PlexMonitor keeps your Discord server up to date on your Plex server: a live
status dashboard, a card for everyone who's watching, and real uptime numbers.
It also lets friends request movies and shows through Seerr and ask an AI
assistant what to watch next, without leaving Discord.

- A live dashboard with streams, bandwidth, library counts, uptime, downloads
  and reliability, refreshed within seconds when someone presses play.
- Stream cards with posters and progress, under the dashboard or in a channel of
  their own.
- A pinned request panel. Type a title, see whether it's already on Plex, and
  request it, or just the seasons you want, in one tap.
- "Now on Plex" posts when requests become available, naming who asked without
  pinging them.
- A private AI assistant. Seerr AI's own AI is used when you have it, otherwise
  Claude, OpenAI or a local model.
- **Report a problem** (or `/issue`) for anything on Plex that won't play or is
  missing episodes, and `/recap` for a spoiler-free "previously on" (with
  Seerr AI).

See the [README](https://github.com/corruptmods/plexmonitor#readme) to get started.
