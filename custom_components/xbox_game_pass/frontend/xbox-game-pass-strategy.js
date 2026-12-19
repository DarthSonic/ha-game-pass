/*
 * Xbox Game Pass for Home Assistant: dashboard strategy and game list card.
 *
 * The strategy builds a dashboard from the entities of the Xbox Game Pass integration
 * and, when it is set up, of the Xbox integration that ships with Home Assistant.
 * Apart from the game list card below it only uses cards that come with Home
 * Assistant, so "Take control" turns it into an ordinary, editable dashboard.
 *
 * Strategy options (all optional):
 *   type: custom:xbox-game-pass
 *   entry_id: <config entry id>   which Game Pass entry, when there are several
 *   my_xbox: false                leave out the view of the Xbox integration
 *   max_columns: 4                most columns of the views on wide screens (Coming & going
 *                                 and Discover take three at most: equal parts of the width)
 *   layout: grid                  game lists as cover grids instead of lists
 *   sponsor: false                leave out the footer with the links to support the project
 *
 * Game list card:
 *   type: custom:xbox-game-pass-games
 *   entity: sensor.game_pass_console_new_games   any sensor with a "games" attribute
 *   layout: list | grid           list rows (default) or a grid of covers
 *   limit: 10                     show at most this many games
 *   page_size: 20                 this many games a page, with buttons top and bottom right to
 *                                 page through the rest (the recommendations ask Home
 *                                 Assistant for each further page)
 *   show_platforms: true         which Game Pass platforms each game is on
 *   kind: new | coming | leaving | popular | recommendations | reminders   (found from the entity;
 *         "reminders" is the watchlist, the name of its sensor before 0.4)
 *   title: My games               a card title
 * A card from 640 px wide puts the list rows in columns, as many as fit.
 * A click on a game opens its details: screenshots, trailers, description and facts. There a
 * game is put on the watchlist and, when it is announced, gets a reminder per platform. In the
 * lists a bookmark marks watched games and a bell reminded ones; a tag says which plan a game
 * needs.
 */

const DOMAIN = "xbox_game_pass";
const PLATFORMS = ["console", "pc", "ea_play", "ubisoft", "all"];
const SOURCE_PLATFORMS = ["console", "pc", "ea_play", "ubisoft"];
const MAX_GAMERS = 6;
const CARD_TYPE = "xbox-game-pass-games";
const SUPPORT_TYPE = "xbox-game-pass-support";
const SUPPORT_LINKS = {
  github: "https://github.com/sponsors/DarthSonic",
  kofi: "https://ko-fi.com/darthsonic",
};

const ICONS = {
  console: "mdi:gamepad-variant",
  pc: "mdi:desktop-tower-monitor",
  ea_play: "mdi:star-four-points",
  ubisoft: "mdi:ubisoft",
  all: "mdi:view-grid",
};

// The Game Pass plans; product names, the same in every language.
const TIER_NAMES = {
  ultimate: "Ultimate",
  pc_game_pass: "PC Game Pass",
  premium: "Premium",
  essential: "Essential",
};
// From the smallest plan to the largest: each one has the games of the one before it
// (on PC: Essential, Premium, PC Game Pass, Ultimate; on console without PC Game Pass).
const TIER_ORDER = ["essential", "premium", "pc_game_pass", "ultimate"];

// The platforms a game runs on; product names, the same in every language.
const DEVICE_NAMES = {
  xbox_series: "Xbox Series X|S",
  xbox_one: "Xbox One",
  pc: "PC",
  cloud: "Cloud",
  handheld: "Handheld",
};

// Icons of Home Assistant (Material Design Icons) for platforms and devices. EA Play,
// Ubisoft+ and handhelds have none there that fits, so they stay text.
const PLATFORM_ICONS = { console: "mdi:microsoft-xbox", pc: "mdi:monitor" };
const DEVICE_ICONS = {
  xbox_series: "mdi:microsoft-xbox",
  xbox_one: "mdi:microsoft-xbox",
  pc: "mdi:monitor",
  cloud: "mdi:cloud",
};

const KIND_BY_KEY = {
  new_games: "new",
  coming_soon: "coming",
  leaving_soon: "leaving",
  popular: "popular",
  recommendations: "recommendations",
  reminders: "reminders",
};

// Where the notification blueprint is imported from, and the repairs page.
const BLUEPRINT_IMPORT =
  "https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=" +
  encodeURIComponent(
    "https://github.com/DarthSonic/ha-game-pass/blob/main/blueprints/automation/xbox_game_pass/game_pass_news.yaml",
  );
const REPAIRS_PATH = "/config/repairs";

const TEXT = {
  en: {
    title: "Xbox Game Pass",
    views: { new: "New", upcoming: "Coming & going", discover: "Discover", xbox: "My Xbox" },
    platform: {
      console: "Console", pc: "PC", ea_play: "EA Play", ubisoft: "Ubisoft+ Classics", all: "All",
    },
    newOn: "New on {platform}",
    coming: "Coming soon",
    leaving: "Leaving soon",
    // The bar stands over all columns but filters only the recommendations: the heading says so.
    filters: "Filters for recommendations",
    recommendations: "Recommendations",
    popular: "Most popular on {platform}",
    catalog: "Catalog",
    value: "Value of new games",
    nextArrival: "Next",
    nextDeparture: "Leaving",
    newBadge: "New",
    reminders: "Watchlist",
    emptyList: {
      new: "No new games in the last {weeks} weeks.",
      coming: "Nothing announced right now.",
      leaving: "No game is leaving soon.",
      popular: "No list right now.",
      recommendations: "No game matches these filters.",
      reminders:
        "Nothing on your watchlist yet. Open a game and tap “Watch”, or let the watchlist " +
        "add the games installed on your console.",
    },
    notComing: "no longer announced",
    watch: {
      add: "Watch",
      added: "Watching",
      failed: "The watchlist could not be changed.",
      available: "on Game Pass",
      availableStatus: "On Game Pass",
      gone: "not on Game Pass",
      goneStatus: "Not on Game Pass",
      installed: "installed",
      done: "done",
      note: "You get a message when Microsoft announces that it leaves Game Pass, and {n} days before.",
      noteOne: "You get a message when Microsoft announces that it leaves Game Pass, and a day before.",
      noteNone: "You get a message when Microsoft announces that it leaves Game Pass.",
      missing:
        "Messages for the watchlist are sent by an automation made from the blueprint " +
        "“Xbox Game Pass – news notification”. None of them sends them yet.",
    },
    plan: {
      essential: "Essential & up",
      premium: "Premium & up",
      pc_game_pass: "PC Game Pass & up",
      both: "Ultimate / PC Game Pass",
      ultimate: "Ultimate only",
    },
    remind: {
      label: "Remind me when it arrives:",
      failed: "The reminder could not be saved.",
      notComing: "This game is no longer announced for {platform}.",
      missing:
        "Reminders are sent by an automation made from the blueprint “Xbox Game Pass – news " +
        "notification”, to the same places as the other news. None of them listens to {platforms} yet.",
      missingAll:
        "Reminders are sent by an automation made from the blueprint “Xbox Game Pass – news " +
        "notification”, to the same places as the other news. There is no such automation yet.",
      setup: "Import the blueprint and create one",
      outdated:
        "Your Game Pass notification uses an older blueprint that sends no reminders. " +
        "A repair updates it.",
      repairs: "Open Repairs",
    },
    unavailable: "The game list is not available right now.",
    pager: {
      page: "Page {page} of {pages}",
      previous: "Previous page",
      next: "Next page",
      failed: "This page could not be loaded.",
    },
    tba: "date to be announced",
    dayOne: "Day One",
    daysLeft: "{n} days left",
    lastDay: "last day",
    until: "until",
    cloud: "Cloud",
    stars: "{n} of 5 stars",
    support: { github: "Sponsor me on GitHub", kofi: "Support me on Ko-fi" },
    details: {
      since: "On Game Pass since {date}",
      comes: "Joins Game Pass on {date}",
      comesTba: "Joins Game Pass, date to be announced",
      leaves: "Leaves Game Pass on {date}",
      gamePass: "Game Pass",
      plans: "In the plans",
      developer: "Developer",
      publisher: "Publisher",
      released: "Released",
      platforms: "Plays on",
      size: "Size",
      age: "Age rating",
      price: "Store price",
      rating: "Rating",
      ratings: "{n} ratings",
      store: "Open in the Store",
      close: "Close",
      previous: "Previous",
      next: "Next",
      more: "Show more",
      less: "Show less",
      loading: "Loading details …",
      failed: "More details could not be loaded right now.",
      screenshot: "Screenshot {n} of {total}",
      trailer: "Trailer",
      trailerFailed: "This trailer cannot be played here.",
      play: "Play {title}",
    },
    form: {
      entity: "Game list (sensor)",
      layout: "Layout",
      list: "List",
      grid: "Covers",
      limit: "Most games",
      page_size: "Games per page (pages through the rest)",
      show_platforms: "Show Game Pass platforms",
      title: "Title",
    },
    setup:
      "The Xbox Game Pass integration has no entities yet. " +
      "[Set it up](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass), " +
      "then reload this page.",
    gamer: "Player",
    consoleDevice: "Console",
    playing: "Playing now",
    playtime: "In game (last 7 days)",
    gamerscore: "Gamerscore (30 days)",
    storage: "Free storage",
    fits: "New console games and your free storage",
    fitsNone: "No size known for the new console games.",
    playtimeHint:
      "Tip: a *History stats* helper on the 'In game' sensor counts your hours per day or week.",
  },
  de: {
    title: "Xbox Game Pass",
    views: { new: "Neu", upcoming: "Kommt & geht", discover: "Entdecken", xbox: "Meine Xbox" },
    platform: {
      console: "Konsole", pc: "PC", ea_play: "EA Play", ubisoft: "Ubisoft+ Classics", all: "Alle",
    },
    newOn: "Neu: {platform}",
    coming: "Kommt demnächst",
    leaving: "Verlässt bald den Game Pass",
    filters: "Filter für Empfehlungen",
    recommendations: "Empfehlungen",
    popular: "Am beliebtesten: {platform}",
    catalog: "Katalog",
    value: "Wert der neuen Spiele",
    nextArrival: "Nächstes",
    nextDeparture: "Abgang",
    newBadge: "Neu",
    reminders: "Merkliste",
    emptyList: {
      new: "Keine neuen Spiele in den letzten {weeks} Wochen.",
      coming: "Gerade ist nichts angekündigt.",
      leaving: "Kein Spiel verlässt bald den Game Pass.",
      popular: "Gerade keine Liste.",
      recommendations: "Kein Spiel passt zu diesen Filtern.",
      reminders:
        "Noch nichts auf der Merkliste. Öffne ein Spiel und tippe auf „Merken“, oder lass die " +
        "Merkliste die auf deiner Konsole installierten Spiele übernehmen.",
    },
    notComing: "nicht mehr angekündigt",
    watch: {
      add: "Merken",
      added: "Gemerkt",
      failed: "Die Merkliste konnte nicht geändert werden.",
      available: "im Game Pass",
      availableStatus: "Im Game Pass",
      gone: "nicht im Game Pass",
      goneStatus: "Nicht im Game Pass",
      installed: "installiert",
      done: "erledigt",
      note: "Du bekommst eine Meldung, sobald Microsoft den Abgang ankündigt, und {n} Tage vorher.",
      noteOne: "Du bekommst eine Meldung, sobald Microsoft den Abgang ankündigt, und einen Tag vorher.",
      noteNone: "Du bekommst eine Meldung, sobald Microsoft den Abgang ankündigt.",
      missing:
        "Meldungen zur Merkliste verschickt eine Automation aus dem Blueprint „Xbox Game Pass – " +
        "news notification“. Noch verschickt keine sie.",
    },
    plan: {
      essential: "ab Essential",
      premium: "ab Premium",
      pc_game_pass: "ab PC Game Pass",
      both: "Ultimate / PC Game Pass",
      ultimate: "nur Ultimate",
    },
    remind: {
      label: "Erinnern, sobald es da ist:",
      failed: "Die Erinnerung konnte nicht gespeichert werden.",
      notComing: "Dieses Spiel ist für {platform} nicht mehr angekündigt.",
      missing:
        "Erinnerungen verschickt eine Automation aus dem Blueprint „Xbox Game Pass – news " +
        "notification“, an dieselben Ziele wie die anderen Meldungen. Für {platforms} hört noch " +
        "keine zu.",
      missingAll:
        "Erinnerungen verschickt eine Automation aus dem Blueprint „Xbox Game Pass – news " +
        "notification“, an dieselben Ziele wie die anderen Meldungen. Noch gibt es keine.",
      setup: "Blueprint importieren und eine anlegen",
      outdated:
        "Deine Game-Pass-Benachrichtigung nutzt ein älteres Blueprint, das keine Erinnerungen " +
        "verschickt. Eine Reparatur aktualisiert es.",
      repairs: "Reparaturen öffnen",
    },
    unavailable: "Die Spieleliste ist gerade nicht verfügbar.",
    pager: {
      page: "Seite {page} von {pages}",
      previous: "Vorherige Seite",
      next: "Nächste Seite",
      failed: "Diese Seite konnte nicht geladen werden.",
    },
    tba: "Termin offen",
    dayOne: "Day One",
    daysLeft: "noch {n} Tage",
    lastDay: "letzter Tag",
    until: "bis",
    cloud: "Cloud",
    stars: "{n} von 5 Sternen",
    support: { github: "Auf GitHub sponsern", kofi: "Auf Ko-fi unterstützen" },
    details: {
      since: "Seit {date} im Game Pass",
      comes: "Ab {date} im Game Pass",
      comesTba: "Kommt in den Game Pass, Termin offen",
      leaves: "Verlässt den Game Pass am {date}",
      gamePass: "Game Pass",
      plans: "In den Abos",
      developer: "Entwickler",
      publisher: "Publisher",
      released: "Erschienen",
      platforms: "Spielbar auf",
      size: "Größe",
      age: "Altersfreigabe",
      price: "Store-Preis",
      rating: "Wertung",
      ratings: "{n} Bewertungen",
      store: "Im Store öffnen",
      close: "Schließen",
      previous: "Zurück",
      next: "Weiter",
      more: "Mehr anzeigen",
      less: "Weniger anzeigen",
      loading: "Details werden geladen …",
      failed: "Weitere Details konnten gerade nicht geladen werden.",
      screenshot: "Screenshot {n} von {total}",
      trailer: "Trailer",
      trailerFailed: "Dieser Trailer lässt sich hier nicht abspielen.",
      play: "{title} abspielen",
    },
    form: {
      entity: "Spieleliste (Sensor)",
      layout: "Darstellung",
      list: "Liste",
      grid: "Cover",
      limit: "Höchstens so viele Spiele",
      page_size: "Spiele je Seite (blättert durch den Rest)",
      show_platforms: "Game-Pass-Plattformen zeigen",
      title: "Titel",
    },
    setup:
      "Die Integration Xbox Game Pass hat noch keine Entitäten. " +
      "[Jetzt einrichten](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass), " +
      "danach diese Seite neu laden.",
    gamer: "Spieler",
    consoleDevice: "Konsole",
    playing: "Spielt gerade",
    playtime: "Im Spiel (letzte 7 Tage)",
    gamerscore: "Gamerscore (30 Tage)",
    storage: "Freier Speicher",
    fits: "Neue Konsolenspiele und dein freier Speicher",
    fitsNone: "Für die neuen Konsolenspiele ist keine Größe bekannt.",
    playtimeHint:
      "Tipp: Ein Helfer *Verlaufsstatistik* auf dem Sensor „Im Spiel“ zählt deine Stunden pro Tag oder Woche.",
  },
};

