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
 *   search: false                 leave out the search page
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
 *
 * Search card:
 *   type: custom:xbox-game-pass-search
 *   entity: sensor.game_pass_overall_recommendations   a sensor of the Game Pass entry
 *   layout: list | grid
 *   title: Search
 * Searches the whole catalog by title, developer and publisher, with filters that each take
 * several values. What is chosen is kept in the browser, per device.
 */

const DOMAIN = "xbox_game_pass";
const PLATFORMS = ["console", "pc", "ea_play", "ubisoft", "all"];
const SOURCE_PLATFORMS = ["console", "pc", "ea_play", "ubisoft"];
const MAX_GAMERS = 6;
const CARD_TYPE = "xbox-game-pass-games";
const SEARCH_TYPE = "xbox-game-pass-search";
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
    views: { new: "New", upcoming: "Coming & going", discover: "Discover", xbox: "My Xbox", search: "Search" },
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
      newOne: "No new games in the last week.",
      coming: "Nothing announced right now.",
      leaving: "No game is leaving soon.",
      popular: "No list right now.",
      recommendations: "No game matches these filters.",
      search: "No game fits this search and these filters.",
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
    oneDayLeft: "1 day left",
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
      ratingsOne: "1 rating",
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
      anchor: "Sensor of the Game Pass entry",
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
    search: {
      label: "Search the catalog",
      placeholder: "Title, developer or publisher",
      clear: "Clear the search",
      filters: "Filters",
      reset: "Reset filters",
      remove: "Remove filter {value}",
      sort: "Sort by",
      sorts: { title: "Title", rating: "Rating", added: "Latest on Game Pass", released: "Release date" },
      groups: {
        platform: "Platform", status: "Status", plan: "Plan", genre: "Genre", year: "Release year",
        flags: "Features",
      },
      available: "Playable now",
      free: "Free",
      noRating: "No rating",
      narrow: "Narrow the list",
      showAll: "Show all {n}",
      showFewer: "Show fewer",
      showResults: "Show results ({n})",
      results: "{n} games",
      resultsOne: "1 game",
      partialOff:
        "Only the games of the lists are found: the option “Load details of the whole catalog” " +
        "of the integration is off.",
      partialLoading:
        "The details of the catalog are still loading; in a few minutes the search finds more games.",
      failed: "The search is not available right now.",
    },
  },
  de: {
    title: "Xbox Game Pass",
    views: { new: "Neu", upcoming: "Kommt & geht", discover: "Entdecken", xbox: "Meine Xbox", search: "Suche" },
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
      newOne: "Keine neuen Spiele in der letzten Woche.",
      coming: "Gerade ist nichts angekündigt.",
      leaving: "Kein Spiel verlässt bald den Game Pass.",
      popular: "Gerade keine Liste.",
      recommendations: "Kein Spiel passt zu diesen Filtern.",
      search: "Kein Spiel passt zu dieser Suche und diesen Filtern.",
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
    oneDayLeft: "noch 1 Tag",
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
      ratingsOne: "1 Bewertung",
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
      anchor: "Sensor des Game-Pass-Eintrags",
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
    search: {
      label: "Katalog durchsuchen",
      placeholder: "Titel, Entwickler oder Publisher",
      clear: "Suche leeren",
      filters: "Filter",
      reset: "Filter zurücksetzen",
      remove: "Filter {value} entfernen",
      sort: "Sortieren nach",
      sorts: { title: "Titel", rating: "Wertung", added: "Neueste im Game Pass", released: "Erscheinungsdatum" },
      groups: {
        platform: "Plattform", status: "Status", plan: "Abo", genre: "Genre", year: "Erscheinungsjahr",
        flags: "Merkmale",
      },
      available: "Jetzt spielbar",
      free: "Kostenlos",
      noRating: "Ohne Wertung",
      narrow: "Liste eingrenzen",
      showAll: "Alle {n} zeigen",
      showFewer: "Weniger zeigen",
      showResults: "Ergebnisse zeigen ({n})",
      results: "{n} Spiele",
      resultsOne: "1 Spiel",
      partialOff:
        "Gefunden werden nur die Spiele der Listen: Die Option „Details des ganzen Katalogs laden“ " +
        "der Integration ist aus.",
      partialLoading:
        "Die Details des Katalogs werden noch geladen; in einigen Minuten findet die Suche mehr Spiele.",
      failed: "Die Suche ist gerade nicht verfügbar.",
    },
  },
  fr: {
    title: "Xbox Game Pass",
    views: { new: "Nouveautés", upcoming: "Arrivées et départs", discover: "Découvrir", xbox: "Ma Xbox", search: "Recherche" },
    platform: {
      console: "Console", pc: "PC", ea_play: "EA Play", ubisoft: "Ubisoft+ Classics", all: "Toutes",
    },
    newOn: "Nouveautés : {platform}",
    coming: "Bientôt disponibles",
    leaving: "Quittent bientôt le Game Pass",
    filters: "Filtres des recommandations",
    recommendations: "Recommandations",
    popular: "Les plus populaires : {platform}",
    catalog: "Catalogue",
    value: "Valeur des nouveaux jeux",
    nextArrival: "Prochain",
    nextDeparture: "Départ",
    newBadge: "Nouveau",
    reminders: "Liste de suivi",
    emptyList: {
      new: "Aucun nouveau jeu ces {weeks} dernières semaines.",
      newOne: "Aucun nouveau jeu la semaine dernière.",
      coming: "Rien n'est annoncé pour le moment.",
      leaving: "Aucun jeu ne quitte bientôt le Game Pass.",
      popular: "Pas de liste pour le moment.",
      recommendations: "Aucun jeu ne correspond à ces filtres.",
      search: "Aucun jeu ne correspond à cette recherche et à ces filtres.",
      reminders:
        "Votre liste de suivi est vide. Ouvrez un jeu et appuyez sur « Suivre », ou laissez la " +
        "liste reprendre les jeux installés sur votre console.",
    },
    notComing: "n'est plus annoncé",
    watch: {
      add: "Suivre",
      added: "Suivi",
      failed: "Impossible de modifier la liste de suivi.",
      available: "dans le Game Pass",
      availableStatus: "Dans le Game Pass",
      gone: "plus dans le Game Pass",
      goneStatus: "Plus dans le Game Pass",
      installed: "installé",
      done: "terminé",
      note: "Vous recevez un message dès que Microsoft annonce son départ du Game Pass, et {n} jours avant.",
      noteOne: "Vous recevez un message dès que Microsoft annonce son départ du Game Pass, et la veille.",
      noteNone: "Vous recevez un message dès que Microsoft annonce son départ du Game Pass.",
      missing:
        "Les messages de la liste de suivi sont envoyés par une automatisation créée à partir du " +
        "blueprint « Xbox Game Pass – news notification ». Aucune ne les envoie encore.",
    },
    plan: {
      essential: "dès Essential",
      premium: "dès Premium",
      pc_game_pass: "dès PC Game Pass",
      both: "Ultimate / PC Game Pass",
      ultimate: "Ultimate uniquement",
    },
    remind: {
      label: "Me rappeler à son arrivée :",
      failed: "Impossible d'enregistrer le rappel.",
      notComing: "Ce jeu n'est plus annoncé sur {platform}.",
      missing:
        "Les rappels sont envoyés par une automatisation créée à partir du blueprint « Xbox Game " +
        "Pass – news notification », aux mêmes destinataires que les autres nouveautés. Aucune " +
        "n'écoute encore {platforms}.",
      missingAll:
        "Les rappels sont envoyés par une automatisation créée à partir du blueprint « Xbox Game " +
        "Pass – news notification », aux mêmes destinataires que les autres nouveautés. Il n'en " +
        "existe pas encore.",
      setup: "Importer le blueprint et en créer une",
      outdated:
        "Votre notification Game Pass utilise un ancien blueprint qui n'envoie pas de rappels. " +
        "Une réparation le met à jour.",
      repairs: "Ouvrir les réparations",
    },
    unavailable: "La liste de jeux n'est pas disponible pour le moment.",
    pager: {
      page: "Page {page} sur {pages}",
      previous: "Page précédente",
      next: "Page suivante",
      failed: "Impossible de charger cette page.",
    },
    tba: "date à venir",
    dayOne: "Day One",
    daysLeft: "encore {n} jours",
    oneDayLeft: "encore 1 jour",
    lastDay: "dernier jour",
    until: "jusqu'au",
    cloud: "Cloud",
    stars: "{n} étoiles sur 5",
    support: { github: "Me soutenir sur GitHub", kofi: "Me soutenir sur Ko-fi" },
    details: {
      since: "Dans le Game Pass depuis le {date}",
      comes: "Arrive dans le Game Pass le {date}",
      comesTba: "Arrive dans le Game Pass, date à venir",
      leaves: "Quitte le Game Pass le {date}",
      gamePass: "Game Pass",
      plans: "Dans les abonnements",
      developer: "Développeur",
      publisher: "Éditeur",
      released: "Sortie",
      platforms: "Jouable sur",
      size: "Taille",
      age: "Classification",
      price: "Prix dans le Store",
      rating: "Note",
      ratings: "{n} notes",
      ratingsOne: "1 note",
      store: "Ouvrir dans le Store",
      close: "Fermer",
      previous: "Précédent",
      next: "Suivant",
      more: "Afficher plus",
      less: "Afficher moins",
      loading: "Chargement des détails …",
      failed: "Impossible de charger plus de détails pour le moment.",
      screenshot: "Capture d'écran {n} sur {total}",
      trailer: "Bande-annonce",
      trailerFailed: "Cette bande-annonce ne peut pas être lue ici.",
      play: "Lire {title}",
    },
    form: {
      entity: "Liste de jeux (capteur)",
      anchor: "Capteur de l'entrée Game Pass",
      layout: "Disposition",
      list: "Liste",
      grid: "Jaquettes",
      limit: "Nombre maximal de jeux",
      page_size: "Jeux par page (les autres sur les pages suivantes)",
      show_platforms: "Afficher les plateformes Game Pass",
      title: "Titre",
    },
    setup:
      "L'intégration Xbox Game Pass n'a pas encore d'entités. " +
      "[La configurer](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass), " +
      "puis rechargez cette page.",
    gamer: "Joueur",
    consoleDevice: "Console",
    playing: "Joue actuellement",
    playtime: "En jeu (7 derniers jours)",
    gamerscore: "Gamerscore (30 jours)",
    storage: "Espace libre",
    fits: "Nouveaux jeux console et votre espace libre",
    fitsNone: "Aucune taille connue pour les nouveaux jeux console.",
    playtimeHint:
      "Astuce : une entrée *Statistiques d'historique* sur le capteur « En jeu » compte vos heures par jour ou par semaine.",
    search: {
      label: "Rechercher dans le catalogue",
      placeholder: "Titre, développeur ou éditeur",
      clear: "Effacer la recherche",
      filters: "Filtres",
      reset: "Réinitialiser les filtres",
      remove: "Retirer le filtre {value}",
      sort: "Trier par",
      sorts: {
        title: "Titre", rating: "Note", added: "Derniers ajouts au Game Pass", released: "Date de sortie",
      },
      groups: {
        platform: "Plateforme", status: "Statut", plan: "Abonnement", genre: "Genre",
        year: "Année de sortie", flags: "Caractéristiques",
      },
      available: "Jouable maintenant",
      free: "Gratuit",
      noRating: "Sans note",
      narrow: "Filtrer la liste",
      showAll: "Afficher les {n}",
      showFewer: "Afficher moins",
      showResults: "Voir les résultats ({n})",
      results: "{n} jeux",
      resultsOne: "1 jeu",
      partialOff:
        "Seuls les jeux des listes sont trouvés : l'option « Charger les détails de tout le catalogue » " +
        "de l'intégration est désactivée.",
      partialLoading:
        "Les détails du catalogue sont encore en cours de chargement ; dans quelques minutes, la " +
        "recherche trouvera plus de jeux.",
      failed: "La recherche n'est pas disponible pour le moment.",
    },
  },
  es: {
    title: "Xbox Game Pass",
    views: { new: "Novedades", upcoming: "Llegadas y salidas", discover: "Descubrir", xbox: "Mi Xbox", search: "Buscar" },
    platform: {
      console: "Consola", pc: "PC", ea_play: "EA Play", ubisoft: "Ubisoft+ Classics", all: "Todas",
    },
    newOn: "Novedades: {platform}",
    coming: "Próximamente",
    leaving: "Salen pronto de Game Pass",
    filters: "Filtros de las recomendaciones",
    recommendations: "Recomendaciones",
    popular: "Más populares: {platform}",
    catalog: "Catálogo",
    value: "Valor de los juegos nuevos",
    nextArrival: "Próximo",
    nextDeparture: "Salida",
    newBadge: "Nuevo",
    reminders: "Lista de seguimiento",
    emptyList: {
      new: "No hay juegos nuevos en las últimas {weeks} semanas.",
      newOne: "No hay juegos nuevos en la última semana.",
      coming: "Ahora mismo no hay nada anunciado.",
      leaving: "Ningún juego sale pronto de Game Pass.",
      popular: "Ahora mismo no hay lista.",
      recommendations: "Ningún juego coincide con estos filtros.",
      search: "Ningún juego coincide con esta búsqueda y estos filtros.",
      reminders:
        "Tu lista de seguimiento está vacía. Abre un juego y pulsa «Seguir», o deja que la lista " +
        "añada los juegos instalados en tu consola.",
    },
    notComing: "ya no está anunciado",
    watch: {
      add: "Seguir",
      added: "Siguiendo",
      failed: "No se ha podido cambiar la lista de seguimiento.",
      available: "en Game Pass",
      availableStatus: "En Game Pass",
      gone: "ya no está en Game Pass",
      goneStatus: "Ya no está en Game Pass",
      installed: "instalado",
      done: "hecho",
      note: "Recibirás un mensaje cuando Microsoft anuncie que sale de Game Pass, y {n} días antes.",
      noteOne: "Recibirás un mensaje cuando Microsoft anuncie que sale de Game Pass, y un día antes.",
      noteNone: "Recibirás un mensaje cuando Microsoft anuncie que sale de Game Pass.",
      missing:
        "Los mensajes de la lista de seguimiento los envía una automatización creada con el " +
        "blueprint «Xbox Game Pass – news notification». Todavía ninguna los envía.",
    },
    plan: {
      essential: "desde Essential",
      premium: "desde Premium",
      pc_game_pass: "desde PC Game Pass",
      both: "Ultimate / PC Game Pass",
      ultimate: "solo Ultimate",
    },
    remind: {
      label: "Recordarme cuando llegue:",
      failed: "No se ha podido guardar el recordatorio.",
      notComing: "Este juego ya no está anunciado para {platform}.",
      missing:
        "Los recordatorios los envía una automatización creada con el blueprint «Xbox Game Pass – " +
        "news notification», a los mismos destinos que las demás novedades. Todavía ninguna " +
        "escucha {platforms}.",
      missingAll:
        "Los recordatorios los envía una automatización creada con el blueprint «Xbox Game Pass – " +
        "news notification», a los mismos destinos que las demás novedades. Todavía no hay ninguna.",
      setup: "Importar el blueprint y crear una",
      outdated:
        "Tu notificación de Game Pass usa un blueprint antiguo que no envía recordatorios. " +
        "Una reparación lo actualiza.",
      repairs: "Abrir reparaciones",
    },
    unavailable: "La lista de juegos no está disponible ahora mismo.",
    pager: {
      page: "Página {page} de {pages}",
      previous: "Página anterior",
      next: "Página siguiente",
      failed: "No se ha podido cargar esta página.",
    },
    tba: "fecha por anunciar",
    dayOne: "Day One",
    daysLeft: "quedan {n} días",
    oneDayLeft: "queda 1 día",
    lastDay: "último día",
    until: "hasta el",
    cloud: "Cloud",
    stars: "{n} de 5 estrellas",
    support: { github: "Patrocíname en GitHub", kofi: "Apóyame en Ko-fi" },
    details: {
      since: "En Game Pass desde el {date}",
      comes: "Llega a Game Pass el {date}",
      comesTba: "Llega a Game Pass, fecha por anunciar",
      leaves: "Sale de Game Pass el {date}",
      gamePass: "Game Pass",
      plans: "En los planes",
      developer: "Desarrollador",
      publisher: "Editor",
      released: "Lanzamiento",
      platforms: "Disponible en",
      size: "Tamaño",
      age: "Clasificación",
      price: "Precio en la Store",
      rating: "Valoración",
      ratings: "{n} valoraciones",
      ratingsOne: "1 valoración",
      store: "Abrir en la Store",
      close: "Cerrar",
      previous: "Anterior",
      next: "Siguiente",
      more: "Mostrar más",
      less: "Mostrar menos",
      loading: "Cargando detalles …",
      failed: "Ahora mismo no se han podido cargar más detalles.",
      screenshot: "Captura {n} de {total}",
      trailer: "Tráiler",
      trailerFailed: "Este tráiler no se puede reproducir aquí.",
      play: "Reproducir {title}",
    },
    form: {
      entity: "Lista de juegos (sensor)",
      anchor: "Sensor de la entrada de Game Pass",
      layout: "Diseño",
      list: "Lista",
      grid: "Portadas",
      limit: "Máximo de juegos",
      page_size: "Juegos por página (el resto en las páginas siguientes)",
      show_platforms: "Mostrar las plataformas de Game Pass",
      title: "Título",
    },
    setup:
      "La integración Xbox Game Pass aún no tiene entidades. " +
      "[Configúrala](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass) " +
      "y después vuelve a cargar esta página.",
    gamer: "Jugador",
    consoleDevice: "Consola",
    playing: "Jugando ahora",
    playtime: "En el juego (últimos 7 días)",
    gamerscore: "Gamerscore (30 días)",
    storage: "Espacio libre",
    fits: "Juegos nuevos de consola y tu espacio libre",
    fitsNone: "No se conoce el tamaño de los juegos nuevos de consola.",
    playtimeHint:
      "Consejo: un ayudante *Estadísticas históricas* sobre el sensor «En el juego» cuenta tus horas por día o por semana.",
    search: {
      label: "Buscar en el catálogo",
      placeholder: "Título, desarrollador o editor",
      clear: "Borrar la búsqueda",
      filters: "Filtros",
      reset: "Restablecer los filtros",
      remove: "Quitar el filtro {value}",
      sort: "Ordenar por",
      sorts: {
        title: "Título", rating: "Valoración", added: "Últimos en Game Pass", released: "Fecha de lanzamiento",
      },
      groups: {
        platform: "Plataforma", status: "Estado", plan: "Suscripción", genre: "Género",
        year: "Año de lanzamiento", flags: "Características",
      },
      available: "Se puede jugar ya",
      free: "Gratis",
      noRating: "Sin valoración",
      narrow: "Filtrar la lista",
      showAll: "Mostrar los {n}",
      showFewer: "Mostrar menos",
      showResults: "Ver resultados ({n})",
      results: "{n} juegos",
      resultsOne: "1 juego",
      partialOff:
        "Solo se encuentran los juegos de las listas: la opción «Cargar los detalles de todo el " +
        "catálogo» de la integración está desactivada.",
      partialLoading:
        "Los detalles del catálogo aún se están cargando; en unos minutos la búsqueda encontrará " +
        "más juegos.",
      failed: "La búsqueda no está disponible ahora mismo.",
    },
  },
  it: {
    title: "Xbox Game Pass",
    views: { new: "Novità", upcoming: "Arrivi e partenze", discover: "Scopri", xbox: "La mia Xbox", search: "Cerca" },
    platform: {
      console: "Console", pc: "PC", ea_play: "EA Play", ubisoft: "Ubisoft+ Classics", all: "Tutte",
    },
    newOn: "Novità: {platform}",
    coming: "In arrivo",
    leaving: "Lasciano presto il Game Pass",
    filters: "Filtri per i consigliati",
    recommendations: "Consigliati",
    popular: "I più popolari: {platform}",
    catalog: "Catalogo",
    value: "Valore dei nuovi giochi",
    nextArrival: "Prossimo",
    nextDeparture: "Uscita",
    newBadge: "Nuovo",
    reminders: "Giochi seguiti",
    emptyList: {
      new: "Nessun nuovo gioco nelle ultime {weeks} settimane.",
      newOne: "Nessun nuovo gioco nell'ultima settimana.",
      coming: "Al momento non c'è nulla di annunciato.",
      leaving: "Nessun gioco lascia presto il Game Pass.",
      popular: "Al momento nessuna lista.",
      recommendations: "Nessun gioco corrisponde a questi filtri.",
      search: "Nessun gioco corrisponde a questa ricerca e a questi filtri.",
      reminders:
        "Non segui ancora nessun gioco. Apri un gioco e tocca «Segui», oppure lascia che vengano " +
        "aggiunti i giochi installati sulla tua console.",
    },
    notComing: "non più annunciato",
    watch: {
      add: "Segui",
      added: "Seguito",
      failed: "Impossibile modificare i giochi seguiti.",
      available: "nel Game Pass",
      availableStatus: "Nel Game Pass",
      gone: "non più nel Game Pass",
      goneStatus: "Non più nel Game Pass",
      installed: "installato",
      done: "fatto",
      note: "Ricevi un messaggio quando Microsoft annuncia che lascia il Game Pass, e {n} giorni prima.",
      noteOne: "Ricevi un messaggio quando Microsoft annuncia che lascia il Game Pass, e il giorno prima.",
      noteNone: "Ricevi un messaggio quando Microsoft annuncia che lascia il Game Pass.",
      missing:
        "I messaggi sui giochi seguiti li invia un'automazione creata dal blueprint «Xbox Game " +
        "Pass – news notification». Nessuna li invia ancora.",
    },
    plan: {
      essential: "da Essential",
      premium: "da Premium",
      pc_game_pass: "da PC Game Pass",
      both: "Ultimate / PC Game Pass",
      ultimate: "solo Ultimate",
    },
    remind: {
      label: "Ricordamelo all'arrivo:",
      failed: "Impossibile salvare il promemoria.",
      notComing: "Questo gioco non è più annunciato per {platform}.",
      missing:
        "I promemoria li invia un'automazione creata dal blueprint «Xbox Game Pass – news " +
        "notification», alle stesse destinazioni delle altre novità. Nessuna ascolta ancora " +
        "{platforms}.",
      missingAll:
        "I promemoria li invia un'automazione creata dal blueprint «Xbox Game Pass – news " +
        "notification», alle stesse destinazioni delle altre novità. Non ne esiste ancora nessuna.",
      setup: "Importa il blueprint e creane una",
      outdated:
        "La tua notifica Game Pass usa un blueprint precedente che non invia promemoria. " +
        "Una riparazione lo aggiorna.",
      repairs: "Apri riparazioni",
    },
    unavailable: "L'elenco dei giochi al momento non è disponibile.",
    pager: {
      page: "Pagina {page} di {pages}",
      previous: "Pagina precedente",
      next: "Pagina successiva",
      failed: "Impossibile caricare questa pagina.",
    },
    tba: "data da annunciare",
    dayOne: "Day One",
    daysLeft: "ancora {n} giorni",
    oneDayLeft: "ancora 1 giorno",
    lastDay: "ultimo giorno",
    until: "fino al",
    cloud: "Cloud",
    stars: "{n} stelle su 5",
    support: { github: "Sponsorizzami su GitHub", kofi: "Sostienimi su Ko-fi" },
    details: {
      since: "Nel Game Pass dal {date}",
      comes: "Arriva nel Game Pass il {date}",
      comesTba: "Arriva nel Game Pass, data da annunciare",
      leaves: "Lascia il Game Pass il {date}",
      gamePass: "Game Pass",
      plans: "Negli abbonamenti",
      developer: "Sviluppatore",
      publisher: "Editore",
      released: "Data di uscita",
      platforms: "Giocabile su",
      size: "Dimensioni",
      age: "Classificazione",
      price: "Prezzo nello Store",
      rating: "Valutazione",
      ratings: "{n} valutazioni",
      ratingsOne: "1 valutazione",
      store: "Apri nello Store",
      close: "Chiudi",
      previous: "Precedente",
      next: "Successivo",
      more: "Mostra di più",
      less: "Mostra di meno",
      loading: "Caricamento dei dettagli …",
      failed: "Al momento non è stato possibile caricare altri dettagli.",
      screenshot: "Screenshot {n} di {total}",
      trailer: "Trailer",
      trailerFailed: "Questo trailer non può essere riprodotto qui.",
      play: "Riproduci {title}",
    },
    form: {
      entity: "Elenco giochi (sensore)",
      anchor: "Sensore della voce Game Pass",
      layout: "Layout",
      list: "Elenco",
      grid: "Copertine",
      limit: "Numero massimo di giochi",
      page_size: "Giochi per pagina (il resto nelle pagine successive)",
      show_platforms: "Mostra le piattaforme Game Pass",
      title: "Titolo",
    },
    setup:
      "L'integrazione Xbox Game Pass non ha ancora entità. " +
      "[Configurala](https://my.home-assistant.io/redirect/config_flow_start/?domain=xbox_game_pass), " +
      "poi ricarica questa pagina.",
    gamer: "Giocatore",
    consoleDevice: "Console",
    playing: "Sta giocando",
    playtime: "In gioco (ultimi 7 giorni)",
    gamerscore: "Gamerscore (30 giorni)",
    storage: "Spazio libero",
    fits: "Nuovi giochi console e il tuo spazio libero",
    fitsNone: "Nessuna dimensione nota per i nuovi giochi console.",
    playtimeHint:
      "Suggerimento: un aiutante *Statistiche storiche* sul sensore «In game» conta le tue ore al giorno o alla settimana.",
    search: {
      label: "Cerca nel catalogo",
      placeholder: "Titolo, sviluppatore o editore",
      clear: "Cancella la ricerca",
      filters: "Filtri",
      reset: "Azzera i filtri",
      remove: "Rimuovi il filtro {value}",
      sort: "Ordina per",
      sorts: {
        title: "Titolo", rating: "Valutazione", added: "Ultimi arrivi nel Game Pass",
        released: "Data di uscita",
      },
      groups: {
        platform: "Piattaforma", status: "Stato", plan: "Abbonamento", genre: "Genere",
        year: "Anno di uscita", flags: "Caratteristiche",
      },
      available: "Giocabile ora",
      free: "Gratis",
      noRating: "Senza valutazione",
      narrow: "Filtra l'elenco",
      showAll: "Mostra tutti i {n}",
      showFewer: "Mostra meno",
      showResults: "Mostra risultati ({n})",
      results: "{n} giochi",
      resultsOne: "1 gioco",
      partialOff:
        "Vengono trovati solo i giochi degli elenchi: l'opzione «Carica i dettagli di tutto il " +
        "catalogo» dell'integrazione è disattivata.",
      partialLoading:
        "I dettagli del catalogo sono ancora in caricamento; tra qualche minuto la ricerca troverà " +
        "più giochi.",
      failed: "La ricerca al momento non è disponibile.",
    },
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

// A Jinja expression of a Markdown card whose text stays text: brackets and tags in a
// catalog title would make a link or an image of their own, and an address in it a link
// (":" and "." of "https://…" and "www.…"). As entities they show as such.
function markdownText(expression) {
  return (
    `${expression} | replace('&', '&amp;') | replace('<', '&lt;') | replace('>', '&gt;')` +
    ` | replace('[', '&#91;') | replace(']', '&#93;') | replace(':', '&#58;')` +
    ` | replace('.', '&#46;')`
  );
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

function searchView(gp, T, options) {
  // One card as wide as the view: the filters beside the games, or above them on a phone.
  // Its sensor tells when the data changed; the recommendations also count the catalog's
  // details, which load later.
  const all = gp.all || {};
  const entity = all.recommendations || all.new_games;
  if (!entity) return null;
  const card = { type: `custom:${SEARCH_TYPE}`, entity, grid_options: { columns: "full" } };
  if (options.layout === "grid") card.layout = "grid";
  return {
    title: T.views.search,
    path: "search",
    icon: "mdi:magnify",
    type: "sections",
    max_columns: options.maxColumns,
    sections: [section([card], options.maxColumns)],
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
      `{{ '✅' if g.size_gb <= free else '❌' }} {{ ${markdownText("g.title")} }} ({{ g.size_gb }} GB)<br>`,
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
      if (config.search !== false) {
        const search = searchView(gp, T, options);
        if (search) views.push(search);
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
  if (game.days_left <= 0) return T.lastDay;
  return game.days_left === 1 ? T.oneDayLeft : fill(T.daysLeft, { n: game.days_left });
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
  // How the line under a title reads: by the list, or on the watchlist and in the search by
  // the game's state (there a game simply in the catalog says nothing more).
  if (kind === "search") return game.status && game.status !== "available" ? game.status : "search";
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
  // In the search the list does not tell what a date means: the state comes first.
  if (kind === "search" && (mode === "new" || mode === "coming")) {
    parts.push(`<b>${esc(mode === "new" ? T.newBadge : T.coming)}</b>`);
  }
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
    const ratings =
      game.rating_count === 1 ? D.ratingsOne : fill(D.ratings, { n: formatNumber(game.rating_count, hass, 0) });
    const count = game.rating_count ? ` (${esc(ratings)})` : "";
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

  _template() {
    return (
      `<style>${CARD_STYLE}</style><ha-card><div class="pager top" hidden></div>` +
      `<div class="games"></div><div class="pager bottom" hidden></div></ha-card>` +
      `<dialog aria-labelledby="xgp-title"></dialog>`
    );
  }

  _wire() {
    // More parts of a card built on this one.
  }

  _build() {
    if (this.shadowRoot) return;
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = this._template();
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
    this._wire();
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
      const empty = kind === "new" && Number(weeks) === 1 ? T.emptyList.newOne : T.emptyList[kind];
      this._list.innerHTML = `<p class="empty">${esc(fill(empty, { weeks }))}</p>`;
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

/* --- search card: the whole catalog, with filters ----------------------------------- */

// Home Assistant filters and counts (websocket command search_catalog); the card keeps what
// was chosen in this browser, so every device has its own search.
const SEARCH_PAGE = 20;
const SEARCH_DELAY = 300;
const SEARCH_MAX_QUERY = 100;
const SEARCH_SORTS = ["title", "rating", "added", "released"];
const SEARCH_GROUPS = [
  "platform", "status", "plan", "genre", "device", "publisher", "developer", "year", "age",
  "rating", "size", "price", "flags",
];
// Open at first: the filters a search most often starts with.
const SEARCH_OPEN = ["platform", "status", "genre"];
// A filter with more values than this lists the first ones; a box narrows the list.
const SEARCH_SHOWN = 12;
const SIZE_LABELS = { s: "< 10 GB", m: "10–50 GB", l: "50–100 GB", xl: "≥ 100 GB" };

function groupTitle(group, T) {
  const D = T.details;
  const fromDetails = {
    device: D.platforms, publisher: D.publisher, developer: D.developer, age: D.age,
    rating: D.rating, size: D.size, price: D.price,
  };
  return T.search.groups[group] || fromDetails[group] || group;
}

function formatMoney(value, currency, hass) {
  if (value === undefined || value === null) return "";
  const digits = Number.isInteger(Number(value)) ? 0 : 2;
  if (currency) {
    try {
      return Number(value).toLocaleString(languageOf(hass), {
        style: "currency", currency, minimumFractionDigits: 0, maximumFractionDigits: digits,
      });
    } catch (err) {
      // An unknown currency code: the number alone.
    }
  }
  return formatNumber(value, hass, digits);
}

function priceLabel(value, T, hass, { price_limits: limits = [], currency } = {}) {
  if (value === "free") return T.search.free;
  const band = Number(value);
  if (!limits.length || Number.isNaN(band)) return value;
  const money = (v) => formatMoney(v, currency, hass);
  if (band <= 0) return `< ${money(limits[0])}`;
  if (band >= limits.length) return `≥ ${money(limits[limits.length - 1])}`;
  return `${money(limits[band - 1])}–${money(limits[band])}`;
}

function facetLabel(group, value, T, hass, facets = {}) {
  // How a value of a filter reads; the values themselves are keys or Microsoft's names.
  const S = T.search;
  if (group === "platform") return T.platform[value] || value;
  if (group === "plan") return T.plan[value] || TIER_NAMES[value] || value;
  if (group === "device") return DEVICE_NAMES[value] || value;
  if (group === "size") return SIZE_LABELS[value] || value;
  if (group === "price") return priceLabel(value, T, hass, facets);
  if (group === "status") {
    return { available: S.available, new: T.newBadge, leaving: T.leaving, coming: T.coming }[value]
      || value;
  }
  if (group === "flags") {
    return { cloud: T.cloud, day_one: T.dayOne, watched: T.reminders }[value] || value;
  }
  if (group === "rating") {
    const n = (v) => formatNumber(v, hass);
    if (value === "none") return S.noRating;
    if (value === "low") return `★ < ${n(3)}`;
    const from = Number(value);
    return `★ ${n(from)}–${n(from >= 4.5 ? 5 : from >= 4 ? 4.5 : 4)}`;
  }
  return value;
}

function facetOptions(group, facets, state, T, hass) {
  // The buttons of one filter, and the button that shows all of a long one. Values are
  // addressed by their place in the answer, never by their text.
  const values = facets.facets?.[group] || [];
  const chosen = new Set(state.filters[group] || []);
  const many = values.length > SEARCH_SHOWN;
  const narrow = (state.narrow[group] || "").trim().toLocaleLowerCase();
  let shown = values.map(([value, n], index) => ({ value, n, index }));
  if (many) {
    // A long filter leaves out the values no game would show, unless they are chosen.
    shown = shown.filter((v) => v.n > 0 || chosen.has(v.value));
    if (narrow) {
      shown = shown.filter((v) =>
        facetLabel(group, v.value, T, hass, facets).toLocaleLowerCase().includes(narrow));
    }
  }
  const total = shown.length;
  const expanded = Boolean(state.expanded[group]) || Boolean(narrow);
  if (many && !expanded && total > SEARCH_SHOWN) {
    shown = [
      ...shown.slice(0, SEARCH_SHOWN),
      ...shown.slice(SEARCH_SHOWN).filter((v) => chosen.has(v.value)),
    ];
  }
  const options = shown
    .map(({ value, n, index }) => {
      const on = chosen.has(value);
      return (
        `<button type="button" class="opt" data-group="${group}" data-index="${index}" ` +
        `aria-pressed="${on}"${!on && n === 0 ? " disabled" : ""}>` +
        `<span class="label">${esc(facetLabel(group, value, T, hass, facets))}</span>` +
        `<span class="n">${esc(formatNumber(n, hass, 0))}</span></button>`
      );
    })
    .join("");
  const more = many && !narrow && total > SEARCH_SHOWN
    ? `<button type="button" class="more" data-group="${group}">` +
      `${esc(expanded ? T.search.showFewer : fill(T.search.showAll, { n: total }))}</button>`
    : "";
  return { options, more };
}

function facetsHtml(facets, state, T, hass) {
  // Every filter as a group that opens and closes; a long one has a box to narrow it.
  return SEARCH_GROUPS.filter((group) => facets.facets?.[group]?.length)
    .map((group) => {
      const count = (state.filters[group] || []).length;
      const open = state.open[group] ?? (SEARCH_OPEN.includes(group) || count > 0);
      const { options, more } = facetOptions(group, facets, state, T, hass);
      const box = facets.facets[group].length > SEARCH_SHOWN
        ? `<input type="search" class="narrow" data-group="${group}" autocomplete="off" ` +
          `placeholder="${esc(T.search.narrow)}" aria-label="${esc(T.search.narrow)}" ` +
          `value="${esc(state.narrow[group] || "")}">`
        : "";
      return (
        `<details class="group" data-group="${group}"${open ? " open" : ""}>` +
        `<summary data-group="${group}"><span>${esc(groupTitle(group, T))}</span>` +
        (count ? `<span class="badge">${count}</span>` : "") +
        `</summary><div class="group-body">${box}<div class="opts">${options}</div>` +
        `<div class="more-slot">${more}</div></div></details>`
      );
    })
    .join("");
}

function activeItems(filters) {
  // The chosen values, filter by filter, in the order of the filters.
  const items = [];
  for (const group of SEARCH_GROUPS) {
    for (const value of filters[group] || []) items.push({ group, value });
  }
  return items;
}

function activeHtml(items, facets, T, hass) {
  if (!items.length) return "";
  return (
    items
      .map((item, index) => {
        const label = facetLabel(item.group, item.value, T, hass, facets);
        return (
          `<button type="button" class="chosen" data-active="${index}" ` +
          `title="${esc(groupTitle(item.group, T))}" ` +
          `aria-label="${esc(fill(T.search.remove, { value: label }))}">` +
          `<span>${esc(label)}</span><ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>`
        );
      })
      .join("") + `<button type="button" class="reset">${esc(T.search.reset)}</button>`
  );
}

const SEARCH_STYLE = `
  .bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; padding: 12px 12px 4px; }
  .query {
    flex: 1 1 260px; display: flex; align-items: center; gap: 6px; min-height: 44px;
    padding: 0 4px 0 12px; border-radius: 22px; border: 1px solid var(--divider-color);
    color: var(--secondary-text-color);
  }
  .query:focus-within { border-color: var(--primary-color); }
  .query input {
    all: unset; flex: 1; min-width: 0; padding: 10px 0; color: var(--primary-text-color);
  }
  .query input::placeholder { color: var(--secondary-text-color); }
  .query input::-webkit-search-cancel-button { display: none; }
  .query button.clear, .chosen, .reset, .more {
    all: unset; box-sizing: border-box; cursor: pointer; -webkit-tap-highlight-color: transparent;
  }
  .query button.clear {
    display: inline-flex; align-items: center; justify-content: center; width: 36px; height: 36px;
    border-radius: 50%; color: var(--primary-text-color);
  }
  .query button.clear[hidden] { display: none; }
  .query button.clear:hover { background: var(--secondary-background-color); }
  .sort {
    display: inline-flex; align-items: center; gap: 6px; margin-left: auto; min-width: 0;
    color: var(--secondary-text-color); font-size: 0.9em;
  }
  /* A phone: filters and order share the row below the text; the select says what it is. */
  @container (max-width: 479px) {
    .sort-label {
      position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);
      white-space: nowrap;
    }
  }
  .sort select {
    min-width: 0; max-width: 100%;
    font: inherit; font-size: 1em; color: var(--primary-text-color); min-height: 40px; padding: 6px 10px;
    border-radius: 10px; border: 1px solid var(--divider-color);
    background: var(--card-background-color, var(--ha-card-background, transparent));
  }
  button.toggle.panel-toggle[aria-expanded="true"] {
    background: var(--secondary-background-color); border-color: var(--primary-color);
  }
  .badge {
    box-sizing: border-box; display: inline-flex; align-items: center; justify-content: center;
    min-width: 20px; height: 20px; padding: 0 6px; border-radius: 10px; font-size: 0.75em;
    font-weight: 600; background: var(--primary-color); color: var(--text-primary-color, #fff);
  }
  .badge[hidden] { display: none; }
  .active { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 6px 12px 0; }
  .active[hidden] { display: none; }
  .chosen {
    display: inline-flex; align-items: center; gap: 4px; min-height: 32px; padding: 2px 6px 2px 12px;
    border-radius: 16px; font-size: 0.88em; background: var(--primary-color);
    color: var(--text-primary-color, #fff); max-width: 100%;
  }
  .chosen span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .chosen ha-icon { --mdc-icon-size: 16px; flex: none; }
  .reset, .more { color: var(--primary-color); font-weight: 500; font-size: 0.9em; padding: 6px 6px; }
  .partial { margin: 8px 12px 0; color: var(--secondary-text-color); font-size: 0.9em; line-height: 1.4; }
  .partial[hidden] { display: none; }
  .layout { padding: 4px 4px 8px; }
  .facets { display: none; padding: 4px 8px 8px; }
  .layout.open .facets { display: block; }
  .group { border-bottom: 1px solid var(--divider-color); }
  .group summary {
    display: flex; align-items: center; gap: 8px; min-height: 44px; padding: 0 4px;
    cursor: pointer; font-weight: 500; list-style: none; -webkit-tap-highlight-color: transparent;
  }
  .group summary::-webkit-details-marker { display: none; }
  .group summary::after {
    content: ""; margin-left: auto; width: 7px; height: 7px; border: solid var(--secondary-text-color);
    border-width: 0 2px 2px 0; transform: translateY(-2px) rotate(45deg);
  }
  .group[open] summary::after { transform: translateY(2px) rotate(-135deg); }
  .group summary:focus-visible { outline: 2px solid var(--primary-color); border-radius: 6px; }
  .opts { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 0 8px; }
  .opt {
    all: unset; box-sizing: border-box; display: inline-flex; align-items: center; gap: 6px;
    max-width: 100%; min-height: 34px; padding: 4px 12px; border-radius: 17px; cursor: pointer;
    border: 1px solid var(--divider-color); font-size: 0.9em; color: var(--primary-text-color);
    -webkit-tap-highlight-color: transparent;
  }
  .opt:hover { background: var(--secondary-background-color); }
  .opt .label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .opt .n { color: var(--secondary-text-color); font-size: 0.85em; font-variant-numeric: tabular-nums; }
  .opt[aria-pressed="true"] {
    background: var(--primary-color); border-color: var(--primary-color);
    color: var(--text-primary-color, #fff);
  }
  .opt[aria-pressed="true"] .n { color: inherit; opacity: 0.85; }
  .opt[disabled] { opacity: 0.45; cursor: default; background: none; }
  .opt:focus-visible, .chosen:focus-visible, .reset:focus-visible, .more:focus-visible,
  .query button.clear:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .more { display: inline-block; padding: 0 0 10px; }
  .narrow {
    box-sizing: border-box; width: 100%; margin: 0 0 8px; padding: 8px 12px; border-radius: 10px;
    border: 1px solid var(--divider-color); background: transparent; color: var(--primary-text-color);
    font: inherit; font-size: 0.9em;
  }
  .narrow:focus { outline: none; border-color: var(--primary-color); }
  .apply {
    all: unset; box-sizing: border-box; display: block; width: 100%; margin: 12px 0 4px;
    padding: 10px 16px; border-radius: 20px; text-align: center; cursor: pointer; font-weight: 500;
    background: var(--primary-color); color: var(--text-primary-color, #fff);
    -webkit-tap-highlight-color: transparent;
  }
  .apply:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .apply:empty { display: none; }
  .results { min-width: 0; container-type: inline-size; }
  .head {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    min-height: 44px; padding: 0 8px 0 12px;
  }
  .head .pager { padding: 0; }
  .count { color: var(--secondary-text-color); font-size: 0.9em; font-variant-numeric: tabular-nums; }
  /* Wide cards: the filters stand in a column beside the games, always open. */
  @container (min-width: 860px) {
    .layout {
      display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 0 12px; align-items: start;
    }
    .facets { display: block; }
    button.toggle.panel-toggle, .apply { display: none; }
  }
`;

class XboxGamePassSearchCard extends XboxGamePassGamesCard {
  constructor() {
    super();
    this._search = {
      query: "", filters: {}, sort: "title", page: 0, open: {}, expanded: {}, narrow: {},
      panel: false,
    };
    this._result = null;
    this._facets = null;
    this._request = 0;
    this._loading = false;
    this._failed = false;
    this._timer = 0;
    this._started = false;
    this._sensors = [];
    this._sensorIds = [];
    this._sensorsFor = undefined;
    this._storedFor = undefined;
    this._active = [];
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("entity is required");
    this._config = { layout: "list", ...config, kind: "search" };
    // Another sensor may belong to another entry: its list and its search are found again.
    this._sensorsFor = undefined;
    this._render();
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    if (!this._config) return;
    const language = !previous || languageOf(previous) !== languageOf(hass);
    this._restore();
    if (language) this._renderStatic();
    // A sensor of the entry that changes may change the answer (the lists, the catalog, the
    // watchlist): the search is asked again, on the page it is on.
    const sensors = this._sensorStates();
    const changed = !this._started || sensors.some((s, i) => s !== this._sensors[i]);
    this._sensors = sensors;
    const reminderObj = hass.states[this._reminderEntity()];
    const reminders = reminderObj !== this._reminderObj;
    if (reminders) this._remind.override = null;
    if (changed) {
      this._started = true;
      this._fetch(true);
    }
    if (language || reminders) this._render();
    if (reminders) this._renderRemind();
  }

  _sensorStates() {
    // The states of the entry's sensors; their list is found again when the registry changes.
    const hass = this._hass;
    if (this._sensorsFor !== hass.entities) {
      this._sensorsFor = hass.entities;
      const entryId = this._entryId();
      const gp = entryId ? gamePassEntities(hass, entryId) : null;
      const ids = Object.values(gp || {})
        .flatMap((keys) => Object.values(keys))
        .filter((entityId) => entityId.startsWith("sensor."));
      this._sensorIds = ids.length ? ids.sort() : [this._config.entity];
      this._sensors = [];
    }
    return this._sensorIds.map((entityId) => hass.states[entityId]);
  }

  get hass() {
    return this._hass;
  }

  getCardSize() {
    return 12;
  }

  getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  _kind() {
    return "search";
  }

  _showPlatforms() {
    return Boolean(this._facets?.facets?.platform);
  }

  _template() {
    return (
      `<style>${CARD_STYLE}${SEARCH_STYLE}</style><ha-card>` +
      `<div class="bar"><div class="query"><ha-icon icon="mdi:magnify" aria-hidden="true"></ha-icon>` +
      `<input type="search" class="text" enterkeyhint="search" autocomplete="off" spellcheck="false" ` +
      `maxlength="${SEARCH_MAX_QUERY}">` +
      `<button type="button" class="clear" hidden><ha-icon icon="mdi:close"></ha-icon></button></div>` +
      `<button type="button" class="toggle panel-toggle" aria-expanded="false" aria-controls="xgp-facets">` +
      `<ha-icon icon="mdi:filter-variant"></ha-icon><span class="panel-label"></span>` +
      `<span class="badge" hidden></span></button>` +
      `<label class="sort"><span class="sort-label"></span><select></select></label></div>` +
      `<div class="active" hidden></div><p class="partial" hidden></p>` +
      `<div class="layout"><div class="facets" id="xgp-facets"><div class="groups"></div>` +
      `<button type="button" class="apply"></button></div><div class="results">` +
      `<div class="head"><span class="count" aria-live="polite"></span>` +
      `<div class="pager top" hidden></div></div>` +
      `<div class="games list"></div><div class="pager bottom" hidden></div></div></div>` +
      `</ha-card><dialog aria-labelledby="xgp-title"></dialog>`
    );
  }

  _wire() {
    const root = this.shadowRoot;
    this._text = root.querySelector("input.text");
    this._clear = root.querySelector("button.clear");
    this._sortSelect = root.querySelector(".sort select");
    this._panelToggle = root.querySelector(".panel-toggle");
    this._badge = root.querySelector(".panel-toggle .badge");
    this._layout = root.querySelector(".layout");
    this._facetsEl = root.querySelector(".facets .groups");
    this._apply = root.querySelector("button.apply");
    this._activeEl = root.querySelector(".active");
    this._partialEl = root.querySelector(".partial");
    this._countEl = root.querySelector(".count");
    this._text.addEventListener("input", () => this._onText(false));
    this._text.addEventListener("keydown", (ev) => {
      if (ev.key !== "Enter") return;
      ev.preventDefault();
      this._onText(true);
    });
    this._clear.addEventListener("click", () => {
      this._text.value = "";
      this._onText(true);
      this._text.focus();
    });
    this._sortSelect.addEventListener("change", () => {
      this._search.sort = this._sortSelect.value;
      this._changed();
    });
    this._panelToggle.addEventListener("click", () => {
      this._search.panel = !this._search.panel;
      this._renderPanel();
    });
    // Below the filters on a narrow card: closes them and goes to the games.
    this._apply.addEventListener("click", () => {
      this._search.panel = false;
      this._renderPanel();
      this._panelToggle.focus({ preventScroll: true });
      const top = this._card.getBoundingClientRect().top;
      if (top < 0) this._card.scrollIntoView({ block: "start", behavior: "smooth" });
    });
    this._facetsEl.addEventListener("click", (ev) => this._onFacetClick(ev));
    this._facetsEl.addEventListener("input", (ev) => {
      const box = ev.target.closest("input.narrow");
      if (!box) return;
      this._search.narrow[box.dataset.group] = box.value;
      this._renderGroup(box.dataset.group);
    });
    // "toggle" does not bubble: caught on its way down.
    this._facetsEl.addEventListener(
      "toggle",
      (ev) => {
        const group = ev.target?.dataset?.group;
        if (group && ev.target.tagName === "DETAILS") this._search.open[group] = ev.target.open;
      },
      true,
    );
    this._activeEl.addEventListener("click", (ev) => this._onActiveClick(ev));
    this._renderStatic();
    this._renderPanel();
  }

  /* --- what was chosen, kept per browser --- */

  _storageKey() {
    return `${DOMAIN}.search.${this._entryId() || ""}`;
  }

  _restore() {
    const key = this._storageKey();
    if (this._storedFor === key) return;
    this._storedFor = key;
    try {
      const saved = JSON.parse(window.localStorage.getItem(key) || "null");
      if (saved && typeof saved === "object") {
        if (typeof saved.query === "string") this._search.query = saved.query.slice(0, SEARCH_MAX_QUERY);
        if (SEARCH_SORTS.includes(saved.sort)) this._search.sort = saved.sort;
        const filters = {};
        for (const group of SEARCH_GROUPS) {
          const values = saved.filters?.[group];
          if (!Array.isArray(values)) continue;
          const kept = values.filter((v) => typeof v === "string").slice(0, 100);
          if (kept.length) filters[group] = kept;
        }
        this._search.filters = filters;
      }
    } catch (err) {
      // No storage (a private window) or a broken entry: the search starts empty.
    }
    this._syncInputs();
  }

  _save() {
    const { query, filters, sort } = this._search;
    try {
      window.localStorage.setItem(this._storageKey(), JSON.stringify({ query, filters, sort }));
    } catch (err) {
      // Without storage the search is kept only while the page is open.
    }
  }

  /* --- changes --- */

  _onText(now) {
    const value = this._text.value.slice(0, SEARCH_MAX_QUERY);
    this._clear.hidden = !value;
    clearTimeout(this._timer);
    const run = () => {
      if (value === this._search.query) return;
      this._search.query = value;
      this._changed();
    };
    if (now) run();
    else this._timer = setTimeout(run, SEARCH_DELAY);
  }

  _changed() {
    // Other filters start on the first page.
    this._search.page = 0;
    this._save();
    this._fetch(true);
    this._renderActive();
  }

  _toggleValue(group, value) {
    const values = new Set(this._search.filters[group] || []);
    if (values.has(value)) values.delete(value);
    else values.add(value);
    const filters = { ...this._search.filters };
    if (values.size) filters[group] = [...values];
    else delete filters[group];
    this._search.filters = filters;
    // Pressed at once; the numbers follow with the answer.
    this._renderFacets();
    this._changed();
  }

  _onFacetClick(ev) {
    const option = ev.target.closest("button.opt");
    if (option) {
      if (option.disabled) return;
      const value = this._facets?.facets?.[option.dataset.group]?.[Number(option.dataset.index)];
      if (value) this._toggleValue(option.dataset.group, value[0]);
      return;
    }
    const more = ev.target.closest("button.more");
    if (more) {
      const group = more.dataset.group;
      this._search.expanded[group] = !this._search.expanded[group];
      this._renderGroup(group);
    }
  }

  _onActiveClick(ev) {
    if (ev.target.closest("button.reset")) {
      this._search.filters = {};
      this._renderFacets();
      this._changed();
      this._text.focus({ preventScroll: true });
      return;
    }
    const chip = ev.target.closest("button[data-active]");
    const item = chip ? this._active[Number(chip.dataset.active)] : null;
    if (!item) return;
    const index = Number(chip.dataset.active);
    this._toggleValue(item.group, item.value);
    // The focus goes to the next value that stays chosen, else to the text.
    const chips = [...this._activeEl.querySelectorAll("button[data-active]")];
    (chips[Math.min(index, chips.length - 1)] || this._text).focus({ preventScroll: true });
  }

  _turn(step, fromBottom) {
    this._search.page = Math.max(0, this._search.page + step);
    this._focusPager = { bottom: fromBottom, step };
    this._fetch(false);
    this._render();
    this._list.scrollLeft = 0;
    if (fromBottom && this._card.getBoundingClientRect().top < 0) {
      this._card.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  }

  async _fetch(facets) {
    if (!this._hass || !this._config) return;
    const search = this._search;
    const request = ++this._request;
    this._loading = true;
    this._renderLoading();
    const filters = {};
    for (const group of SEARCH_GROUPS) {
      if (search.filters[group]?.length) filters[group] = search.filters[group];
    }
    const message = {
      type: `${DOMAIN}/search_catalog`,
      query: search.query,
      filters,
      sort: search.sort,
      offset: search.page * SEARCH_PAGE,
      limit: SEARCH_PAGE,
      facets: Boolean(facets) || !this._facets,
    };
    const entryId = this._entryId();
    if (entryId) message.entry_id = entryId;
    let result = null;
    try {
      result = await this._hass.callWS(message);
    } catch (err) {
      result = null;
    }
    // A newer search is on its way: this answer is too old.
    if (request !== this._request) return;
    this._loading = false;
    this._failed = !result;
    if (result?.facets) {
      this._facets = {
        facets: result.facets, price_limits: result.price_limits || [], currency: result.currency,
      };
      this._renderFacets();
    }
    if (result && result.total > 0 && result.offset >= result.total) {
      // The filters left fewer pages: to the last one.
      search.page = Math.ceil(result.total / SEARCH_PAGE) - 1;
      this._fetch(false);
      return;
    }
    if (result) this._result = result;
    this._render();
  }

  /* --- drawing --- */

  _renderStatic() {
    // The parts that only change with the language.
    if (!this._text || !this._hass) return;
    const S = texts(this._hass).search;
    this._text.placeholder = S.placeholder;
    this._text.setAttribute("aria-label", S.label);
    this._clear.setAttribute("aria-label", S.clear);
    this.shadowRoot.querySelector(".panel-label").textContent = S.filters;
    this.shadowRoot.querySelector(".sort-label").textContent = S.sort;
    this._sortSelect.innerHTML = SEARCH_SORTS.map(
      (key) => `<option value="${key}">${esc(S.sorts[key])}</option>`,
    ).join("");
    this._syncInputs();
    this._renderFacets();
    this._renderActive();
  }

  _syncInputs() {
    if (!this._text) return;
    if (this.shadowRoot.activeElement !== this._text) this._text.value = this._search.query;
    this._clear.hidden = !this._text.value;
    this._sortSelect.value = this._search.sort;
  }

  _renderPanel() {
    if (!this._layout) return;
    this._layout.classList.toggle("open", this._search.panel);
    this._panelToggle.setAttribute("aria-expanded", String(this._search.panel));
  }

  _focusInfo() {
    // Which part of the filters has the focus, to give it back after they are drawn again.
    const active = this.shadowRoot?.activeElement;
    if (!active || !this._facetsEl?.contains(active)) return null;
    return {
      group: active.dataset.group || active.closest("details")?.dataset.group,
      index: active.dataset.index,
      part: active.classList.contains("narrow") ? "narrow"
        : active.classList.contains("more") ? "more"
        : active.tagName === "SUMMARY" ? "summary" : "opt",
      start: active.selectionStart,
      end: active.selectionEnd,
    };
  }

  _restoreFocus(focus) {
    if (!focus?.group) return;
    const scope = this._facetsEl.querySelector(`details[data-group="${focus.group}"]`);
    if (!scope) return;
    let target = null;
    if (focus.part === "narrow") target = scope.querySelector("input.narrow");
    else if (focus.part === "more") target = scope.querySelector("button.more");
    else if (focus.part === "opt") {
      target = scope.querySelector(`button.opt[data-index="${Number(focus.index)}"]`);
    }
    target = target || scope.querySelector("summary");
    target.focus({ preventScroll: true });
    if (focus.part === "narrow" && typeof focus.start === "number") {
      target.setSelectionRange(focus.start, focus.end);
    }
  }

  _renderFacets() {
    if (!this._facetsEl || !this._hass) return;
    const focus = this._focusInfo();
    this._facetsEl.innerHTML = this._facets
      ? facetsHtml(this._facets, this._search, texts(this._hass), this._hass)
      : "";
    this._restoreFocus(focus);
  }

  _renderGroup(group) {
    const scope = this._facetsEl?.querySelector(`details[data-group="${group}"]`);
    if (!scope || !this._facets) return;
    const focus = this._focusInfo();
    const { options, more } = facetOptions(
      group, this._facets, this._search, texts(this._hass), this._hass,
    );
    scope.querySelector(".opts").innerHTML = options;
    scope.querySelector(".more-slot").innerHTML = more;
    if (focus?.part !== "narrow") this._restoreFocus(focus);
  }

  _renderActive() {
    if (!this._activeEl || !this._hass) return;
    const T = texts(this._hass);
    const items = activeItems(this._search.filters);
    this._active = items;
    this._badge.hidden = !items.length;
    this._badge.textContent = String(items.length);
    const html = activeHtml(items, this._facets || {}, T, this._hass);
    this._activeEl.hidden = !html;
    if (this._activeEl._html !== html) {
      this._activeEl.innerHTML = html;
      this._activeEl._html = html;
    }
  }

  _renderLoading() {
    if (!this._list) return;
    this._list.classList.toggle("loading", this._loading);
    this._list.setAttribute("aria-busy", String(this._loading));
  }

  _render() {
    if (!this.shadowRoot || !this._config || !this._hass || !this._countEl) return;
    const T = texts(this._hass);
    this._reminderObj = this._hass.states[this._reminderEntity()];
    this._card.header = this._config.title || "";
    this._list.className = `games ${this._config.layout === "grid" ? "grid" : "list"}`;
    this._renderLoading();
    this._renderActive();
    const result = this._result;
    const partial = result?.partial;
    this._partialEl.hidden = !partial;
    this._partialEl.textContent =
      partial === "off" ? T.search.partialOff : partial === "loading" ? T.search.partialLoading : "";
    if (!result) {
      this._games = [];
      this._renderPager(0, 1, T);
      this._countEl.textContent = "";
      this._list.innerHTML = this._failed ? `<p class="empty">${esc(T.search.failed)}</p>` : "";
      return;
    }
    const pages = Math.max(1, Math.ceil(result.total / SEARCH_PAGE));
    const page = Math.min(this._search.page, pages - 1);
    const total = formatNumber(result.total, this._hass, 0);
    this._countEl.textContent = result.total === 1
      ? T.search.resultsOne
      : fill(T.search.results, { n: total });
    this._apply.textContent = fill(T.search.showResults, { n: total });
    this._renderPager(page, pages, T);
    if (this._failed) {
      this._games = [];
      this._list.innerHTML = `<p class="empty">${esc(T.search.failed)}</p>`;
      return;
    }
    this._games = result.games || [];
    if (!this._games.length) {
      this._list.innerHTML = `<p class="empty">${esc(T.emptyList.search)}</p>`;
      return;
    }
    this._list.innerHTML = listHtml(this._games, "search", T, this._hass, {
      showPlatforms: this._showPlatforms(),
      reminded: this._reminded(),
      plan: this._plan(),
    });
  }

  static getStubConfig(hass) {
    let entity = "";
    for (const entityId of Object.keys(hass?.entities || {})) {
      const info = gamePassInfo(hass, entityId);
      if (info?.platform === "all" && info.key === "recommendations") entity = entityId;
      else if (!entity && info?.platform === "all" && info.key === "new_games") entity = entityId;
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
        { name: "title", selector: { text: {} } },
      ],
      computeLabel: (schema) => (schema.name === "entity" ? F.anchor : F[schema.name]),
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
  esc, texts, supportHtml, daysText, languages: Object.keys(TEXT),
  facetsHtml, facetOptions, facetLabel, activeHtml, activeItems, priceLabel, groupTitle,
  searchGroups: SEARCH_GROUPS, searchSorts: SEARCH_SORTS,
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

if (!customElements.get(SEARCH_TYPE)) {
  customElements.define(SEARCH_TYPE, XboxGamePassSearchCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: SEARCH_TYPE,
    name: "Xbox Game Pass search",
    description:
      "Searches the whole Game Pass catalog by title, developer and publisher, with filters.",
    preview: false,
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
