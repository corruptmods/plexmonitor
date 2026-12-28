# PlexMonitor

A Discord bot for your Plex server. It keeps a live status dashboard in a channel,
shows who's watching what, and lets your friends request movies, shows and music
through Seerr — with an optional AI assistant for "what should I watch?" questions.

<table>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><b>Status dashboard</b></p>
      <img src="docs/images/dashboard.png" alt="The status dashboard: online, an icon for each stream, bandwidth, a graph of the last 24 hours, library counts, downloads with progress bars, recently finished downloads, uptime, and the artwork of the latest addition">
      <p align="center"><b>Request panel</b></p>
      <img src="docs/images/panel.png" alt="The request panel with Request, Ask AI and Report a problem buttons">
    </td>
    <td width="50%" valign="top">
      <p align="center"><b>Stream cards</b></p>
      <img src="docs/images/streams.png" alt="Stream cards: one per stream with its poster or album cover, who is watching and on what, a coloured progress bar, time left, and direct play or transcode">
      <p align="center"><b>"Now on Plex" posts</b></p>
      <img src="docs/images/now-on-plex.png" alt="Now on Plex posts for a show and an album, with artwork, who requested it, and buttons to open it in Plex and Seerr">
    </td>
  </tr>
</table>

<sub>Drawn from the bot's own messages, with made-up titles, names and artwork.</sub>

## Features

- **Live dashboard.** One message that stays up to date: online or offline,
  who's streaming and how much bandwidth it takes, library counts, uptime, and
  reliability over 24 hours, 7 days and 30 days.
- **24-hour graph.** How many streams ran at once over the last day, and when
  it peaked. Tautulli's history fills it in from the first start.
- **Latest addition.** The newest arrival, with its artwork, at the bottom of
  the dashboard.
- **Stream cards.** One card per stream: movies and shows with their poster,
  music with its album cover. Each has a coloured progress bar, who's watching
  and on what, when it ends, and whether it's direct playing or transcoding
  (and why). The cards can sit under the dashboard or in a channel of their own.