function languageOf(hass) {
  return hass?.locale?.language || hass?.language || "en";
}

function texts(hass) {
  return TEXT[languageOf(hass).split("-")[0]] || TEXT.en;
}

function fill(text, values) {
  return text.replace(/\{(\w+)\}/g, (match, key) => (key in values ? values[key] : match));
}

/* --- finding the entities ------------------------------------------------------- */

function gamePassInfo(hass, entityId) {
  // Entry, platform and key of an entity of this integration, or null.
  const entity = hass.entities?.[entityId];
  if (!entity || entity.platform !== DOMAIN || !entity.device_id) return null;
  const device = hass.devices?.[entity.device_id];
  const identifier = (device?.identifiers || []).find((item) => item[0] === DOMAIN);
  if (!identifier) return null;
  const platform = PLATFORMS.find((p) => identifier[1].endsWith(`_${p}`));
  if (!platform) return null;
  return {
    entryId: identifier[1].slice(0, -(platform.length + 1)),
    platform,
    key: entity.translation_key,
  };
}

function gamePassEntities(hass, entryId) {
  // { platform: { translation_key: entity_id } } of one entry (the first one by id).
  const entries = {};
  for (const entityId of Object.keys(hass.entities || {})) {
    const info = gamePassInfo(hass, entityId);
    if (!info || !info.key) continue;
    if (entryId && info.entryId !== entryId) continue;
    entries[info.entryId] ??= {};
    entries[info.entryId][info.platform] ??= {};
    entries[info.entryId][info.platform][info.key] = entityId;
  }
  const first = Object.keys(entries).sort()[0];
  return first ? entries[first] : null;
}

function xboxDevices(hass) {
  // Devices of the Xbox integration, as { device_id: { translation_key|domain: entity_id } }.
  const devices = {};
  for (const [entityId, entity] of Object.entries(hass.entities || {})) {
    if (entity.platform !== "xbox" || !entity.device_id || entity.hidden) continue;
    const domain = entityId.split(".")[0];
    const key = `${domain}.${entity.translation_key || domain}`;
    devices[entity.device_id] ??= {};
    devices[entity.device_id][key] ??= entityId;
  }
  const gamers = [];
  const consoles = [];
  for (const [deviceId, entities] of Object.entries(devices)) {
    const device = hass.devices?.[deviceId];
    const name = device?.name_by_user || device?.name || "Xbox";
    if (entities["sensor.gamer_score"] || entities["binary_sensor.online"]) {
      gamers.push({ deviceId, name, entities });
    } else if (entities["media_player.xbox"] || entities["media_player.media_player"] ||
               entities["sensor.free_storage"] || entities["remote.remote"]) {
      consoles.push({ deviceId, name, entities });
    }
  }
  return { gamers: gamers.slice(0, MAX_GAMERS), consoles };
}

function firstOf(entities, ...keys) {
  for (const key of keys) {
    if (entities[key]) return entities[key];
  }
  return undefined;
}

/* --- cards ---------------------------------------------------------------------- */

function heading(text, icon, badges = []) {
  return { type: "heading", heading: text, heading_style: "title", icon, badges };
}

function markdown(content) {
  return { type: "markdown", content };
}

function gamesCard(
  entity, kind, { showPlatforms = false, limit = 0, layout = "list", pageSize = 0, wide = false } = {},
) {
  const card = { type: `custom:${CARD_TYPE}`, entity, kind, show_platforms: showPlatforms };
  if (limit) card.limit = limit;
  if (pageSize) card.page_size = pageSize;
  if (layout === "grid") card.layout = "grid";
  // As wide as its section, however many columns that spans.
  if (wide) card.grid_options = { columns: "full" };
  return card;
}

// Columns of the views whose sections share the whole width in equal parts: three lists
// side by side, and the bars above them as wide as all three.
function thirds(options) {
  return Math.min(3, options.maxColumns);
}

function section(cards, columnSpan) {
  const result = { type: "grid", cards };
  if (columnSpan) result.column_span = columnSpan;
  return result;
}

function supportSection(columns) {
  // The footer of a view: a section as wide as the view, below all others.
  return section([{ type: `custom:${SUPPORT_TYPE}`, grid_options: { columns: "full" } }], columns);
}

function badge(entity, name) {
  return { type: "entity", entity, name, show_name: true, show_state: true, show_icon: true };
}

function setupView(T) {
  return {
    title: T.title,
    path: "game-pass",
    type: "sections",
    sections: [section([markdown(T.setup)])],
  };
}

/* --- views ---------------------------------------------------------------------- */

function newView(hass, gp, T, platforms, options) {
  // A platform without new games goes to the end, in the columns and the badges alike: its
  // empty column should not stand before one with games. An unknown count keeps its place.
  const empty = (platform) => Number(hass.states?.[gp[platform].new_games]?.state) === 0;
  const order = platforms
    .filter((platform) => gp[platform]?.new_games)
    .sort((a, b) => empty(a) - empty(b));

  const badges = order.map((p) => badge(gp[p].new_games, `${T.newBadge}: ${T.platform[p]}`));
  if (gp.all?.next_arrival) badges.push(badge(gp.all.next_arrival, T.nextArrival));
  if (gp.all?.next_departure) badges.push(badge(gp.all.next_departure, T.nextDeparture));

  const sections = order.map((platform) =>
    section([
      heading(fill(T.newOn, { platform: T.platform[platform] }), ICONS[platform], [
        { type: "entity", entity: gp[platform].new_games, show_state: true, show_icon: false },
      ]),
      gamesCard(gp[platform].new_games, "new", { layout: options.layout }),
    ]),
  );
  return {
    title: T.views.new,
    path: "new",
    icon: "mdi:new-box",
    type: "sections",
    max_columns: options.maxColumns,
    badges,
    sections,
  };
}

function upcomingView(gp, T, platforms, options) {
  const all = gp.all || {};
  const showPlatforms = platforms.length > 1;
  const sections = [];
  if (all.coming_soon) {
    sections.push(
      section([
        heading(T.coming, "mdi:calendar-arrow-right", [
          { type: "entity", entity: all.coming_soon, show_state: true, show_icon: false },
        ]),
        gamesCard(all.coming_soon, "coming", { showPlatforms, layout: options.layout }),
      ]),
    );
  }
  if (all.reminders) {
    sections.push(
      section([
        heading(T.reminders, "mdi:bookmark-outline", [
          { type: "entity", entity: all.reminders, show_state: true, show_icon: false },
        ]),
        gamesCard(all.reminders, "reminders", { showPlatforms: true, layout: options.layout }),
      ]),
    );
  }
  if (all.leaving_soon) {
    sections.push(
      section([
        heading(T.leaving, "mdi:calendar-arrow-left", [
          { type: "entity", entity: all.leaving_soon, show_state: true, show_icon: false },
        ]),
        gamesCard(all.leaving_soon, "leaving", { showPlatforms, layout: options.layout }),
      ]),
    );
  }
  return {
    title: T.views.upcoming,
    path: "upcoming",
    icon: "mdi:calendar-clock",
    type: "sections",
    max_columns: thirds(options),
    sections,
  };
}

