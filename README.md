# Xbox Game Pass for Home Assistant

Know when games join or leave Game Pass, on console, on PC and in EA Play, and get a notification on
the devices you choose. A ready-made dashboard shows the new games of the last weeks with their cover
art, what is coming, what is leaving, recommendations by genre and rating, and, if you use the Xbox
integration of Home Assistant, your own Xbox.

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DarthSonic&repository=ha-game-pass&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Open your Home Assistant instance and start setting up Xbox Game Pass.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass)
[![Open your Home Assistant instance and import the notification blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_news.yaml)

![The dashboard's Coming & going view: games coming to Game Pass with their dates and Day One marks, and games leaving with the days left](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/dashboard.jpg)

> [!TIP]
> **Free and open source.** If the integration tells you in time what comes to Game Pass and what
> leaves, you can support its development, on GitHub or, without an account, on Ko-fi:
>
> [![Sponsor on GitHub](https://img.shields.io/badge/Sponsor%20on%20GitHub-ea4aaa?style=for-the-badge&logo=githubsponsors&logoColor=white)](https://github.com/sponsors/DarthSonic) [![Support on Ko-fi](https://img.shields.io/badge/Support%20on%20Ko--fi-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/darthsonic)

- **No account, no API key.** The integration reads the public Game Pass catalog that xbox.com and the
  Xbox apps use, for your store region and language.
- **Per platform and combined.** Console, PC and EA Play each get a device; a fourth one combines them
  without duplicates.
- **Notifications anywhere.** A blueprint sends news to phones (with cover image and store link),
  notify entities, TVs, Alexa and other notify actions, text-to-speech, a persistent notification, or
  your own actions.
- **Dashboard included.** Pick *Xbox Game Pass* when you add a dashboard. It fits screens from phones to
  TVs, and you can take control and change everything. A click on a game shows its screenshots,
  trailer and description.
- **Reminders for single games.** In the details of an announced game, choose a platform and get one
  message when the game arrives there.

Requires Home Assistant 2026.11 or later.

<!-- ha-marketplace:exclude-start -->
## Installation

**Marketplace:** use the first button above, or open *Settings → Marketplace* and add
`https://github.com/DarthSonic/ha-game-pass` as a custom repository of the type *Integration*. The
Marketplace asks you to connect a GitHub account first. Then install *Xbox Game Pass* and restart
Home Assistant. Once the repository is in the Marketplace catalog, searching for it is enough.

**Manual:** copy `custom_components/xbox_game_pass` into the `custom_components` folder of your
configuration and restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Setup

*Settings → Devices & services → Add integration → Xbox Game Pass.*

| Field | Default | What it does |
|---|---|---|
| Store region | your Home Assistant country | Two-letter code like `US`, `GB`, `DE`. The catalog, prices and dates depend on it. |
| Language | your Home Assistant language | Like `en-US` or `de-DE`. Titles, genres and store links use it. |

You can add the integration once per region and language.

### Options

*Settings → Devices & services → Xbox Game Pass → Configure.*

| Option | Default | What it does |
|---|---|---|
| Platforms | console, PC, EA Play | Which catalogs are read. Each one gets a device. |
| New games of the last weeks | 4 | How far back the *New games* sensors look. Microsoft lists about eight weeks. |
| Include add-ons and season passes | off | Microsoft's "recently added" lists also contain add-ons. They are left out by default. |
| Check every | 6 h | Time between two checks. One more check runs shortly after a known arrival or departure time, so news is never more than minutes late on those days. |
| Load details of the whole catalog | on | Needed for recommendations and the genre list over the whole catalog. Loaded once a day in the background. |

## What you get

Each platform device (*Game Pass Console*, *PC Game Pass*, *EA Play*, *Game Pass Overall*) has:

| Entity | State | Attributes |
|---|---|---|
| New games | number of games added in the window | `games`, `window_weeks` |
| Coming soon | number of announced games | `games` (with `date`, `date_tba`, `day_one`) |
| Leaving soon | number of games about to leave | `games` (with `exit`, `days_left`) |
| Next arrival | time of the next announced game | `title`, `image`, `url`, `days_left` |
| Next departure | time the next game leaves | `title`, `image`, `url`, `days_left` |
| Most popular (console and PC) | title of the top game | `games` |
| Catalog size | number of games in the catalog | |
| Value of new games | sum of the store prices of the new games | |
| Schedule (calendar) | arrivals and departures as all-day events | |
| News (event) | fires `added`, `announced`, `leaving` or `reminder` | `games`, `titles`, `count`, `platform`, for reminders `reminder_platform` |

The *Game Pass Overall* device also has the *Recommendations* sensor and three filters for it: *Genre
filter*, *Platform filter* and *Minimum rating*, and the *Reminders* sensor: the number of
[reminders](#reminders) (one per game and platform), with the games in `games` (each with
`reminders`, the platforms, and `not_coming` once a game is no longer announced).

Every game in a `games` attribute has `id`, `title`, `image` (cover, 300 px), `hero` (wide picture),
`url` (store page), `date`, `genres`, `rating` (0–5), `rating_count`, `platforms`, `cloud`, `size_gb`,
`price`, `price_formatted`, `release_date`, `ea_play`, `dlc`, `age_rating`, `xbox_title_id` and, in the
combined view, `game_pass` (the platforms it is on). The game lists are not written to the recorder
database, so they do not grow it.

### How "new" is decided

A game is new when Microsoft lists it as *recently added* for the platform and its Game Pass date lies
within the window. Only the date of that platform's pass counts, so a newer date of another pass (such
as Premium) does not make an old game look new. The one exception is an EA Play game without a date of
its own: it came to Game Pass with EA Play and takes the EA Play date. A listed game without any
date counts as new and is shown without one. For EA Play, which has no
*recently added* list, the EA Play date counts. The first check after
setup only learns the lists; from the second check on, every change fires a *News* event. A list that
cannot be read keeps its last content, so a short outage never makes games look new or gone.

## Notifications

Import the blueprint with the third button above, or under *Settings → Automations & scenes →
Blueprints → Import blueprint* with this address:

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_news.yaml
```

Then create an automation from it. Choose the *News* entities of the platforms you want (or the one of
*Game Pass Overall*, not both, or a game on console and PC is reported twice), the kinds of news, and
any mix of targets:

- **Notify entities:** newer integrations offer these.
- **Companion app devices:** with cover image, store link, channel and grouping.
- **Notify actions by name:** for TVs and other services, for example `lg_webos_tv_living_room`.
- **Notify actions that read aloud:** for example `alexa_media_kitchen`, with a short spoken text.
- **Text-to-speech:** a TTS engine and the speakers to use.
- **Persistent notification** in Home Assistant.
- **Your own actions,** with the variables `title`, `message`, `message_short`, `games`, `image`, `url`,
  `platform` and `event_type`.

*Reminders for single games* is on by default; see [Reminders](#reminders). Under *More options* you
can add conditions (for example only when someone is home).

Without the blueprint, trigger on the event entity yourself:

```yaml
triggers:
  - trigger: event.received
    target:
      entity_id: event.game_pass_console_news
    options:
      event_type: [added]
actions:
  - action: notify.notify
    data:
      title: New on Game Pass
      message: "{{ trigger.to_state.attributes.titles | join(', ') }}"
```

## Reminders

Open an announced game in the dashboard and choose the platforms under *Remind me when it arrives*.
A reminder is for one game on one platform: it is sent once, when the game is in that platform's Game
Pass, and is then gone. A game coming to console and PC has a button for each; with both set you get
one message per platform. *My reminders* in the *Coming & going* view lists them, and in the other
lists a bell marks a game with a reminder for a platform the list shows it on.

The reminder goes out through the notification blueprint, to the same targets as the other news, as a
message of its own (*Reminder: now on Game Pass (Console)*). An automation that listens to a platform's
*News* entity and to the one of *Game Pass Overall* sends it once. When no automation would send a
reminder for a platform, the details of the game say so and offer to import the blueprint. If a
reminded game is also new and the automation reports *Added to Game Pass*, both messages arrive.

A game has arrived when Microsoft lists it as recently added for the platform, or in its catalog once
its date has come; a game listed early waits for its date. For EA Play the date decides. A check runs
shortly after a known arrival time, so a reminder is at most minutes late on that day, and a game that
arrived while Home Assistant was off is reported at the first check. Reminders belong to the Home
Assistant installation, not to a person, and are kept over restarts.

**Blueprint from before version 0.2:** automations made from it do not know reminders. Home Assistant
then shows a repair under *Settings → Repairs*. It replaces the blueprint file with the version that
comes with the integration and reloads the automations; their settings stay, and reminders are on. You
can also re-import the blueprint yourself (*Settings → Automations & scenes → Blueprints → ⋮ →
Re-import blueprint*).

Without the blueprint, trigger on `event_type: [reminder]`; `reminder_platform` names the platform.

## Dashboard

*Settings → Dashboards → Add dashboard → Xbox Game Pass* (under *Community dashboards*). The
dashboard finds the entities on its own and has four views:

- **New:** the new games per platform with cover, date, genres, rating and cloud play.
- **Coming & going:** announced games (with *Day One*), your [reminders](#reminders), games about to
  leave with the days left, and a calendar.
- **Discover:** recommendations with genre, platform and rating filters, the most popular games, and
  catalog statistics.
- **My Xbox** (only with the Xbox integration of Home Assistant): online status, what you are playing,
  gamerscore, friends, time in game over the last week, the console, free storage and whether the new
  games fit on it.

**Click a game** (its cover or its title) to open its details: a carousel of screenshots and
trailers (with sound, in current browsers and the Companion apps), the full description,
genres, rating, platforms, size, age rating and store price, and a link to the store page. The details
are fetched when you open a game and kept for a day, so they do not fill the database. Swipe, use the
arrows or the arrow keys to move through the pictures; *Close*, Esc or a click outside closes it. On
phones the details fill the screen.

![The details of a game: trailer, rating, platforms, developer, size, age rating, store price and description](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/details.jpg)

![On a phone: the list of new games, and the details of one game filling the screen](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/phone.jpg)

The views are sections views, so the columns follow the screen: one on a phone, two on a tablet in
portrait, more on monitors and TVs. To change the dashboard, open it, *⋮ → Edit dashboard → Take
control*. Everything except the game lists are cards that come with Home Assistant.

In YAML the dashboard is:

```yaml
strategy:
  type: custom:xbox-game-pass
  # entry_id: <id>     which entry, if you set up several regions
  # my_xbox: false     leave out the My Xbox view
  # max_columns: 4     most columns on wide screens
  # layout: grid       game lists as cover grids instead of lists
```

With `layout: grid` the lists become grids of covers, here the *Discover* view:

![The Discover view as cover grids: recommendations and the most popular games on console and on PC](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/grid.jpg)

### Game list card

The integration brings the card its dashboard uses for the game lists. You can add it to any
dashboard (*Add card → Xbox Game Pass games*):

```yaml
type: custom:xbox-game-pass-games
entity: sensor.game_pass_console_new_games   # any sensor of this integration with "games"
layout: list            # or grid: a grid of covers
limit: 10               # optional: at most this many games
show_platforms: true    # optional: which Game Pass platforms each game is on
title: New on console   # optional
```

The card finds out from the sensor what kind of list it shows (new, coming, leaving, popular,
recommendations, reminders); `kind:` sets it by hand.

**Time played:** a *History stats* helper on the Xbox integration's *In game* sensor counts your hours
per day or week (*Settings → Devices & services → Helpers → Create helper → History stats*).

## Data and privacy

The integration only reads public catalog data from `catalog.gamepass.com`; it sends no personal data
and needs no sign-in. Pictures and trailers in the dashboard load in your browser straight from
Microsoft's image and video servers. The trailer player ([hls.js](https://github.com/video-dev/hls.js))
comes with the integration and loads from your Home Assistant, not from the internet. These endpoints are not documented by Microsoft and can change; when they do, the
entities keep their last data and the logs say what failed.

This project is not affiliated with or endorsed by Microsoft. Xbox and Game Pass are trademarks of
Microsoft. Game titles and images belong to their owners and are shown as the store shows them.

## Deutsch (kurz)

Die Integration meldet neue, angekündigte und auslaufende Spiele im Game Pass für Konsole, PC und
EA Play, je Plattform und zusammen. Der Blueprint schickt die Meldung an Handy, Benachrichtigungs-
Entitäten, TV, Alexa, Sprachausgabe oder eigene Aktionen. Das Dashboard findest du unter
*Einstellungen → Dashboards → Dashboard hinzufügen → Xbox Game Pass*; ein Klick auf ein Spiel zeigt
Screenshots, Trailer und Beschreibung. Bei angekündigten Spielen setzt du dort eine Erinnerung je
Plattform: Sobald das Spiel auf dieser Plattform im Game Pass ist, kommt einmal eine Meldung, an
dieselben Ziele wie die anderen Meldungen. Alle Texte gibt es auf Deutsch, wenn Home Assistant auf
Deutsch eingestellt ist.

## Support

Found a bug or have an idea? [Open an issue](https://github.com/DarthSonic/ha-game-pass/issues) and,
for a bug, attach the diagnostics (*Settings → Devices & services → Xbox Game Pass → ⋮ → Download
diagnostics*).

If the integration is useful to you, you can support its development through
[GitHub Sponsors](https://github.com/sponsors/DarthSonic) or, without a GitHub account, on
[Ko-fi](https://ko-fi.com/darthsonic).

<!-- ha-marketplace:exclude-start -->
## Development

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\run_tests.ps1
```

On Linux run `pytest`. The dashboard tests need Node.js. The tests run against captured catalog
responses in `tests/fixtures`; `python -I scripts/capture_fixtures.py tests/fixtures` captures new ones.
`sideload.ps1` copies the integration and the blueprint to a Home Assistant over SSH for a test before a
release.

## License

[Apache License 2.0](LICENSE). The integration includes hls.js 1.7.5 (Apache License 2.0), see
[frontend/vendor](custom_components/xbox_game_pass/frontend/vendor/README.md).
<!-- ha-marketplace:exclude-end -->
