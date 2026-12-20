# Xbox Game Pass for Home Assistant

Know when games join or leave your Game Pass plan, on console, on PC, in EA Play and in Ubisoft+
Classics, and get a notification on the devices you choose. A ready-made dashboard shows the new games of the last weeks with their cover
art, what is coming, what is leaving, recommendations by genre and rating, and, if you use the Xbox
integration of Home Assistant, your own Xbox.

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DarthSonic&repository=ha-game-pass&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Open your Home Assistant instance and start setting up Xbox Game Pass.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass)
[![Open your Home Assistant instance and import the notification blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_news.yaml)

![The dashboard's Coming & going view: games coming to Game Pass with their dates and Day One marks, the watchlist, and games leaving with the days left, each tagged with the plan it needs](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/dashboard.jpg)

> [!TIP]
> **Free and open source.** If the integration tells you in time what comes to Game Pass and what
> leaves, you can support its development, on GitHub or, without an account, on Ko-fi:
>
> [![Sponsor me on GitHub](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/sponsor-github.svg)](https://github.com/sponsors/DarthSonic) [![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/darthsonic)

- **No account, no API key.** The integration reads the public Game Pass catalog that xbox.com and the
  Xbox apps use, for your store region and language.
- **For your plan.** Ultimate, PC Game Pass, Premium or Essential: sensors, calendar, notifications
  and dashboard show the games of the plan you have. A game's details name every plan it is in.
- **Per platform and combined.** Console, PC, EA Play and Ubisoft+ Classics each get a device; one
  more combines them without duplicates.
- **Cloud filter.** Recommendations and notifications can be limited to games you can stream.
- **Notifications anywhere.** A blueprint sends news to phones (with cover image and store link),
  notify entities, TVs, Alexa and other notify actions, text-to-speech, a persistent notification, or
  your own actions.
- **Dashboard included.** Pick *Xbox Game Pass* when you add a dashboard. It fits screens from phones to
  TVs, and you can take control and change everything. A click on a game shows its screenshots,
  trailer and description.
- **Search.** A page of the dashboard searches the catalog by title, developer or publisher, with
  filters for platform, status, plan, genre, devices, publisher, developer, year, age rating,
  rating, size, price, cloud, Day One and your watchlist, each with several values at once.
- **Ask Assist.** A second blueprint answers *What's new on Game Pass?*, *What's leaving?* or *Is
  Starfield on Game Pass?* in five languages, with the built-in agent of Home Assistant. AI agents get
  tools of their own, and two actions give scripts the lists and a search.
- **In five languages.** English, German, French, Spanish and Italian. Entities, dashboard, calendar
  and watchlist follow the language of your Home Assistant; the blueprint has its own setting for the
  notifications. Corrections to the French, Spanish and Italian texts are welcome in an
  [issue](https://github.com/DarthSonic/ha-game-pass/issues).
- **Watchlist.** Watch games from their details, or let the integration add the Game Pass games
  installed on your Xbox. You hear when a watched game arrives (on the platforms you pick), when
  Microsoft announces that it leaves, and a few days before it goes. The watchlist is a to-do list too.
- **Which plan a game needs.** The lists and the details tag each game with the smallest plan that
  has it, in the plan's colour.
- **Better with the Xbox integration.** Set up the [Xbox integration](#recommended-the-xbox-integration)
  of Home Assistant too, and the watchlist fills itself with the games on your console, and the
  dashboard gets a view of your own Xbox.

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
| Your plan | Game Pass Ultimate | Ultimate, PC Game Pass, Premium or Essential. See [Plans](#plans). |

You can add the integration once per region and language.

### Recommended: the Xbox integration

This integration works on its own, from the public catalog. The
[Xbox integration](https://www.home-assistant.io/integrations/xbox/) that comes with Home Assistant
signs in to your Xbox account and adds what only your account knows. With both set up:

- **The watchlist fills itself.** The Game Pass games installed on your consoles go on the
  [watchlist](#installed-games): you hear when one of them is about to leave, without watching it
  yourself.
- **The dashboard gets *My Xbox*:** online status, what you are playing, gamerscore, friends, time in
  game, and the free storage of the console with whether the new games fit on it.

[![Open your Home Assistant instance and start setting up the Xbox integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox)

Both can be set up in any order; this integration finds the Xbox integration on its own.

### Options

*Settings → Devices & services → Xbox Game Pass → Configure.* The first step asks for your plan, the
second offers the platforms of that plan and the other options.

| Option | Default | What it does |
|---|---|---|
| Your plan | Game Pass Ultimate | Which plan's games are shown and reported. |
| Platforms | all platforms of the plan | Which catalogs are read. Each one gets a device. What you chose stays ticked; platforms a newly chosen plan adds are ticked too. Setups from before 0.3 keep console, PC and EA Play until you save here; with Ultimate, Ubisoft+ Classics is ticked. |
| New games of the last weeks | 4 | How far back the *New games* sensors look. Microsoft lists about eight weeks. |
| Include add-ons and season passes | off | Microsoft's "recently added" lists also contain add-ons. They are left out by default. |
| Check every | 6 h | Time between two checks. One more check runs shortly after a known arrival or departure time, so news is never more than minutes late on those days. |
| Load details of the whole catalog | on | Needed for recommendations, the genre list and the [search page](#search) over the whole catalog. Loaded once a day in the background; with Premium and Essential always, since their leaving games are found there. |
| Tools for AI agents in Assist | on | Lets an AI conversation agent answer Game Pass questions and put games on your watchlist; see [Assist](#assist). The tools go along with every request to the agent and make it a little longer. Switched off, only these tools go: whether an agent sees the watchlist as a to-do list is set by exposing it to Assist. |

Changing the plan or the platforms removes the devices of platforms that are no longer read, with
their entities (and any names you gave them). The first check after a change only learns the new
lists, so it sends no news.

### Plans

| Plan | Platforms | Cloud gaming |
|---|---|---|
| Game Pass Ultimate | console, PC, EA Play, Ubisoft+ Classics | yes |
| PC Game Pass | PC, EA Play | no |
| Game Pass Premium | console, PC | yes |
| Game Pass Essential | console, PC | yes |

For Ultimate and PC Game Pass, Microsoft has lists of its own for new, announced, leaving and popular
games. For Premium and Essential the integration reads the plan's own catalog and new and announced
games; games leave when Microsoft's leaving list says so or when the plan's own exit date is near,
and the popular list is the one of Ultimate, narrowed to the plan. Essential has few announced games;
often its list is empty. Ubisoft+ Classics comes whole only with Ultimate; PC Game Pass and Premium
hold some of its games, which show up in their PC and console lists.

## What you get

Each platform device (*Game Pass Console*, *PC Game Pass*, *EA Play*, *Ubisoft+ Classics*, *Game Pass
Overall*; with Premium and Essential the PC device is *Game Pass PC*) has:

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
| News (event) | fires `added`, `announced`, `leaving`, `reminder` or `watchlist` | `games`, `titles`, `count`, `platform`; for reminders and the watchlist `reminder_platform` (on *Game Pass Overall* `reminder_platforms`), for the watchlist `stage` |

The *Game Pass Overall* device also has the *Recommendations* sensor and its filters: *Genre filter*,
*Platform filter* and, for plans with cloud gaming, the switch *Cloud games only*. The
recommendations are the best games that match, at most 100, each with a weighted rating of at least
4.0. The weighted rating counts how many people gave it, so that five stars from two ratings do not
come before 4.8 from millions: each game's rating is drawn towards the mean of the catalog as if 100
more people had rated it so. Games without a rating are no recommendations. Without a genre the
100 best stand; within a genre usually fewer reach 4.0. The sensor's state counts them, its `games`
attribute holds the first 20; the dashboard pages through the rest. The *Minimum rating* of 0.3 is
gone: in a list that starts with the best it could only cut the end.
And it has the [watchlist](#watchlist):

| Entity | What it is |
|---|---|
| Watchlist (to-do list) | the watched games; tick off, remove, or add one by its title |
| Watched games (sensor) | number of watched games not ticked off; `games` (each with `watch`: `coming`, `available`, `leaving` or `gone`, `reminders`: the platforms with an arrival reminder, `source`: `manual` or `installed`, `completed`, and `days_left` while it leaves) and `plan`, your plan. Before 0.4 it was called *Reminders*; its entity id stays. |
| Watchlist: last call before departure (number) | days before a departure for the last call, 0 to 14, 3 by default; 0 sends none |
| Watchlist: add installed games (switch) | only with a console platform; see [Installed games](#installed-games) |

Every game in a `games` attribute has `id`, `title`, `image` (cover, 300 px), `hero` (wide picture),
`url` (store page), `date`, `genres`, `rating` (0–5), `rating_count`, `platforms`, `cloud` (can be
streamed with your plan), `tiers` (the plans that hold it), `size_gb`, `price`, `price_formatted`,
`release_date`, `ea_play`, `dlc`, `age_rating`, `xbox_title_id` and, in the combined view, `game_pass`
(the platforms it is on). The game lists are not written to the recorder
database, so they do not grow it.

### How "new" is decided

A game is new when Microsoft lists it as *recently added* for the platform and its Game Pass date lies
within the window. Only the date of your plan's pass for that platform counts, so a newer date of
another plan does not make an old game look new. The one exception, with Ultimate and PC Game Pass, is
an EA Play game without a date of its own: it came to Game Pass with EA Play and takes the EA Play
date. A listed game without any date counts as new and is shown without one. For EA Play and Ubisoft+
Classics, which have no *recently added* list, their own date counts. The first check after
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
  `platform`, `event_type` and `stage`.

*Reminders for single games* and *Departures of watched games* are on by default; see
[Watchlist](#watchlist). *Only games you can stream* leaves out games that have to be installed
(messages of the watchlist are always sent; PC Game Pass has no cloud gaming). Under *More options*
you can add conditions (for example only when someone is home). *Language* sets the language of the
messages: English, Deutsch, Français, Español or Italiano.
A blueprint imported before 0.3 still works; re-import it to get the cloud option and the Ubisoft+
Classics name in the title. A blueprint imported before 0.5 offers only English and German; re-import
it for the other languages.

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

## Watchlist

Open a game in the dashboard and press *Watch*. The watchlist is in the *Coming & going* view and, as
the to-do list *Watchlist*, wherever Home Assistant shows to-do lists: tick a game off when you are
done with it (it stays on the list and sends nothing more), remove it, or add a game by typing its
title; it is looked up in the catalogs of your platforms. In the other lists a bookmark 🔖 marks a
watched game, a bell 🔔 one with an arrival reminder.

A watched game sends:

- **When it arrives,** for the platforms you pick under *Remind me when it arrives* (announced games
  only): one message per platform, once, when the game is in that platform's Game Pass
  (*Reminder: now on Game Pass (Console)*). Picking a platform puts the game on the watchlist; after
  the message it stays there.
- **When Microsoft announces that it leaves:** *Watchlist: leaving Game Pass*, with the date.
- **A last call** shortly before it leaves: *Watchlist: last days on Game Pass*, with the days left.
  How many days before is set on the number *Watchlist: last call before departure* of the *Game Pass
  Overall* device (3 by default, 0 for none). A departure announced inside these days gets only the
  last call. If Microsoft moves the date, you hear of it again.

A game you watch while the dashboard already shows its departure gets no announcement, only the last
call, and none if you watch it inside the last days. For games added from your console, a known
departure counts as new.

The messages go out through the notification blueprint, to the same targets as the other news. An
automation that listens to a platform's *News* entity and to the one of *Game Pass Overall* sends each
message once; with the entity of *Game Pass Overall* alone, a game leaving console and PC gets one
message for both. When no automation would send them, the details of the game say so and offer to
import the blueprint. A watched game that is also in the general news (*Added to Game Pass*, *Leaving
soon*) gets both messages.

A game has arrived when Microsoft lists it as recently added for the platform, or in its catalog once
its date has come; a game listed early waits for its date. For EA Play the date decides. A check runs
shortly after a known arrival or departure time, so a message is at most minutes late on that day,
and what happened while Home Assistant was off is reported at the first check. The watchlist belongs to
the Home Assistant installation, not to a person, and is kept over restarts. Reminders set with 0.2
or 0.3 are on the watchlist after the update.

### Installed games

With the [Xbox integration](https://www.home-assistant.io/integrations/xbox/) of Home Assistant set up
and a console platform chosen, the switch *Watchlist: add installed games* (on the device *Game Pass
Overall*, under *Configuration*) is on from the start. Every 15 minutes the integration asks the Xbox
integration which games are installed on your consoles (this works while a console is off) and puts
those that are in your Game Pass console catalogs (console, EA Play, Ubisoft+ Classics) on the
watchlist: games you can play now, about to leave, or announced (those get the arrival reminder for
the console). A game that is already announced to leave when it is added gets its message right away,
since you have not seen it in the dashboard. An uninstalled game leaves the list again unless you
watched it yourself; a game you take off the list stays off while it is installed. When a console does
not answer, nothing is taken off. Turning the switch off takes the added games off the list, and it
stays off. Without the Xbox integration the switch finds no console and does nothing.

**Blueprint from before version 0.4:** automations made from it send no watchlist messages (from before
0.2, no reminders either). Home Assistant then shows a repair under *Settings → Repairs*. It replaces
the blueprint file with the version that comes with the integration and reloads the automations; their
settings stay, and reminders and watchlist messages are on. You can also re-import the blueprint
yourself (*Settings → Automations & scenes → Blueprints → ⋮ → Re-import blueprint*).

Without the blueprint, trigger on `event_type: [reminder, watchlist]`. `reminder_platform` names the
platform; on the entity of *Game Pass Overall*, `reminder_platforms` lists them and
`platform_entities` maps each to the news entity of its platform. For the watchlist, `stage` is
`announced` or `final` (the last call).

## Dashboard

*Settings → Dashboards → Add dashboard → Xbox Game Pass* (under *Community dashboards*). The
dashboard finds the entities on its own and has five views:

- **New:** the new games per platform with cover, date, genres, rating and cloud play. A platform
  without new games comes last.
- **Coming & going:** announced games (with *Day One*), your [watchlist](#watchlist), and games about
  to leave with the days left, in three columns of equal width. The *Schedule* calendar entities stay
  for a calendar card or the calendar of Home Assistant.
- **Discover:** a bar over the whole width with genre, platform and cloud filters, and below it
  the recommendations they choose, as wide and in columns, 20 a page with buttons at the top and
  bottom right to page through all that match. Below them the most popular games on console and on
  PC and the catalog statistics, in three columns of equal width.
- **My Xbox** (only with the Xbox integration of Home Assistant): online status, what you are playing,
  gamerscore, friends, time in game over the last week, the console, free storage and whether the new
  games fit on it.
- **Search:** the whole catalog with text and filters, see [Search](#search). Without the Xbox
  integration it is the fourth view.

**Click a game** (its cover or its title) to open its details: a carousel of screenshots and
trailers (with sound, in current browsers and the Companion apps), the full description,
genres, rating, platforms, the plans that hold the game, size, age rating and store price, a link
to the store page, and the buttons *Watch* and *Remind me when it arrives*. The details
are fetched when you open a game and kept for a day, so they do not fill the database. Swipe, use the
arrows or the arrow keys to move through the pictures; *Close*, Esc or a click outside closes it. On
phones the details fill the screen.

The lists and the details tag each game with the smallest plan that has it: *Essential & up*,
*Premium & up*, *PC Game Pass & up*, *Ultimate / PC Game Pass* (on console with Ultimate, on PC with
PC Game Pass) or *Ultimate only*. With Essential the lists leave the tag out, since all their games are
in it. The tags have the colours of the plans on xbox.com, cloud games get a sky-blue *Cloud* tag, and
the rating shows as stars. In the lists the rating and the platforms have a line of their own under
the date and the genres, and the tags one more; in the details genres, plans and platforms are tags
as well. Console, PC and cloud carry their icon. PC Game Pass counts only for games that run on PC:
Microsoft also gives its pass to some games the store has for consoles only. A trailer starts with a
tap on its play button and loads only then.

A theme can change the colours with these variables: `xgp-essential-color`, `xgp-premium-color`,
`xgp-pc-game-pass-color`, `xgp-ultimate-color`, `xgp-cloud-color` and `xgp-star-color`. In the lists
the tags are a little darker than in the details, so they stand back; `xgp-tag-brightness` sets how
much (default `0.8`, `1` for full colour).

![The details of a game: trailer and screenshots, the Watch button and arrival reminders per platform, rating, platforms, plans, developer, size, age rating and description](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/details.jpg)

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
  # max_columns: 4     most columns on wide screens (Coming & going and Discover: three at most)
  # layout: grid       game lists as cover grids instead of lists
  # sponsor: false     leave out the footer with the links to support the project
  # search: false      leave out the Search view
```

Each view ends in a footer across its whole width with two links to support the project, on GitHub
Sponsors and on Ko-fi. The buttons are drawn by the dashboard itself, so it loads nothing from other
sites; `sponsor: false` leaves the footer out.

With `layout: grid` the lists become grids of covers, here the *Discover* view:

![The Discover view as cover grids: the recommendations across the whole width, 20 a page with buttons to page on, and below them the most popular games on console and on PC](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/grid.jpg)

### Game list card

The integration brings the card its dashboard uses for the game lists. You can add it to any
dashboard (*Add card → Xbox Game Pass games*):

```yaml
type: custom:xbox-game-pass-games
entity: sensor.game_pass_console_new_games   # any sensor of this integration with "games"
layout: list            # or grid: a grid of covers
limit: 10               # optional: at most this many games
page_size: 20           # optional: this many a page, with buttons to page through the rest
show_platforms: true    # optional: which Game Pass platforms each game is on
title: New on console   # optional
```

The card finds out from the sensor what kind of list it shows (new, coming, leaving, popular,
recommendations, or `reminders` for the watchlist); `kind:` sets it by hand. A card at least
640 px wide puts the list in columns, as many as fit. With `page_size`, the card shows that many
games at a time and pages through the rest; for the recommendations it asks Home Assistant for
each further page, for the filters as they are set.

### Search

The *Search* view finds games in the catalogs of your platforms: by words of the title, the developer
or the publisher, and with filters. Titles that are the text or start with it come first, then those
with all the words in the title, then the others; within each, the order is the title, the rating, the
newest on Game Pass, or the release date, as you choose.

![The Search view: a search box and the sort order, the chosen filters Shooter and Cloud as chips, the filters with the number of games each value would show, and the games that fit, sorted by rating](https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/docs/images/search.jpg)

| Filter | Values |
|---|---|
| Platform | console, PC, EA Play, Ubisoft+ Classics (the platforms you chose) |
| Status | playable now, new, leaving soon, coming soon |
| Plan | the smallest plan that has the game, as in the tags |
| Genre, Publisher, Developer | as the store names them |
| Playable on | Xbox Series X\|S, Xbox One, PC, handhelds |
| Release year, Age rating | as the store gives them |
| Rating | 4.5 to 5, 4 to 4.5, 3 to 4, below 3, no rating |
| Size | below 10 GB, 10 to 50 GB, 50 to 100 GB, 100 GB and more |
| Store price | free, and up to four ranges with round limits from the prices of the catalog, in your currency |
| Features | cloud, Day One, on your watchlist |

Each filter takes several values: a game shows when it has one of them. Filters narrow each other, and
the features must all fit. Every value says how many games it would show with the other filters as
they are. Publishers and developers are listed by their number of games, and names the store writes
in several ways that differ only in capitals or spaces ("Ubisoft", "UBISOFT") count as one; other
variants ("Ubisoft Entertainment") stay apart. A filter with more than
twelve values shows the first twelve, a button for the rest, and a box to narrow the list.
The chosen values stand above the results, each with a button to remove it. With a platform chosen,
status, dates and plan are those on that platform.

On wide screens the filters stand beside the games; on phones and tablets the *Filter* button opens
them above the games. The view shows 20 games a page. A product with its own PC version is a row of
its own, as in the other lists. What you searched for is kept in the browser, so each device has its
own search. Without the option *Load details of the whole catalog*, only the games of the lists (new,
coming, leaving, popular) are found; the view says so.

The search is a card you can also add to other dashboards (*Add card → Xbox Game Pass search*):

```yaml
type: custom:xbox-game-pass-search
entity: sensor.game_pass_overall_recommendations   # any sensor of the entry to search
layout: list            # or grid: a grid of covers
title: Search           # optional
```

**Time played:** a *History stats* helper on the Xbox integration's *In game* sensor counts your hours
per day or week (*Settings → Devices & services → Helpers → Create helper → History stats*).

## Assist

**Blueprint:** import *Xbox Game Pass – Assist* and create an automation from it:

[![Open your Home Assistant instance and import the Assist blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDarthSonic%2Fha-game-pass%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fxbox_game_pass%2Fgame_pass_assist.yaml)

```
https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_assist.yaml
```

Choose the platform the questions are about (all of yours by default) and how many titles an answer
names. Then ask Assist, by voice or typed:

| Question | English | Deutsch |
|---|---|---|
| New | *What's new on Game Pass?* | *Was ist neu im Game Pass?* |
| Coming | *What's coming to Game Pass?* | *Was kommt in den Game Pass?* |
| Leaving | *What's leaving Game Pass?* | *Was verlässt den Game Pass?* |
| One game | *Is Starfield on Game Pass?* | *Ist Starfield im Game Pass?* |

French, Spanish and Italian work too, for example *Quoi de neuf dans le Game Pass ?*, *¿Qué llega a
Game Pass?* or *Cosa lascia il Game Pass?*; the answer comes in the language of your Assist. About a
game, Assist says whether it is on Game Pass, where and with which plan, or when it comes or leaves;
for a title it does not know it names similar ones. The blueprint works with the built-in
conversation agent of Home Assistant, which runs on your own hardware, and also when an AI agent
handles everything else, since sentences like these are answered first. A new version of the
blueprint comes with a re-import (*Settings → Automations & scenes → Blueprints → ⋮ → Re-import
blueprint*).

**AI agents:** an AI conversation agent that may control Home Assistant (the *Assist* option of its
integration, for example OpenAI or Google Gemini) gets three tools from this integration: the new,
coming and leaving games, whether a game is on Game Pass, and putting a game on the watchlist. It can
then answer freer questions such as *Which new shooters can I stream?* The tools go along with every
request to the agent and make it a little longer; the option *Tools for AI agents in Assist* turns
them off. The built-in agent does not use them. The option covers only these three tools: the
watchlist is also a to-do list, and whether an agent sees it as one is set where entities are exposed
to Assist (*Settings → Voice assistants → Expose*).

**Actions** for scripts and automations, both with a response:

```yaml
action: xbox_game_pass.get_games   # list: new, coming or leaving
data:
  list: leaving
  platform: all                    # or console, pc, ea_play, ubisoft
  limit: 5
response_variable: answer          # answer.total, answer.games: title, date, exit, game_pass, plan, cloud, watched …
```

```yaml
action: xbox_game_pass.search
data:
  title: Starfield
response_variable: answer          # answer.found, answer.status, answer.game_pass; else answer.matches
```

A game with a console and a PC version is one entry in both answers, with both platforms. With
several entries (regions), `config_entry_id` picks one.

## Data and privacy

The integration only reads public catalog data from `catalog.gamepass.com`; it sends no personal data
and needs no sign-in. Pictures and trailers in the dashboard load in your browser straight from
Microsoft's image and video servers. The trailer player ([hls.js](https://github.com/video-dev/hls.js))
comes with the integration and loads from your Home Assistant, not from the internet. These endpoints are not documented by Microsoft and can change; when they do, the
entities keep their last data and the logs say what failed. With *Watchlist: add installed games* on,
the list of installed games comes from the Xbox integration of Home Assistant, which reads it with
your Microsoft account; this integration only compares it with the catalogs and sends it nowhere.

This project is not affiliated with or endorsed by Microsoft. Xbox and Game Pass are trademarks of
Microsoft. Game titles and images belong to their owners and are shown as the store shows them.

## Deutsch (kurz)

Die Integration meldet neue, angekündigte und auslaufende Spiele deines Game-Pass-Abos (Ultimate,
PC Game Pass, Premium oder Essential) für Konsole, PC, EA Play und Ubisoft+ Classics, je Plattform
und zusammen. Empfehlungen und Meldungen lassen sich auf Cloud-Spiele beschränken. Der Blueprint schickt die Meldung an Handy, Benachrichtigungs-
Entitäten, TV, Alexa, Sprachausgabe oder eigene Aktionen. Das Dashboard findest du unter
*Einstellungen → Dashboards → Dashboard hinzufügen → Xbox Game Pass*; ein Klick auf ein Spiel zeigt
Screenshots, Trailer und Beschreibung, das nötige Abo („ab Premium“, „nur Ultimate“ … in der Farbe des
Abos, auch in den Listen) und den Knopf
*Merken*. Gemerkte Spiele stehen auf der *Merkliste* (im Dashboard und als To-do-Liste). Du bekommst
eine Meldung, wenn Microsoft ihren Abgang ankündigt, und noch einmal kurz davor; wie viele Tage
vorher, stellst du an der Entität *Merkliste: letzte Erinnerung vor dem Abgang* ein (Standard 3).
Bei angekündigten Spielen wählst du zusätzlich Plattformen für eine Meldung, sobald das Spiel dort im
Game Pass ist.

Empfehlenswert dazu ist die [Xbox-Integration](https://www.home-assistant.io/integrations/xbox/), die
Home Assistant mitbringt: Mit ihr kommen die auf deiner Konsole installierten Game-Pass-Spiele von
selbst auf die Merkliste (Schalter *Merkliste: installierte Spiele übernehmen* am Gerät *Game Pass
gesamt*, von Anfang an an), und das Dashboard bekommt die Seite *Meine Xbox* mit Online-Status,
aktuellem Spiel, Gamerscore, Spielzeit und freiem Speicher der Konsole. Alle Meldungen gehen an
dieselben Ziele wie die anderen.

Die Seite *Suche* durchsucht den Katalog nach Titel, Entwickler und Publisher und filtert nach
Plattform, Status, Abo, Genre, Geräten, Publisher, Entwickler, Jahr, Altersfreigabe, Wertung, Größe,
Preis, Cloud, Day One und Merkliste, jeweils mit mehreren Werten; was du gewählt hast, merkt sich der
Browser. Der zweite Blueprint *Xbox Game Pass – Assist* beantwortet Fragen wie *Was ist neu im Game
Pass?*, *Was kommt in den Game Pass?*, *Was verlässt den Game Pass?* oder *Ist Starfield im Game Pass?*
mit dem eingebauten Agenten von Home Assistant; KI-Agenten bekommen eigene Werkzeuge (Option *Werkzeuge
für KI-Agenten in Assist*), und die Aktionen `xbox_game_pass.get_games` und `xbox_game_pass.search`
liefern Listen und Suche für Skripte. Jede Dashboard-Seite
endet mit einer Fußzeile mit zwei Links, über die du das Projekt unterstützen kannst (GitHub Sponsors
und Ko-fi); `sponsor: false` in der Strategie blendet sie aus. Alle Texte gibt es auf Deutsch,
Englisch, Französisch, Spanisch und Italienisch, in der Sprache von Home Assistant; die Sprache der
Meldungen stellst du im Blueprint ein.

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