function filterTile(entity, features, position = "bottom") {
  // As wide as one column of the view and named without the device ("Game Pass Overall
  // …"), so that neither the name nor the chosen value is cut off. The cloud switch is one
  // row high with its toggle beside the name.
  return { type: "tile", entity, name: { type: "entity" }, features, features_position: position,
           vertical: false, grid_options: { columns: 12 } };
}

function discoverView(gp, T, platforms, options) {
  const all = gp.all || {};
  const columns = thirds(options);
  const sections = [];
  // The filters are a bar over the whole width, and below it the recommendations they
  // choose, as wide: side by side on wide screens, one under the other on a phone. Below
  // them the popular lists and the catalog share the width in equal parts.
  const filters = [];
  if (all.genre_filter) filters.push(filterTile(all.genre_filter, [{ type: "select-options" }]));
  if (all.platform_filter && platforms.length > 1) {
    filters.push(filterTile(all.platform_filter, [{ type: "select-options" }]));
  }
  // Only plans with cloud gaming have the switch.
  if (all.cloud_filter) filters.push(filterTile(all.cloud_filter, [{ type: "toggle" }], "inline"));
  if (filters.length) {
    sections.push(section([heading(T.filters, "mdi:filter-variant"), ...filters], columns));
  }
  if (all.recommendations) {
    sections.push(
      section(
        [
          heading(T.recommendations, "mdi:thumb-up-outline", [
            { type: "entity", entity: all.recommendations, show_state: true, show_icon: false },
          ]),
          // Twenty games a page, on every screen; the buttons page through all that match.
          // As wide as the view, they stand in columns: at 1920 px five columns of four.
          gamesCard(all.recommendations, "recommendations", {
            showPlatforms: platforms.length > 1,
            layout: options.layout,
            pageSize: 20,
            wide: true,
          }),
        ],
        columns,
      ),
    );
  }
  for (const platform of ["console", "pc"]) {
    const popular = gp[platform]?.popular;
    if (!popular || !platforms.includes(platform)) continue;
    sections.push(
      section([
        heading(fill(T.popular, { platform: T.platform[platform] }), "mdi:fire"),
        gamesCard(popular, "popular", { limit: 10, layout: options.layout }),
      ]),
    );
  }
  const catalog = [heading(T.catalog, "mdi:bookshelf")];
  const sizes = [];
  for (const platform of platforms) {
    const size = gp[platform]?.catalog_size;
    if (!size) continue;
    sizes.push(size);
    catalog.push({ type: "tile", entity: size, name: T.platform[platform], icon: ICONS[platform],
                   grid_options: { columns: 6 } });
  }
  if (sizes.length) {
    catalog.push({ type: "statistics-graph", entities: sizes, period: "day", days_to_show: 90,
                   chart_type: "line", stat_types: ["mean"], hide_legend: sizes.length < 2 });
  }
  const values = platforms.map((p) => [p, gp[p]?.new_games_value]).filter(([, v]) => v);
  if (values.length) {
    catalog.push(heading(T.value, "mdi:cash-multiple"));
    for (const [platform, value] of values) {
      catalog.push({ type: "tile", entity: value, name: T.platform[platform], icon: ICONS[platform],
                     grid_options: { columns: 6 } });
    }
  }
  if (catalog.length > 1) sections.push(section(catalog));
  return {
    title: T.views.discover,
    path: "discover",
    icon: "mdi:compass-outline",
    type: "sections",
    max_columns: columns,
    sections,
  };
}

function storageCheck(hass, gp, free, T) {
  const games = gp.console?.new_games || gp.all?.new_games;
  if (!games) return null;
  return markdown(
    [
      `**${T.fits}**`,
      "",
      `{%- set unit = state_attr('${free}', 'unit_of_measurement') or 'GiB' -%}`,
      `{%- set factor = 1024 if unit in ['TB', 'TiB'] else (1 / 1024 if unit in ['MB', 'MiB'] else 1) -%}`,
      `{%- set free = states('${free}') | float(0) * factor -%}`,
      `{%- set sized = (state_attr('${games}', 'games') or []) | selectattr('size_gb') | list -%}`,
      `{%- if sized | count == 0 %}`,
      T.fitsNone,
      `{%- else %}`,
      `{%- for g in sized %}`,
      `{{ '✅' if g.size_gb <= free else '❌' }} {{ g.title }} ({{ g.size_gb }} GB)<br>`,
      `{%- endfor %}`,
      `{%- endif %}`,
    ].join("\n"),
  );
}

function xboxView(hass, gp, T, options) {
  const { gamers, consoles } = xboxDevices(hass);
  if (!gamers.length && !consoles.length) return null;
  const sections = [];
  for (const gamer of gamers) {
    const e = gamer.entities;
    const cards = [heading(gamer.name, "mdi:account-circle", e["binary_sensor.online"]
      ? [{ type: "entity", entity: e["binary_sensor.online"], show_state: true }]
      : [])];
    const nowPlayingImage = e["image.now_playing"];
    const inGame = e["binary_sensor.in_game"];
    if (nowPlayingImage && inGame) {
      cards.push({
        type: "conditional",
        conditions: [{ condition: "state", entity: inGame, state: "on" }],
        card: { type: "picture-entity", entity: nowPlayingImage, show_name: false, show_state: false },
      });
    }
    for (const key of ["sensor.now_playing", "sensor.status"]) {
      if (e[key]) cards.push({ type: "tile", entity: e[key] });
    }
    for (const key of ["sensor.gamer_score", "sensor.friends", "sensor.follower",
                       "sensor.following", "sensor.in_party", "sensor.last_online"]) {
      if (e[key]) cards.push({ type: "tile", entity: e[key], grid_options: { columns: 6 } });
    }
    if (inGame) {
      cards.push({ type: "history-graph", title: T.playtime, entities: [inGame], hours_to_show: 168 });
    }
    if (e["sensor.gamer_score"]) {
      cards.push({ type: "statistics-graph", title: T.gamerscore, entities: [e["sensor.gamer_score"]],
                   period: "day", days_to_show: 30, chart_type: "line", stat_types: ["max"],
                   hide_legend: true });
    }
    sections.push(section(cards));
  }
  for (const xbox of consoles) {
    const e = xbox.entities;
    const cards = [heading(xbox.name, "mdi:gamepad-variant-outline")];
    const player = firstOf(e, "media_player.xbox", "media_player.media_player");
    if (player) cards.push({ type: "media-control", entity: player });
    const free = e["sensor.free_storage"];
    const total = e["sensor.total_storage"];
    if (free) {
      const max = total ? Math.round(Number(hass.states[total]?.state) || 0) : 0;
      cards.push({ type: "gauge", entity: free, name: T.storage, min: 0, max: max || 1000,
                   needle: false, severity: { green: max * 0.3 || 300, yellow: max * 0.1 || 100, red: 0 } });
      const check = storageCheck(hass, gp, free, T);
      if (check) cards.push(check);
    }
    sections.push(section(cards));
  }
  sections.push(section([markdown(T.playtimeHint)]));
  return {
    title: T.views.xbox,
    path: "my-xbox",
    icon: "mdi:account-box-outline",
    type: "sections",
    max_columns: options.maxColumns,
    sections,
  };
}

/* --- the strategy --------------------------------------------------------------- */

class XboxGamePassDashboardStrategy extends HTMLElement {
  static getCreateSuggestions(hass) {
    return { title: texts(hass).title, icon: "mdi:gamepad-variant" };
  }

  static async generate(config, hass) {
    const T = texts(hass);
    const options = {
      maxColumns: Number(config.max_columns) || 4,
      layout: config.layout === "grid" ? "grid" : "list",
    };
    const gp = gamePassEntities(hass, config.entry_id);
    const views = [];
    if (!gp) {
      views.push(setupView(T));
    } else {
      const platforms = SOURCE_PLATFORMS.filter((p) => gp[p]);
      views.push(
        newView(hass, gp, T, platforms, options),
        upcomingView(gp, T, platforms, options),
        discoverView(gp, T, platforms, options),
      );
      if (config.my_xbox !== false) {
        const xbox = xboxView(hass, gp, T, options);
        if (xbox) views.push(xbox);
      }
    }
    if (config.sponsor !== false) {
      for (const view of views) view.sections.push(supportSection(view.max_columns || 4));
    }
    return { title: config.title || T.title, views };
  }
}

/* --- game list card: rendering --------------------------------------------------- */

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ESCAPES[c]);
}

function safeUrl(url) {
  return typeof url === "string" && url.startsWith("https://") ? url : "";
}

function sized(url, width) {
  // An image of Microsoft's image service at the given width.
  const base = safeUrl(url).replace(/([?&])w=\d+&?/, "$1").replace(/[?&]$/, "");
  if (!base) return "";
  return `${base}${base.includes("?") ? "&" : "?"}w=${width}`;
}

function formatDate(value, hass) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const options = { day: "2-digit", month: "2-digit", year: "numeric" };
  if (hass?.locale?.time_zone === "server" && hass?.config?.time_zone) {
    options.timeZone = hass.config.time_zone;
  }
  try {
    return date.toLocaleDateString(languageOf(hass), options);
  } catch (err) {
    return date.toISOString().slice(0, 10);
  }
}

function formatNumber(value, hass, digits = 1) {
  try {
    return Number(value).toLocaleString(languageOf(hass), { maximumFractionDigits: digits });
  } catch (err) {
    return String(value);
  }
}

function daysText(game, T) {
  if (game.days_left === null || game.days_left === undefined) return "";
  return game.days_left <= 0 ? T.lastDay : fill(T.daysLeft, { n: game.days_left });
}

function platformNames(platforms, T) {
  return platforms.map((p) => T.platform[p] || p).join(" + ");
}

function iconHtml(icon) {
  return icon ? `<ha-icon class="picon" icon="${icon}"></ha-icon>` : "";
}

function platformHtml(platforms, T) {
  // The platforms as HTML, each with its icon where there is one.
  return platforms
    .map((p) => `<span class="platform">${iconHtml(PLATFORM_ICONS[p])}${esc(T.platform[p] || p)}</span>`)
    .join("\u00a0+ ");
}

function neededPlan(game) {
  // The smallest plan that has the game, as a key of T.plan; null when it is not on Game Pass.
  // "both": on console only with Ultimate, on PC also with PC Game Pass.
  const gamePass = game.game_pass || [];
  if (!gamePass.length || game.not_coming || game.watch === "gone") return null;
  const tiers = game.tiers || [];
  if (tiers.includes("essential")) return "essential";
  if (tiers.includes("premium")) return "premium";
  // PC Game Pass counts only where the game is on PC Game Pass here: in its PC or EA Play
  // catalog. EA Play comes with Ultimate and PC Game Pass, also when Microsoft lists only
  // Ultimate.
  const onPc = gamePass.includes("pc") || gamePass.includes("ea_play");
  if (onPc && (tiers.includes("pc_game_pass") || game.ea_play || gamePass.includes("ea_play"))) {
    return gamePass.every((p) => p === "pc") ? "pc_game_pass" : "both";
  }
  return "ultimate";
}

function planTag(plan, T, shape = "tag") {
  // A plan as a small button in its colour (see CARD_STYLE); plan is a key of T.plan.
  return `<span class="${shape} tier ${plan}">${esc(T.plan[plan])}</span>`;
}

function cloudTag(T, shape = "tag") {
  return `<span class="${shape} cloud"><ha-icon icon="mdi:cloud"></ha-icon>${esc(T.cloud)}</span>`;
}