- **Made for phones too.** Everything is laid out to read the same on phone,
  desktop and web. Prefer the original, boxed look? It's one setting:
  [`"look": "classic"`](SETUP.md#look).
- **Easy on Discord's limits.** The bars, icons and graph are text and the
  bot's own emoji, and artwork can be loaded by link instead of uploaded
  ([`stream_cards.artwork`](SETUP.md#stream-cards-channel)). The bot edits a
  message only when something on it changed, plus a check-in every few minutes,
  and slows down by itself if Discord asks it to.
- **Instant updates.** With Tautulli's webhook, the dashboard refreshes within
  seconds when someone presses play, pause or stop.
- **Real uptime.** Uptime is tracked across restarts, and the bot can read your
  real outage history from Uptime Kuma 2.x or UptimeRobot.
- **Downloads.** What your download clients are doing (SABnzbd, NZBGet,
  qBittorrent, Transmission, Deluge or rTorrent, as many as you use), and why
  something isn't moving: paused, queued, a torrent with no peers. Plus what
  Radarr and Sonarr just imported, under their proper titles, with a show's
  episodes together on one line.
- **Request panel.** A pinned message with a **Request** button. Type a title
  to see whether it's already on Plex, then request it in one tap: a whole show
  or just the seasons you want. Requests go through Seerr as the person
  asking, so their own permissions, quotas and auto-approval apply. With
  Seerr AI's music turned on, albums and artists can be requested too.
- **"Now on Plex" posts.** When a request becomes available, the bot posts it
  with the poster or album cover, a **Watch on Plex** or **Listen on Plex**
  button, and who asked for it.
- **Report a problem.** A button on the panel (or `/issue`) files a Seerr
  issue for something on Plex that won't play, has bad sound or subtitles, or
  is missing episodes. With Seerr AI, most of these fix themselves, and music
  can be reported too.
- **Private AI assistant.** Ask in plain words ("something like Severance but
  shorter?"). The answer is visible only to the person who asked, and each
  suggestion comes with a Request or Watch on Plex button. The answers come
  from [Seerr AI](https://github.com/corruptmods/seerrai)'s own AI, or from
  Claude, OpenAI or a local model (Ollama, LM Studio) through the bot itself.
  Only members of your server can use it.
- **`/recap`.** A spoiler-free "previously on" up to where you are in a show
  (needs Seerr AI).
- **Bot status.** The bot's status shows the number of active streams, or your
  library sizes when nobody is watching.

Every integration except Discord and Plex is optional. Leave its settings blank
and that feature switches off cleanly.

## Requirements

- Docker with Docker Compose (or a Compose manager like Dockge or Portainer)
- A Discord bot token. [SETUP.md](SETUP.md#1b-creating-the-discord-bot) walks
  through creating one; no privileged intents are needed.
- Plex, with [Tautulli](https://tautulli.com) recommended

Optional:

- [Seerr](https://github.com/seerr-team/seerr) for requests, `/issue` and
  "Now on Plex" posts. [Seerr AI](https://github.com/corruptmods/seerrai)
  isn't required: it only adds its own AI answers, `/recap`, music requests,
  and automatic fixes for reported problems. With plain
  Seerr the assistant uses the bot's own AI model, if you give it one.
- Any of SABnzbd, NZBGet, qBittorrent, Transmission, Deluge or rTorrent,
  plus Radarr and Sonarr, for downloads
- Uptime Kuma 2.x or UptimeRobot for uptime
- A Claude or OpenAI API key, or a local model, for the assistant

## Quick start

```bash
git clone https://github.com/corruptmods/plexmonitor.git
cd plexmonitor
cp .env.example .env
nano .env        # at least DISCORD_TOKEN, CHANNEL_ID, and Tautulli or Plex
docker compose up -d --build
```

The bot posts its dashboard in `CHANNEL_ID` within a minute. Settings live in
`.env` (credentials and channels) and `data/config.json` (everything else,
created on first start and reloaded on the fly). [SETUP.md](SETUP.md) covers
every option.

### Updating

```bash
git pull
docker compose up -d --build
```

Your `.env` and `data/` folder are never touched by an update.

### Prebuilt image

Every release is also published as an image for amd64 and arm64, so you can
skip the build. Put this `compose.yaml` next to your `.env` (copied from
[.env.example](.env.example)):

```yaml
services:
  plex-monitor:
    image: ghcr.io/corruptmods/plexmonitor:latest
    container_name: plex-monitor
    restart: unless-stopped
    stop_signal: SIGINT
    stop_grace_period: 20s
    env_file:
      - .env
    security_opt:
      - no-new-privileges:true
    environment:
      - TZ=${TZ:-Etc/UTC}
    volumes:
      - ./data:/app/data
    ports:
      - "8322:8322"   # Tautulli webhook; see SETUP.md
```

Then `docker compose up -d`. To update: `docker compose pull && docker compose
up -d`. Use a version tag (for example `:1.3.1`) instead of `:latest` to stay
on one release.

## Commands

| Command | Who | What it does |
|---|---|---|
| `/issue` | Members | Report a problem with something on Plex to Seerr |
| `/recap` | Members | Spoiler-free recap of a show up to where you are (Seerr AI) |
| `/link`, `/unlink` | Bot admins | Link someone's Discord account to their Seerr account |
| `/emojis`, `/statusdots` | Everyone | List this server's emoji with the tags to paste into `data/config.json` (only the person who ran it sees the list) |
| `/load`, `/unload`, `/reload`, `/cogs` | Bot admins | Manage the bot's modules without a restart |

Requesting and the assistant are buttons on the request panel, so there is no
request command. "Members" are the people in the server the dashboard
(`CHANNEL_ID`) is in. "Bot admins" are the user IDs in
`DISCORD_AUTHORIZED_USERS`, or the bot's owner when that's empty.

## Credits

PlexMonitor started as a fork of
[nichtlegacy/PlexMonitor](https://github.com/nichtlegacy/PlexMonitor) (MIT) and
has since been largely rewritten: a new dashboard and stream cards, Tautulli as
the main data source, real uptime tracking, Uptime Kuma 2.x and UptimeRobot
support, Radarr and Sonarr history, and the Seerr requests and AI features.

This project isn't affiliated with Plex, Discord, Seerr or Tautulli.

## License

[MIT](LICENSE)