function ratingHtml(rating, hass, T) {
  // The average rating as five stars, filled to the rating, and as a number.
  const value = Math.max(0, Math.min(5, Number(rating) || 0));
  const number = formatNumber(value, hass);
  return (
    `<span class="rating" role="img" aria-label="${esc(fill(T.stars, { n: number }))}">` +
    `<span class="stars"><span class="on" style="width:${Math.round(value * 20)}%">★★★★★</span>` +
    `★★★★★</span> ${esc(number)}</span>`
  );
}

function metaLine(game, T, hass, showPlatforms) {
  // The second line under a title: the rating as stars and the platforms.
  const text = [];
  if (game.rating) text.push(ratingHtml(game.rating, hass, T));
  if (showPlatforms && game.game_pass?.length) text.push(platformHtml(game.game_pass, T));
  // A narrow tile breaks the line after a separator, never before one.
  return text.join("\u00a0· ");
}

function tagRow(game, T, plan) {
  // The last line: plan and cloud as buttons, on a line of their own so they do not wrap
  // apart from each other at the end of a long line.
  const items = [];
  // With Essential every game shown is in it, so its tag would tell nothing.
  const needed = plan === "essential" ? null : neededPlan(game);
  if (needed) items.push(planTag(needed, T));
  if (game.cloud) items.push(cloudTag(T));
  return items.join("");
}

function watchMode(game, kind) {
  // How the line under a title reads: by the list, or on the watchlist by the game's state.
  if (kind !== "reminders") return kind;
  if (game.watch) return game.watch;
  return game.not_coming ? "gone" : "coming"; // a list of reminders of 0.3
}

function detailParts(game, kind, T, hass, showPlatforms, reminded = {}) {
  // The first line under a title, up to the genres; strings are HTML, already escaped.
  // reminded is { game id: [platforms with a reminder] } of every watched game.
  const parts = [];
  const date = (value) => esc(formatDate(value, hass));
  const mode = watchMode(game, kind);
  // In other lists only the reminders for the platforms the list shows the game on: a
  // console list does not mark a game that is reminded for PC.
  const bells = kind === "reminders"
    ? game.reminders || []
    : (reminded[game.id] || []).filter((p) => !game.game_pass || game.game_pass.includes(p));
  if (bells.length) {
    // In the watchlist and wherever several platforms show, name the platforms.
    const names = kind === "reminders" || showPlatforms ? ` ${esc(platformNames(bells, T))}` : "";
    parts.push(`<b>🔔${names}</b>`);
  } else if (kind !== "reminders" && game.id in reminded) {
    parts.push("🔖");
  }
  if (kind === "reminders" && game.completed) parts.push(`✓ ${esc(T.watch.done)}`);
  if (mode === "new" && game.date) {
    parts.push(date(game.date));
  } else if (mode === "coming") {
    if (game.not_coming) parts.push(esc(T.notComing));
    else if (game.date) parts.push(date(game.date));
    else if (game.date_tba) parts.push(esc(T.tba));
    if (game.day_one) parts.push(`<b>${esc(T.dayOne)}</b>`);
  } else if (mode === "leaving") {
    const days = daysText(game, T);
    if (days) parts.push(game.days_left <= 7 ? `<b>⏳ ${esc(days)}</b>` : esc(days));
    if (game.exit) parts.push(`${esc(T.until)} ${date(game.exit)}`);
  } else if (mode === "available") {
    parts.push(esc(T.watch.available));
  } else if (mode === "gone") {
    parts.push(esc(T.watch.gone));
  }
  if (kind === "reminders" && game.source === "installed") parts.push(esc(T.watch.installed));
  const genres = (game.genres || []).slice(0, 2).join(", ");
  if (genres) parts.push(esc(genres));
  return parts;
}

function listHtml(games, kind, T, hass, { showPlatforms = false, reminded = {}, plan = "" } = {}) {
  // plan is the entry's plan: it decides whether the plan of each game is shown.
  return games
    .map((game, index) => {
      const cover = safeUrl(game.image);
      const rank = kind === "popular" ? `${index + 1}. ` : "";
      const details = detailParts(game, kind, T, hass, showPlatforms, reminded).join(" · ");
      const meta = metaLine(game, T, hass, showPlatforms);
      const tags = tagRow(game, T, plan);
      const image = cover
        ? `<img class="cover" src="${esc(cover)}" alt="" loading="lazy" width="64" height="64">`
        : `<span class="cover none"><ha-icon icon="mdi:gamepad-variant"></ha-icon></span>`;
      const done = kind === "reminders" && game.completed ? " done" : "";
      return (
        `<button class="game${done}" type="button" data-index="${index}" ` +
        `aria-haspopup="dialog">${image}<span class="text">` +
        `<span class="title">${esc(rank)}${esc(game.title)}</span>` +
        (details ? `<span class="details">${details}</span>` : "") +
        (meta ? `<span class="details meta">${meta}</span>` : "") +
        (tags ? `<span class="details tags">${tags}</span>` : "") +
        `</span></button>`
      );
    })
    .join("");
}

function statusText(game, kind, T, hass) {
  const D = T.details;
  const date = (value) => formatDate(value, hass);
  const mode = watchMode(game, kind);
  if (mode === "coming") {
    if (game.not_coming) return T.notComing.charAt(0).toUpperCase() + T.notComing.slice(1);
    if (game.date) return fill(D.comes, { date: date(game.date) });
    return game.date_tba ? D.comesTba : "";
  }
  if (mode === "leaving" && game.exit) {
    const days = daysText(game, T);
    return fill(D.leaves, { date: date(game.exit) }) + (days ? ` (${days})` : "");
  }
  if (mode === "gone") return T.watch.goneStatus;
  if (game.date) return fill(D.since, { date: date(game.date) });
  return mode === "available" ? T.watch.availableStatus : "";
}

function slidesHtml(game, details, T, trailers) {
  const D = T.details;
  const slides = [];
  if (details && (trailers === "native" || trailers === "hlsjs")) {
    // Native playback gets the stream as its source. For hls.js the video waits behind a
    // play button of its own: a player attached before the first tap leaves the video
    // "loading", and the controls of Chromium on phones show a spinner for ever instead of
    // their play button. The card attaches hls.js on the tap (see _playTrailer).
    for (const trailer of details.trailers || []) {
      const src = safeUrl(trailer.hls);
      if (!src) continue;
      const poster = sized(trailer.preview, 1280);
      const posterAttr = poster ? ` poster="${esc(poster)}"` : "";
      const label = ` aria-label="${esc(trailer.title || D.trailer)}"`;
      slides.push(
        trailers === "native"
          ? `<figure class="slide"><video controls preload="none" playsinline src="${esc(src)}"` +
              `${posterAttr}${label}></video></figure>`
          : `<figure class="slide"><video preload="none" playsinline data-hls="${esc(src)}"` +
              `${posterAttr}${label}></video>` +
              `<button class="play" type="button" data-action="play" ` +
              `aria-label="${esc(fill(D.play, { title: trailer.title || D.trailer }))}">` +
              `<span><ha-icon icon="mdi:play"></ha-icon></span></button></figure>`,
      );
    }
  }
  const shots = (details?.screenshots || []).filter(safeUrl);
  shots.forEach((url, index) => {
    const srcset = [960, 1600, 2560].map((w) => `${esc(sized(url, w))} ${w}w`).join(", ");
    slides.push(
      `<figure class="slide"><img src="${esc(sized(url, 1600))}" srcset="${srcset}" ` +
        `sizes="(max-width: 600px) 100vw, min(1500px, 80vw)" ` +
        `loading="${index === 0 ? "eager" : "lazy"}" ` +
        `alt="${esc(fill(D.screenshot, { n: index + 1, total: shots.length }))}"></figure>`,
    );
  });
  if (!slides.length) {
    const hero = safeUrl(details?.hero) || sized(game.hero, 1600) || sized(game.image, 600);
    if (hero) slides.push(`<figure class="slide"><img src="${esc(hero)}" alt=""></figure>`);
  }
  return slides;
}

function remindPlatforms(game, kind, reminded = {}) {
  // Platforms with a reminder button: where the game is announced, and where one is set.
  const set = reminded[game.id] || [];
  const announced = kind === "coming" || watchMode(game, kind) === "coming";
  const offered = announced ? game.game_pass || [] : [];
  return SOURCE_PLATFORMS.filter((p) => set.includes(p) || offered.includes(p));
}

function watchNote(T, status) {
  // What being watched brings, with the lead time of the last call when it is known.
  const W = T.watch;
  const days = status?.watch_days;
  if (typeof days !== "number") return W.noteNone;
  if (days <= 0) return W.noteNone;
  return days === 1 ? W.noteOne : fill(W.note, { n: days });
}

function remindHtml(game, kind, T, remind = {}) {
  // The watch button, the reminder buttons and, when nobody would send the messages, a hint.
  // HTML, escaped. remind.reminded is { game id: [platforms with a reminder] } of every
  // watched game, from the watchlist sensor.
  const { reminded = {}, status = null, pending = [], error = "" } = remind;
  const R = T.remind;
  const W = T.watch;
  const watched = game.id in reminded;
  // What watching brings is said only once an automation is known to send it for the
  // platforms of the game (for a game on none of them, for any platform).
  const watching = status?.watchlist;
  const ours = (game.game_pass || []).filter((p) => watching && p in watching);
  const sent = watching
    ? (ours.length ? ours : Object.keys(watching)).some((p) => watching[p])
    : false;
  const watchRow =
    `<div class="remind-row"><button class="toggle" type="button" data-action="watch" ` +
    `aria-pressed="${watched}"${pending.includes("watch") ? " disabled" : ""}>` +
    `<ha-icon icon="${watched ? "mdi:bookmark" : "mdi:bookmark-outline"}"></ha-icon>` +
    `${esc(watched ? W.added : W.add)}</button>` +
    (watched && sent ? `<span class="remind-label">${esc(watchNote(T, status))}</span>` : "") +
    `</div>`;
  const platforms = remindPlatforms(game, kind, reminded);
  const set = reminded[game.id] || [];
  const buttons = platforms.map((platform) => {
    const on = set.includes(platform);
    const busy = pending.includes(platform);
    return (
      `<button class="toggle" type="button" data-action="remind" data-platform="${esc(platform)}" ` +
      `aria-pressed="${on}"${busy ? " disabled" : ""}>` +
      `<ha-icon icon="${on ? "mdi:bell-ring" : "mdi:bell-outline"}"></ha-icon>` +
      `${esc(T.platform[platform] || platform)}</button>`
    );
  });
  let hint = "";
  const listening = status?.listening;
  if (listening) {
    const silent = platforms.filter((p) => p in listening && !listening[p]);
    if (silent.length && status.outdated) {
      hint =
        `${esc(R.outdated)} <a href="${REPAIRS_PATH}" data-action="navigate">` +
        `${esc(R.repairs)}</a>`;
    } else if (silent.length) {
      // No automation for any platform, or only for some: then name the others.
      const none = Object.values(listening).every((value) => !value);
      const text = none ? R.missingAll : fill(R.missing, { platforms: platformNames(silent, T) });
      hint =
        `${esc(text)} <a href="${esc(BLUEPRINT_IMPORT)}" target="_blank" rel="noreferrer noopener">` +
        `${esc(R.setup)}</a>`;
    }
  }
  if (!hint && watched && watching && !sent) {
    // Watched, but no automation sends the departures; one hint is enough for both.
    hint = status.outdated
      ? `${esc(R.outdated)} <a href="${REPAIRS_PATH}" data-action="navigate">${esc(R.repairs)}</a>`
      : `${esc(W.missing)} <a href="${esc(BLUEPRINT_IMPORT)}" target="_blank" ` +
        `rel="noreferrer noopener">${esc(R.setup)}</a>`;
  }
  return (
    watchRow +
    (platforms.length
      ? `<div class="remind-row"><span class="remind-label">${esc(R.label)}</span>` +
        `${buttons.join("")}</div>`
      : "") +
    (error ? `<p class="note warn" role="alert">${esc(error)}</p>` : "") +
    (hint ? `<p class="note hint">${hint}</p>` : "")
  );
}

function dialogHtml(game, details, state, ctx) {
  const { kind, T, hass, showPlatforms, trailers } = ctx;
  const D = T.details;
  const slides = slidesHtml(game, details, T, trailers);
  const many = slides.length > 1;
  const media = slides.length
    ? `<div class="media"><div class="slides">${slides.join("")}</div>` +
      (many
        ? `<button class="nav prev" type="button" data-action="prev" aria-label="${esc(D.previous)}" disabled>` +
          `<ha-icon icon="mdi:chevron-left"></ha-icon></button>` +
          `<button class="nav next" type="button" data-action="next" aria-label="${esc(D.next)}">` +
          `<ha-icon icon="mdi:chevron-right"></ha-icon></button>` +
          `<span class="counter">1 / ${slides.length}</span>`
        : "") +
      `</div>`
    : "";

  const chips = [];
  const status = statusText(game, kind, T, hass);
  if (status) chips.push(`<span class="chip strong">${esc(status)}</span>`);
  if (game.day_one) chips.push(`<span class="chip strong">${esc(T.dayOne)}</span>`);
  const plan = neededPlan(game);
  if (plan) chips.push(planTag(plan, T, "chip"));
  if (game.cloud) chips.push(cloudTag(T, "chip"));
  if (game.ea_play) chips.push(`<span class="chip">EA Play</span>`);
  for (const genre of game.genres || []) chips.push(`<span class="chip">${esc(genre)}</span>`);

  const facts = [];
  const factHtml = (label, html) => {
    if (html) facts.push(`<dt>${esc(label)}</dt><dd>${html}</dd>`);
  };
  const fact = (label, value) => factHtml(label, value ? esc(value) : "");
  // Lists of names as small buttons, with an icon where there is one; tiers in the colours
  // of the plans.
  const pills = (names, cls = () => "chip", icons = {}) =>
    names.length
      ? `<span class="pills">${names
          .map(([key, name]) => `<span class="${cls(key)}">${iconHtml(icons[key])}${esc(name)}</span>`)
          .join("")}</span>`
      : "";
  if (game.rating) {
    const count = game.rating_count
      ? ` (${esc(fill(D.ratings, { n: formatNumber(game.rating_count, hass, 0) }))})`
      : "";
    factHtml(D.rating, `${ratingHtml(game.rating, hass, T)}${count}`);
  }
  if (showPlatforms && game.game_pass?.length) {
    factHtml(
      D.gamePass,
      pills(game.game_pass.map((p) => [p, T.platform[p] || p]), undefined, PLATFORM_ICONS),
    );
  }
  const tiers = [...(game.tiers || [])].sort(
    (a, b) => TIER_ORDER.indexOf(a) - TIER_ORDER.indexOf(b),
  );
  factHtml(
    D.plans,
    pills(
      tiers.map((t) => [t, TIER_NAMES[t] || t]),
      (t) => (t in TIER_NAMES ? `chip tier ${t}` : "chip"),
    ),
  );
  factHtml(
    D.platforms,
    pills((game.platforms || []).map((p) => [p, DEVICE_NAMES[p] || p]), undefined, DEVICE_ICONS),
  );
  fact(D.developer, details?.developer);
  fact(D.publisher, details?.publisher && details.publisher !== details.developer
    ? details.publisher : "");
  fact(D.released, game.release_date ? formatDate(game.release_date, hass) : "");
  fact(D.size, game.size_gb ? `${formatNumber(game.size_gb, hass)} GB` : "");
  fact(D.age, game.age_rating);
  fact(D.price, game.price_formatted);

  let text = "";
  if (state === "loading") text = `<p class="note">${esc(D.loading)}</p>`;
  else if (details?.description) {
    const long = details.description.length > 700;
    text =
      `<p class="description${long ? " clamped" : ""}">${esc(details.description)}</p>` +
      (long
        ? `<button class="button text more" type="button" data-action="more">${esc(D.more)}</button>`
        : "");
  }
  if (state === "error" || (state === "done" && details && !details.complete)) {
    text += `<p class="note">${esc(D.failed)}</p>`;
  }

  const url = safeUrl(details?.url) || safeUrl(game.url);
  const remind = remindHtml(game, kind, T, ctx.remind);
  return (
    `<div class="scroll">${media}<div class="body">` +
    `<h2 id="xgp-title">${esc(game.title)}</h2>` +
    (chips.length ? `<div class="chips">${chips.join("")}</div>` : "") +
    (remind ? `<div class="remind">${remind}</div>` : "") +
    (facts.length ? `<dl class="facts">${facts.join("")}</dl>` : "") +
    text +
    `</div></div>` +
    `<div class="actions">` +
    (url
      ? `<a class="button primary" href="${esc(url)}" target="_blank" rel="noreferrer noopener">` +
        `<ha-icon icon="mdi:open-in-new"></ha-icon>${esc(D.store)}</a>`
      : "") +
    `<button class="button text" type="button" data-action="close" autofocus>${esc(D.close)}</button>` +
    `</div>`
  );
}

const CARD_STYLE = `
  :host { display: block; }
  .games { padding: 8px; }
  .games.list { display: flex; flex-direction: column; gap: 2px; }
  .games.grid {
    display: grid; gap: 12px 10px;
    grid-template-columns: repeat(auto-fill, minmax(min(112px, 40%), 1fr));
  }
  button.game {
    all: unset; box-sizing: border-box; display: flex; align-items: center; gap: 12px;
    width: 100%; padding: 6px 8px; border-radius: 12px; cursor: pointer;
    color: var(--primary-text-color); -webkit-tap-highlight-color: transparent;
  }
  button.game:hover { background: var(--secondary-background-color); }
  button.game:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .cover {
    flex: none; width: 64px; height: 64px; border-radius: 8px; object-fit: cover;
    background: var(--secondary-background-color);
  }
  .cover.none { display: flex; align-items: center; justify-content: center;
    color: var(--secondary-text-color); }
  .text { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .title { font-weight: 500; line-height: 1.3; overflow-wrap: anywhere; }
  .details { color: var(--secondary-text-color); font-size: 0.875em; line-height: 1.35; }
  .details b { color: var(--primary-text-color); font-weight: 600; }
  .details.tags { display: flex; flex-wrap: wrap; align-items: center; gap: 3px 6px; }
  /* Plans in the colours Microsoft gives them on xbox.com; a theme can set its own. */
  .tier { color: #fff; }
  .tier.essential { background: var(--xgp-essential-color, #007db5); }
  .tier.premium { background: var(--xgp-premium-color, #d03a70); }
  .tier.pc_game_pass { background: var(--xgp-pc-game-pass-color, #665ca6); }
  .tier.ultimate { background: var(--xgp-ultimate-color, #107c10); }
  .tier.both {
    background: linear-gradient(90deg, var(--xgp-ultimate-color, #107c10),
      var(--xgp-pc-game-pass-color, #665ca6));
  }
  .tag.cloud, .chip.cloud { background: var(--xgp-cloud-color, #87ceeb); color: #0b3346; }
  /* As a box of its own: inline, ha-icon and its svg each move the icon, and it sits low. */
  .cloud ha-icon, .picon {
    --mdc-icon-size: 1.1em; display: inline-flex; margin-right: 3px; vertical-align: -0.2em;
  }
  /* Quieter in the lists than in the details: there they repeat on every line. Darker,
     not more transparent: on a light card that would fade the white text. */
  .tag {
    display: inline-block; white-space: nowrap; padding: 0 7px; border-radius: 8px;
    font-size: 0.92em; line-height: 1.55; font-weight: 500;
    filter: brightness(var(--xgp-tag-brightness, 0.8));
  }
  .rating, .platform { white-space: nowrap; }
  .picon { --mdc-icon-size: 1.15em; }
  .stars {
    position: relative; display: inline-block; line-height: 1;
    color: var(--disabled-text-color, rgba(127, 127, 127, 0.45));
  }
  .stars .on {
    position: absolute; left: 0; top: 0; overflow: hidden; white-space: nowrap;
    color: var(--xgp-star-color, #ffb900);
  }
  button.game.done .cover, button.game.done .title { opacity: 0.55; }
  .grid button.game { flex-direction: column; align-items: stretch; gap: 6px; padding: 4px; }
  .grid .cover { width: 100%; height: auto; aspect-ratio: 1; border-radius: 10px; }
  .grid .title, .grid .details:not(.tags, .meta) {
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden;
  }
  .grid .title { font-size: 0.92em; }
  .grid .details { font-size: 0.8em; }
  .grid .tag { white-space: normal; }
  .empty { margin: 8px; color: var(--secondary-text-color); }
  .games.grid > .empty { grid-column: 1 / -1; }
  /* Pages: the buttons at the top and the bottom right of the card. */
  .pager {
    display: flex; align-items: center; justify-content: flex-end; gap: 2px;
    padding: 4px 8px 0; color: var(--secondary-text-color); font-size: 0.875rem;
  }
  .pager.bottom { padding: 0 8px 4px; }
  .pager[hidden] { display: none; }
  .pager .page { margin-right: 6px; font-variant-numeric: tabular-nums; }
  .pager button {
    all: unset; box-sizing: border-box; display: inline-flex; align-items: center;
    justify-content: center; width: 40px; height: 40px; border-radius: 50%; cursor: pointer;
    color: var(--primary-text-color); -webkit-tap-highlight-color: transparent;
  }
  .pager button:hover { background: var(--secondary-background-color, rgba(127, 127, 127, 0.15)); }
  .pager button:focus-visible { outline: 2px solid var(--primary-color); }
  .pager button[disabled] { opacity: 0.35; cursor: default; background: none; }
  .games.loading { opacity: 0.5; transition: opacity 0.2s; }
  /* The bottom buttons bring the top of the card back into view, below the toolbar and the
     heading above the card. */
  ha-card { scroll-margin-top: calc(var(--header-height, 56px) + 64px); }
  /* In a card wide enough for two of them the list rows stand in columns, as many as fit, and
     wrap like text: no scrollbar of their own. A narrow card (a column of the view, a phone)
     keeps one column. */
  ha-card { container-type: inline-size; }
  @container (min-width: 640px) {
    /* 296 px: in a view 1920 px wide five columns, so a page of twenty is four rows. */
    .games.list {
      display: grid; gap: 2px 12px;
      grid-template-columns: repeat(auto-fill, minmax(296px, 1fr));
    }
    .games.list > .empty { grid-column: 1 / -1; }
  }

  dialog {
    box-sizing: border-box; width: min(1100px, calc(100vw - 48px));
    max-width: calc(100vw - 48px); max-height: calc(100dvh - 48px);
    padding: 0; border: none; overflow: hidden;
    border-radius: var(--ha-dialog-border-radius, 24px);
    background: var(--card-background-color, var(--ha-card-background, #fff));
    color: var(--primary-text-color);
    box-shadow: 0 12px 48px rgba(0, 0, 0, 0.45);
  }
  dialog[open] { display: flex; flex-direction: column; }
  dialog::backdrop { background: rgba(0, 0, 0, 0.62); }
  .scroll { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; }
  .media { position: relative; background: #000; }
  .slides {
    display: flex; overflow-x: auto; scroll-snap-type: x mandatory; scroll-behavior: smooth;
    scrollbar-width: none;
  }
  .slides::-webkit-scrollbar { display: none; }
  .slide {
    flex: 0 0 100%; margin: 0; scroll-snap-align: center; aspect-ratio: 16 / 9;
    max-height: 62dvh; display: flex; align-items: center; justify-content: center;
  }
  .slide img, .slide video { width: 100%; height: 100%; object-fit: contain; display: block; }
  .slide { position: relative; }
  .slide-note {
    position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); margin: 0;
    max-width: 80%; padding: 8px 14px; border-radius: 8px; text-align: center;
    background: rgba(0, 0, 0, 0.72); color: #fff;
  }
  .nav {
    all: unset; position: absolute; top: 50%; transform: translateY(-50%);
    width: 44px; height: 44px; border-radius: 50%; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    background: rgba(0, 0, 0, 0.55); color: #fff;
  }
  .play {
    all: unset; position: absolute; inset: 0; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
  }
  .play span {
    width: 72px; height: 72px; border-radius: 50%; display: flex; align-items: center;
    justify-content: center; background: rgba(0, 0, 0, 0.6); color: #fff;
  }
  .play ha-icon { --mdc-icon-size: 46px; }
  .play:hover span { background: rgba(0, 0, 0, 0.78); }
  .play:focus-visible span { outline: 2px solid #fff; outline-offset: 2px; }
  .nav:focus-visible { outline: 2px solid #fff; }
  .nav[disabled] { opacity: 0; pointer-events: none; }
  .nav.prev { left: 10px; }
  .nav.next { right: 10px; }
  .counter {
    position: absolute; right: 12px; bottom: 10px; padding: 2px 10px; border-radius: 12px;
    background: rgba(0, 0, 0, 0.55); color: #fff; font-size: 0.8em;
  }
  .body { padding: 20px 24px 8px; }
  h2 { margin: 0 0 10px; font-size: 1.5em; line-height: 1.25; font-weight: 500; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 14px; }
  .chip {
    padding: 4px 10px; border-radius: 16px; font-size: 0.85em;
    background: var(--secondary-background-color);
  }
  .chip.strong { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .chip.tier, .chip.cloud { font-weight: 500; }
  .pills { display: flex; flex-wrap: wrap; gap: 4px 6px; }
  .pills .chip { padding: 2px 9px; font-size: 0.92em; }
  .remind-row + .remind-row { margin-top: 10px; }
  .remind { margin: 0 0 14px; }
  .remind-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .remind-label { color: var(--secondary-text-color); font-size: 0.92em; margin-right: 2px; }
  button.toggle {
    all: unset; box-sizing: border-box; cursor: pointer; display: inline-flex;
    align-items: center; gap: 6px; min-height: 40px; padding: 6px 14px; border-radius: 20px;
    border: 1px solid var(--divider-color); color: var(--primary-text-color); font-size: 0.92em;
    -webkit-tap-highlight-color: transparent;
  }
  button.toggle:hover { background: var(--secondary-background-color); }
  button.toggle[aria-pressed="true"] {
    background: var(--primary-color); border-color: var(--primary-color);
    color: var(--text-primary-color, #fff);
  }
  button.toggle[disabled] { opacity: 0.6; cursor: progress; }
  button.toggle:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  button.toggle ha-icon { --mdc-icon-size: 18px; }
  .note.hint { font-style: normal; margin: 10px 0 0; line-height: 1.45; }
  .note.hint a { color: var(--primary-color); font-weight: 500; }
  .note.warn { font-style: normal; color: var(--error-color, #db4437); }
  .facts {
    display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 4px 16px;
    align-items: baseline; margin: 0 0 14px; font-size: 0.92em;
  }
  .facts dt { color: var(--secondary-text-color); }
  .facts dd { margin: 0; overflow-wrap: anywhere; }
  /* Every value starts at the same edge, the buttons with their box: a fine edge shows where
     the grey ones start, which their background alone hardly does on dark themes. */
  .facts .chip:not(.tier) { box-shadow: inset 0 0 0 1px var(--divider-color); }
  .description { white-space: pre-line; line-height: 1.5; margin: 0 0 6px; }
  .description.clamped {
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 8; overflow: hidden;
  }
  .note { color: var(--secondary-text-color); font-style: italic; margin: 6px 0; }
  .actions {
    flex: none; display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px;
    padding: 12px 24px 16px; border-top: 1px solid var(--divider-color);
  }
  .button {
    all: unset; box-sizing: border-box; cursor: pointer; display: inline-flex;
    align-items: center; gap: 8px; padding: 10px 18px; border-radius: 20px; font-weight: 500;
  }
  .button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .button.text { color: var(--primary-color); }
  .button.more { padding: 6px 0; }
  .button ha-icon { --mdc-icon-size: 18px; }

  @media (max-width: 600px) {
    dialog {
      width: 100vw; max-width: 100vw; height: 100dvh; max-height: 100dvh; margin: 0;
      border-radius: 0;
    }
    .body { padding: 16px 16px 8px; }
    .actions { padding: 10px 16px calc(10px + env(safe-area-inset-bottom)); }
  }
  /* Landscape screens: pictures on the left, text on the right, so the text stays in view. */
  @media (orientation: landscape) and (min-width: 900px),
    (orientation: landscape) and (max-height: 540px) {
    .scroll { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); }
    .media { position: sticky; top: 0; align-self: start; }
  }
  /* Phones held sideways: the whole screen. */
  @media (orientation: landscape) and (max-height: 540px) {
    dialog {
      width: 100vw; max-width: 100vw; height: 100dvh; max-height: 100dvh; margin: 0;
      border-radius: 0;
    }
    .slide { max-height: calc(100dvh - 70px); }
    .actions { padding: 8px 16px calc(8px + env(safe-area-inset-bottom)); }
  }
  /* Large screens and TVs: larger, so it reads from a distance. */
  @media (min-width: 1800px) {
    dialog { width: min(1500px, 80vw); max-width: 80vw; font-size: 1.12em; }
  }
  @media (min-width: 2400px) {
    dialog { width: min(2400px, 72vw); max-width: 72vw; font-size: 1.5em; }
    .nav { width: 60px; height: 60px; }
  }
`;

/* --- game list card: element ----------------------------------------------------- */

// Microsoft's trailers are HLS streams of fMP4 parts with a separate audio track. Apple's
// WebKit plays them itself; Chromium-based browsers (Chrome, Edge, Android, the Companion
// app) claim HLS support but refuse these streams, so they get hls.js, which plays them
// through Media Source Extensions. hls.js ships with the integration (frontend/vendor) and
// is loaded only when a game with a trailer is opened. The path follows STRATEGY_URL in
// const.py; the file ends in .js, which every server sends as JavaScript (a module needs that).
const HLS_URL = "/xbox_game_pass_frontend/vendor/hls.min.js?v=1.7.5";

let trailerMode;
function trailerPlayback() {
  if (trailerMode === undefined) {
    trailerMode = "none";
    try {
      const native = Boolean(
        document.createElement("video").canPlayType("application/vnd.apple.mpegurl"),
      );
      const apple = /Apple/.test(navigator.vendor || "");
      const mse = "MediaSource" in window || "ManagedMediaSource" in window;
      if (native && apple) trailerMode = "native";
      else if (mse) trailerMode = "hlsjs";
      else if (native) trailerMode = "native";
    } catch (err) {
      trailerMode = "none";
    }
  }
  return trailerMode;
}

let hlsModule;
function loadHls() {
  if (!hlsModule) {
    hlsModule = import(HLS_URL).then(
      (module) => module.default,
      (err) => {
        hlsModule = undefined; // try again with the next dialog
        throw err;
      },
    );
  }
  return hlsModule;
}

// Details already fetched in this browser tab, by game id.
const detailsCache = new Map();
const DETAILS_CACHE_SIZE = 60;
// Which platforms have an automation that sends reminders; asked again after a while.
const statusCache = new Map();
const STATUS_MAX_AGE = 30000;

class XboxGamePassGamesCard extends HTMLElement {
  constructor() {
    super();
    this._config = undefined;
    this._hass = undefined;
    this._stateObj = undefined;
    this._reminderObj = undefined;
    this._reminderLookup = { entities: undefined, entryId: undefined, entityId: null };
    this._games = [];
    this._current = null;
    this._slide = 0;
    this._target = null;
    this._frame = 0;
    this._players = new Set();
    this._remind = { status: null, pending: [], error: "", override: null };
    this._paging = undefined;
    this._resetPaging();
    this._focusPager = null;
  }

  disconnectedCallback() {
    this._stopTrailers();
  }

  connectedCallback() {
    this._build();
  }

  _build() {
    if (this.shadowRoot) return;
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML =
      `<style>${CARD_STYLE}</style><ha-card><div class="pager top" hidden></div>` +
      `<div class="games"></div><div class="pager bottom" hidden></div></ha-card>` +
      `<dialog aria-labelledby="xgp-title"></dialog>`;
    this._list = this.shadowRoot.querySelector(".games");
    this._card = this.shadowRoot.querySelector("ha-card");
    this._pagers = [...this.shadowRoot.querySelectorAll(".pager")];
    this._dialog = this.shadowRoot.querySelector("dialog");
    this._list.addEventListener("click", (ev) => {
      const button = ev.target.closest("button.game");
      if (button) this._open(Number(button.dataset.index));
    });
    for (const pager of this._pagers) {
      pager.addEventListener("click", (ev) => {
        const button = ev.target.closest("button[data-step]");
        if (button && !button.disabled) {
          this._turn(Number(button.dataset.step), pager.classList.contains("bottom"));
        }
      });
    }
    this._dialog.addEventListener("click", (ev) => this._onDialogClick(ev));
    this._dialog.addEventListener("keydown", (ev) => this._onDialogKey(ev));
    this._dialog.addEventListener("close", () => this._onDialogClose());
    this._render();
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("entity is required");
    this._config = { layout: "list", ...config };
    this._stateObj = undefined;
    this._resetPaging();
    this._render();
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    const stateObj = hass.states[this._config?.entity];
    const reminderObj = this._config ? hass.states[this._reminderEntity()] : undefined;
    const sameLanguage = previous && languageOf(previous) === languageOf(hass);
    if (sameLanguage && stateObj === this._stateObj && reminderObj === this._reminderObj) return;
    if (reminderObj !== this._reminderObj) this._remind.override = null;
    if (stateObj !== this._stateObj) this._onListChange(stateObj);
    this._render();
    this._renderRemind();
  }

  get hass() {
    return this._hass;
  }

  getCardSize() {
    return Math.max(2, Math.min(10, this._games.length + 1));
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _kind() {
    if (this._config.kind && TEXT.en.emptyList[this._config.kind]) return this._config.kind;
    const info = this._hass ? gamePassInfo(this._hass, this._config.entity) : null;
    return KIND_BY_KEY[info?.key] || "new";
  }

  _showPlatforms() {
    if (this._config.show_platforms !== undefined) return Boolean(this._config.show_platforms);
    const info = this._hass ? gamePassInfo(this._hass, this._config.entity) : null;
    return info?.platform === "all";
  }

  _entryId() {
    return this._hass ? gamePassInfo(this._hass, this._config.entity)?.entryId : undefined;
  }

  /* --- pages --- */

  _pageSize() {
    return Math.max(0, Math.floor(Number(this._config?.page_size) || 0));
  }

  _resetPaging(filters = null) {
    // A new request number drops the answer of one still on its way.
    const request = (this._paging?.request || 0) + 1;
    this._paging = {
      page: 0, games: null, request, loading: false, stale: false, failedPage: -1, filters,
    };
  }

  _onListChange(stateObj) {
    // Other filters start on the first page; new data keeps the page and loads it again.
    const a = stateObj?.attributes || {};
    const filters = JSON.stringify([a.genre ?? null, a.platform ?? null, a.cloud_only ?? null]);
    if (filters !== this._paging.filters) {
      this._resetPaging(filters);
    } else if (this._paging.page > 0) {
      this._paging.stale = true;
      this._paging.failedPage = -1;
    }
  }

  _page(stateObj, games, kind) {
    // { shown, page, pages } of the list: all of it without page_size; otherwise one page,
    // taken from the sensor while it holds it, else asked for (the recommendations hold the
    // first page in the sensor and count all that match in its state).
    const limit = Math.max(0, Math.floor(Number(this._config.limit) || 0));
    const size = this._pageSize();
    if (!size) return { shown: limit ? games.slice(0, limit) : games, page: 0, pages: 1 };
    let total = games.length;
    if (kind === "recommendations") total = Math.max(total, Number(stateObj.state) || 0);
    if (limit) total = Math.min(total, limit);
    const pages = Math.max(1, Math.ceil(total / size));
    const paging = this._paging;
    paging.page = Math.min(paging.page, pages - 1);
    const start = paging.page * size;
    const end = Math.min(start + size, total);
    if (end <= games.length) {
      return { shown: games.slice(start, end), page: paging.page, pages };
    }
    const have = paging.games?.page === paging.page;
    if ((!have || paging.stale) && !paging.loading && paging.failedPage !== paging.page) {
      this._loadPage(paging.page, start, end - start);
    }
    const failed = !have && paging.failedPage === paging.page;
    // While a page loads, the one shown before stays, dimmed (at first the sensor's games).
    let shown = have ? paging.games.list : this._games.length ? this._games : games.slice(0, size);
    if (failed) shown = [];
    return { shown, page: paging.page, pages, failed };
  }

  async _loadPage(page, offset, limit) {
    const paging = this._paging;
    const request = ++paging.request;
    Object.assign(paging, { loading: true, stale: false, failedPage: -1 });
    const message = { type: `${DOMAIN}/recommendations`, offset, limit };
    const entryId = this._entryId();
    if (entryId) message.entry_id = entryId;
    let list = null;
    try {
      const result = await this._hass.callWS(message);
      list = Array.isArray(result?.games) ? result.games : [];
    } catch (err) {
      list = null;
    }
    if (request !== this._paging.request) return;
    this._paging.loading = false;
    if (list) this._paging.games = { page, list };
    else this._paging.failedPage = page;
    this._render();
  }

  _turn(step, fromBottom) {
    const paging = this._paging;
    paging.page = Math.max(0, paging.page + step);
    paging.failedPage = -1;
    this._focusPager = { bottom: fromBottom, step };
    this._render();
    this._list.scrollLeft = 0;
    // From the bottom buttons the new page starts above: back to the top of the card.
    if (fromBottom && this._card.getBoundingClientRect().top < 0) {
      this._card.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  }

  _renderPager(page, pages, T) {
    const P = T.pager;
    for (const pager of this._pagers) {
      const bottom = pager.classList.contains("bottom");
      const html = pages < 2
        ? ""
        : `<span class="page"${bottom ? "" : ' aria-live="polite"'}>` +
          `${esc(fill(P.page, { page: page + 1, pages }))}</span>` +
          `<button type="button" data-step="-1" aria-label="${esc(P.previous)}"` +
          `${page === 0 ? " disabled" : ""}><ha-icon icon="mdi:chevron-left"></ha-icon></button>` +
          `<button type="button" data-step="1" aria-label="${esc(P.next)}"` +
          `${page >= pages - 1 ? " disabled" : ""}><ha-icon icon="mdi:chevron-right"></ha-icon></button>`;
      pager.hidden = !html;
      // Rewritten only when it changes, so a button keeps its focus.
      if (pager._html !== html) {
        pager.innerHTML = html;
        pager._html = html;
      }
      const focus = this._focusPager;
      if (focus && focus.bottom === bottom && html) {
        const buttons = [...pager.querySelectorAll("button[data-step]")];
        const wanted = buttons.find((b) => Number(b.dataset.step) === focus.step && !b.disabled)
          || buttons.find((b) => !b.disabled);
        wanted?.focus({ preventScroll: true });
      }
    }
    this._focusPager = null;
  }

  _reminderEntity() {
    // The reminders sensor of the card's entry; looked up again when the registry changes.
    const lookup = this._reminderLookup;
    const entryId = this._entryId();
    if (lookup.entities !== this._hass?.entities || lookup.entryId !== entryId) {
      lookup.entities = this._hass?.entities;
      lookup.entryId = entryId;
      lookup.entityId = this._hass ? gamePassEntities(this._hass, entryId)?.all?.reminders || null : null;
    }
    return lookup.entityId;
  }

  _reminded() {
    // { game id: [platforms with a reminder] } of every watched game, from the watchlist
    // sensor, with the answer of the last change.
    const games = this._hass?.states[this._reminderEntity()]?.attributes?.games;
    const reminded = {};
    for (const game of Array.isArray(games) ? games : []) reminded[game.id] = game.reminders || [];
    const override = this._remind.override;
    if (override?.watched === false) delete reminded[override.id];
    else if (override) reminded[override.id] = override.platforms;
    return reminded;
  }

  _plan() {
    // The plan of the entry, which the watchlist sensor tells.
    return this._hass?.states[this._reminderEntity()]?.attributes?.plan || "";
  }

  _remindContext() {
    const { status, pending, error } = this._remind;
    return { reminded: this._reminded(), status, pending, error };
  }

  _renderRemind() {
    // Only the reminder part of an open dialog: the carousel and trailers stay as they are.
    if (!this._current || !this._dialog?.open) return;
    const block = this._dialog.querySelector(".remind");
    if (!block) return;
    const active = this.shadowRoot.activeElement?.dataset || {};
    const { game, kind } = this._current;
    block.innerHTML = remindHtml(game, kind, texts(this._hass), this._remindContext());
    const again = active.platform
      ? block.querySelector(`[data-platform="${active.platform}"]`)
      : active.action === "watch" ? block.querySelector('[data-action="watch"]') : null;
    again?.focus({ preventScroll: true });
  }

  async _loadRemindStatus() {
    const entryId = this._entryId() || "";
    const cached = statusCache.get(entryId);
    if (cached && Date.now() - cached.at < STATUS_MAX_AGE) {
      this._remind.status = cached.value;
      return;
    }
    const message = { type: `${DOMAIN}/reminder_status` };
    if (entryId) message.entry_id = entryId;
    try {
      const value = await this._hass.callWS(message);
      statusCache.set(entryId, { at: Date.now(), value });
      this._remind.status = value;
    } catch (err) {
      this._remind.status = null;
    }
  }

  async _toggleReminder(platform) {
    const game = this._current?.game;
    if (!game || this._remind.pending.includes(platform)) return;
    const enabled = !(this._reminded()[game.id] || []).includes(platform);
    const T = texts(this._hass);
    this._remind.pending = [...this._remind.pending, platform];
    this._remind.error = "";
    this._renderRemind();
    const message = { type: `${DOMAIN}/set_reminder`, game_id: game.id, platform, enabled };
    const entryId = this._entryId();
    if (entryId) message.entry_id = entryId;
    try {
      const result = await this._hass.callWS(message);
      // A reminder puts the game on the watchlist; taking it away leaves it there.
      this._remind.override = {
        id: game.id, platforms: result.reminders || [], watched: result.watched !== false,
      };
    } catch (err) {
      this._remind.error = err?.code === "not_coming"
        ? fill(T.remind.notComing, { platform: T.platform[platform] || platform })
        : T.remind.failed;
    }
    this._remind.pending = this._remind.pending.filter((p) => p !== platform);
    if (this._current?.game !== game) return;
    this._render();
    this._renderRemind();
  }

  async _toggleWatch() {
    const game = this._current?.game;
    if (!game || this._remind.pending.includes("watch")) return;
    const enabled = !(game.id in this._reminded());
    this._remind.pending = [...this._remind.pending, "watch"];
    this._remind.error = "";
    this._renderRemind();
    const message = { type: `${DOMAIN}/set_watch`, game_id: game.id, enabled };
    const entryId = this._entryId();
    if (entryId) message.entry_id = entryId;
    try {
      const result = await this._hass.callWS(message);
      this._remind.override = {
        id: game.id, platforms: result.reminders || [], watched: Boolean(result.watched),
      };
    } catch (err) {
      this._remind.error = texts(this._hass).watch.failed;
    }
    this._remind.pending = this._remind.pending.filter((p) => p !== "watch");
    if (this._current?.game !== game) return;
    this._render();
    this._renderRemind();
  }

  _render() {
    if (!this.shadowRoot || !this._config || !this._hass) return;
    const T = texts(this._hass);
    const stateObj = this._hass.states[this._config.entity];
    this._stateObj = stateObj;
    this._reminderObj = this._hass.states[this._reminderEntity()];
    this._card.header = this._config.title || "";
    const layout = this._config.layout === "grid" ? "grid" : "list";
    this._list.className = `games ${layout}`;
    if (!stateObj || stateObj.state === "unavailable" || !Array.isArray(stateObj.attributes.games)) {
      this._games = [];
      this._renderPager(0, 1, T);
      this._list.innerHTML = `<p class="empty">${esc(T.unavailable)}</p>`;
      return;
    }
    const kind = this._kind();
    const { shown, page, pages, failed } = this._page(stateObj, stateObj.attributes.games, kind);
    this._games = shown;
    this._list.classList.toggle("loading", this._paging.loading);
    this._list.setAttribute("aria-busy", String(this._paging.loading));
    this._renderPager(page, pages, T);
    if (failed) {
      this._list.innerHTML = `<p class="empty">${esc(T.pager.failed)}</p>`;
      return;
    }
    if (!this._games.length) {
      const weeks = stateObj.attributes.window_weeks ?? "";
      this._list.innerHTML = `<p class="empty">${esc(fill(T.emptyList[kind], { weeks }))}</p>`;
      return;
    }
    this._list.innerHTML = listHtml(this._games, kind, T, this._hass, {
      showPlatforms: this._showPlatforms(),
      reminded: this._reminded(),
      plan: this._plan(),
    });
  }

  async _open(index) {
    const game = this._games[index];
    if (!game || !this._hass) return;
    this._current = { game, kind: this._kind(), showPlatforms: this._showPlatforms() };
    this._remind = { status: null, pending: [], error: "", override: null };
    const cached = detailsCache.get(game.id);
    this._renderDialog(cached || null, cached ? "done" : "loading");
    if (!this._dialog.open) this._dialog.showModal();
    // Every game can be watched: the status says whether anything sends the messages.
    this._loadRemindStatus().then(() => this._renderRemind());
    if (cached) return;
    const message = { type: `${DOMAIN}/game_details`, game_id: game.id };
    const info = gamePassInfo(this._hass, this._config.entity);
    if (info?.entryId) message.entry_id = info.entryId;
    let details = null;
    let state = "done";
    try {
      details = await this._hass.callWS(message);
      if (details?.complete) {
        detailsCache.set(game.id, details);
        if (detailsCache.size > DETAILS_CACHE_SIZE) {
          detailsCache.delete(detailsCache.keys().next().value);
        }
      }
    } catch (err) {
      state = "error";
    }
    if (this._current?.game !== game || !this._dialog.open) return;
    this._renderDialog(details, state);
  }

  _renderDialog(details, state) {
    const { game, kind, showPlatforms } = this._current;
    const hadFocus = this._dialog.open && this.shadowRoot.activeElement !== null;
    this._stopTrailers();
    this._dialog.innerHTML = dialogHtml(game, details, state, {
      kind,
      T: texts(this._hass),
      hass: this._hass,
      showPlatforms,
      trailers: trailerPlayback(),
      remind: this._remindContext(),
    });
    this._attachTrailers();
    this._slide = 0;
    this._target = null;
    const slides = this._dialog.querySelector(".slides");
    if (slides) {
      slides.addEventListener("scroll", () => this._onScroll(), { passive: true });
      // A swipe or wheel takes over from a step that is still gliding.
      const forget = () => {
        this._target = null;
      };
      slides.addEventListener("scrollend", forget);
      slides.addEventListener("pointerdown", forget, { passive: true });
      slides.addEventListener("wheel", forget, { passive: true });
    }
    if (hadFocus || (this._dialog.open && !this.shadowRoot.activeElement)) {
      // The new content replaced the focused button; keep keys working in the dialog.
      this._dialog.querySelector('[data-action="close"]')?.focus({ preventScroll: true });
    }
  }

  _slides() {
    return this._dialog.querySelector(".slides");
  }

  _step(delta) {
    const slides = this._slides();
    if (!slides) return;
    const count = slides.children.length;
    // While the slides still glide, the shown slide is the old one: count on from where
    // the last step goes, so quick clicks and key presses are not lost.
    const from = this._target ?? this._slide;
    const target = Math.min(count - 1, Math.max(0, from + delta));
    this._target = target;
    slides.scrollTo({ left: target * slides.clientWidth });
  }

  _onScroll() {
    if (this._frame) return;
    this._frame = requestAnimationFrame(() => {
      this._frame = 0;
      const slides = this._slides();
      if (!slides || !slides.clientWidth) return;
      const count = slides.children.length;
      const index = Math.min(count - 1, Math.round(slides.scrollLeft / slides.clientWidth));
      if (index === this._target) this._target = null;
      if (index === this._slide) return;
      this._slide = index;
      const counter = this._dialog.querySelector(".counter");
      if (counter) counter.textContent = `${index + 1} / ${count}`;
      const prev = this._dialog.querySelector(".nav.prev");
      const next = this._dialog.querySelector(".nav.next");
      if (prev) prev.disabled = index === 0;
      if (next) next.disabled = index === count - 1;
      slides.querySelectorAll("video").forEach((video) => {
        if (video.closest(".slide") !== slides.children[index]) video.pause();
      });
    });
  }

  _onDialogClick(ev) {
    if (ev.target === this._dialog) {
      // A click on the backdrop, outside the dialog's box.
      this._dialog.close();
      return;
    }
    const button = ev.target.closest("[data-action]");
    if (!button) return;
    const action = button.dataset.action;
    if (action === "close") this._dialog.close();
    else if (action === "remind") this._toggleReminder(button.dataset.platform);
    else if (action === "watch") this._toggleWatch();
    else if (action === "navigate") {
      // A page of Home Assistant itself: navigate inside the app, without a reload.
      ev.preventDefault();
      this._dialog.close();
      window.history.pushState(null, "", button.getAttribute("href"));
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    } else if (action === "prev") this._step(-1);
    else if (action === "next") this._step(1);
    else if (action === "play") this._playTrailer(button);
    else if (action === "more") {
      const text = this._dialog.querySelector(".description");
      const open = text.classList.toggle("clamped") === false;
      button.textContent = open ? texts(this._hass).details.less : texts(this._hass).details.more;
    }
  }

  _onDialogKey(ev) {
    if (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight") return;
    if (ev.target instanceof HTMLVideoElement) return;
    ev.preventDefault();
    this._step(ev.key === "ArrowLeft" ? -1 : 1);
  }

  _onDialogClose() {
    this._dialog.querySelectorAll("video").forEach((video) => video.pause());
    this._stopTrailers();
    this._dialog.innerHTML = "";
    this._current = null;
  }

  async _attachTrailers() {
    // hls.js loads with the dialog, so that a tap on play starts the trailer at once; the
    // trailers themselves load only when they are played.
    const videos = [...this._dialog.querySelectorAll("video[data-hls]")];
    if (!videos.length) return;
    let Hls;
    try {
      Hls = await loadHls();
    } catch (err) {
      videos.forEach((video) => this._trailerFailed(video));
      return;
    }
    if (!Hls.isSupported()) videos.forEach((video) => this._trailerFailed(video));
  }

  async _playTrailer(button) {
    const video = button.closest(".slide")?.querySelector("video[data-hls]");
    if (!video || video.dataset.started) return;
    video.dataset.started = "true";
    video.controls = true;
    // The button had the focus: hand it to the video, so keys keep working in the dialog.
    const focused = this.shadowRoot.activeElement === button;
    button.remove();
    if (focused) video.focus({ preventScroll: true });
    let Hls;
    try {
      Hls = await loadHls();
    } catch (err) {
      this._trailerFailed(video);
      return;
    }
    // The dialog may have closed or changed while hls.js was loading.
    if (!video.isConnected) return;
    if (!Hls.isSupported()) {
      this._trailerFailed(video);
      return;
    }
    const hls = new Hls({ capLevelToPlayerSize: true, enableWorker: false });
    hls.on(Hls.Events.ERROR, (event, data) => {
      if (!data.fatal) return;
      hls.destroy();
      this._players.delete(hls);
      this._trailerFailed(video);
    });
    hls.loadSource(video.dataset.hls);
    hls.attachMedia(video);
    this._players.add(hls);
    // The tap allows sound; should a browser still refuse, its own play button is there now.
    video.play().catch(() => {});
  }

  _stopTrailers() {
    for (const hls of this._players) hls.destroy();
    this._players.clear();
  }

  _trailerFailed(video) {
    const slide = video.closest(".slide");
    if (!slide || slide.querySelector(".slide-note")) return;
    video.controls = false;
    slide.querySelector(".play")?.remove();
    const note = document.createElement("p");
    note.className = "slide-note";
    note.textContent = texts(this._hass).details.trailerFailed;
    slide.append(note);
  }

  static getStubConfig(hass) {
    let entity = "";
    for (const entityId of Object.keys(hass?.entities || {})) {
      const info = gamePassInfo(hass, entityId);
      if (info?.key !== "new_games") continue;
      if (!entity || info.platform === "all") entity = entityId;
    }
    return { entity };
  }

  static getConfigForm() {
    const language = (document.documentElement.lang || "en").split("-")[0];
    const F = (TEXT[language] || TEXT.en).form;
    return {
      schema: [
        {
          name: "entity",
          required: true,
          selector: { entity: { filter: { integration: DOMAIN, domain: "sensor" } } },
        },
        {
          type: "grid",
          name: "",
          schema: [
            {
              name: "layout",
              selector: {
                select: {
                  mode: "dropdown",
                  options: [
                    { value: "list", label: F.list },
                    { value: "grid", label: F.grid },
                  ],
                },
              },
            },
            { name: "limit", selector: { number: { min: 1, max: 50, mode: "box" } } },
            { name: "page_size", selector: { number: { min: 1, max: 50, mode: "box" } } },
          ],
        },
        { name: "show_platforms", selector: { boolean: {} } },
        { name: "title", selector: { text: {} } },
      ],
      computeLabel: (schema) => F[schema.name],
    };
  }
}

/* --- footer card: links to support the project ---------------------------------- */

// Octicons' heart-fill (MIT, GitHub Inc.), as on the button of the README.
const HEART =
  "M7.655 14.916v-.001h-.002l-.006-.003-.018-.01a22.066 22.066 0 0 1-3.744-2.584C2.045 " +
  "10.731 0 8.35 0 5.5 0 2.836 2.086 1 4.25 1 5.797 1 7.153 1.802 8 3.02 8.847 1.802 10.203 " +
  "1 11.75 1 13.914 1 16 2.836 16 5.5c0 2.85-2.044 5.231-3.886 6.818a22.094 22.094 0 0 " +
  "1-3.433 2.48 20.11 20.11 0 0 1-.31.17l-.018.01-.008.004a.75.75 0 0 1-.69 0Z";

function supportHtml(T) {
  // The two buttons of the README, drawn here: the dashboard loads nothing from other sites.
  const link = (key, icon) =>
    `<a class="sponsor ${key}" href="${SUPPORT_LINKS[key]}" target="_blank" ` +
    `rel="noreferrer noopener">${icon}${esc(T.support[key])}</a>`;
  return (
    `<div class="support">` +
    link("github", `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="${HEART}"/></svg>`) +
    link("kofi", `<ha-icon icon="mdi:coffee" aria-hidden="true"></ha-icon>`) +
    `</div>`
  );
}

const SUPPORT_STYLE = `
  :host { display: block; }
  .support {
    display: flex; flex-wrap: wrap; justify-content: center; align-items: center;
    gap: 10px 12px; padding: 18px 8px 6px; border-top: 1px solid var(--divider-color);
  }
  .sponsor {
    box-sizing: border-box; display: inline-flex; align-items: center; gap: 8px;
    height: 30px; padding: 0 14px 0 12px; border-radius: 8px; white-space: nowrap;
    color: #202020; text-decoration: none; font-size: 15px; font-weight: 600; line-height: 1;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial,
      sans-serif;
  }
  .sponsor:hover { filter: brightness(1.07); }
  .sponsor:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .github { background: #ea4aaa; }
  .github svg { width: 19px; height: 19px; fill: #fff; }
  .kofi { background: #72a4f2; }
  .kofi ha-icon { --mdc-icon-size: 20px; color: #fff; }
`;

class XboxGamePassSupportCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
  }

  set hass(hass) {
    const T = texts(hass);
    if (this._texts === T) return; // drawn once per language
    this._texts = T;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>${SUPPORT_STYLE}</style>${supportHtml(T)}`;
  }

  getCardSize() {
    return 1;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto" };
  }
}

// Building blocks, for the tests of this file.
XboxGamePassGamesCard.render = {
  listHtml, dialogHtml, detailParts, statusText, remindHtml, remindPlatforms, neededPlan, sized,
  esc, texts, supportHtml,
};

/* --- registration ---------------------------------------------------------------- */

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, XboxGamePassGamesCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: "Xbox Game Pass games",
    description:
      "A list or cover grid of Game Pass games; a click opens screenshots and details.",
    preview: true,
    documentationURL: "https://github.com/DarthSonic/ha-game-pass#dashboard",
  });
}

if (!customElements.get(SUPPORT_TYPE)) {
  // Not in the card picker: it is the footer of the dashboard.
  customElements.define(SUPPORT_TYPE, XboxGamePassSupportCard);
}

if (!customElements.get("ll-strategy-dashboard-xbox-game-pass")) {
  customElements.define("ll-strategy-dashboard-xbox-game-pass", XboxGamePassDashboardStrategy);
  window.customStrategies = window.customStrategies || [];
  window.customStrategies.push({
    type: "xbox-game-pass",
    strategyType: "dashboard",
    name: "Xbox Game Pass",
    description:
      "New, coming and leaving games per platform, recommendations and, if set up, your Xbox.",
    documentationURL: "https://github.com/DarthSonic/ha-game-pass#dashboard",
  });
}
