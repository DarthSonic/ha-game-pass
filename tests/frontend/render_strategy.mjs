// Runs the dashboard strategy and the game card's HTML builders outside a browser.
// Usage: node render_strategy.mjs <strategy.js> <hass.json> [config-json] [details.json]
//        [search.json]
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [, , strategyPath, hassPath, configJson, detailsPath, searchPath] = process.argv;
const elements = {};
const context = {
  HTMLElement: class {},
  customElements: {
    get: (name) => elements[name],
    define: (name, cls) => {
      elements[name] = cls;
    },
  },
  console,
};
context.window = context;
vm.createContext(context);
vm.runInContext(readFileSync(strategyPath, "utf8"), context, { filename: strategyPath });

const Strategy = elements["ll-strategy-dashboard-xbox-game-pass"];
const Card = elements["xbox-game-pass-games"];
const R = Card.render;
const hass = JSON.parse(readFileSync(hassPath, "utf8"));
const dashboard = await Strategy.generate(JSON.parse(configJson || "{}"), hass);
const T = R.texts(hass);

function* cards(card) {
  yield card;
  if (card.card) yield* cards(card.card);
  for (const child of card.cards || []) yield* cards(child);
}

// The watchlist sensor, as the card reads it: { game id: [platforms with a reminder] } of
// every watched game, and the plan of the entry.
const reminded = {};
let plan = "";
for (const [entityId, state] of Object.entries(hass.states)) {
  if (hass.entities[entityId]?.translation_key !== "reminders") continue;
  for (const game of state.attributes.games || []) reminded[game.id] = game.reminders || [];
  plan = state.attributes.plan || "";
}

// The plan tag of made-up games, by the platforms and plans Microsoft lists for them.
const PLAN_CASES = {
  essential: { game_pass: ["console", "pc"], tiers: ["ultimate", "premium", "essential"] },
  premium: { game_pass: ["console"], tiers: ["ultimate", "pc_game_pass", "premium"] },
  pc_only: { game_pass: ["pc"], tiers: ["ultimate", "pc_game_pass"] },
  both: { game_pass: ["console", "pc"], tiers: ["ultimate", "pc_game_pass"] },
  ea_play: { game_pass: ["ea_play"], tiers: ["ultimate"], ea_play: true },
  ultimate: { game_pass: ["console"], tiers: ["ultimate"] },
  console_only: { game_pass: ["console"], tiers: ["ultimate", "pc_game_pass"], ea_play: true },
  ubisoft: { game_pass: ["ubisoft"], tiers: ["ultimate"] },
  gone: { game_pass: [], tiers: ["ultimate", "essential"], watch: "gone" },
};
const plans = Object.fromEntries(
  Object.entries(PLAN_CASES).map(([name, game]) => [name, R.neededPlan(game)]),
);

// What each game card of the dashboard shows, and the dialog of its first game.
const lists = [];
let dialog = null;
let remind = null;
const watch = {};
const details = detailsPath ? JSON.parse(readFileSync(detailsPath, "utf8")) : null;
for (const view of dashboard.views) {
  for (const section of view.sections || []) {
    for (const card of cards(section)) {
      if (card.type !== `custom:${"xbox-game-pass-games"}`) continue;
      const all = hass.states[card.entity]?.attributes?.games || [];
      const games = card.limit ? all.slice(0, card.limit) : all;
      const html = R.listHtml(games, card.kind, T, hass, {
        showPlatforms: card.show_platforms,
        reminded,
        plan,
      });
      lists.push({ entity: card.entity, kind: card.kind, count: games.length, html });
      if (card.kind === "reminders") {
        // The watch part of the dialog of each watched game, before and after the status.
        for (const game of games) {
          const block = (status) => R.remindHtml(game, card.kind, T, { reminded, status });
          const listening = (value) =>
            Object.fromEntries(["console", "pc", "ea_play"].map((p) => [p, value]));
          watch[game.title] = {
            loading: block(null),
            all: block({
              listening: listening(true), watchlist: listening(true), watch_days: 3,
              outdated: false,
            }),
            one_day: block({
              listening: listening(true), watchlist: listening(true), watch_days: 1,
              outdated: false,
            }),
            no_days: block({
              listening: listening(false), watchlist: { ...listening(false), pc: true },
              watch_days: 0, outdated: false,
            }),
            other_platform: block({
              listening: listening(true), watchlist: { ...listening(false), ea_play: true },
              watch_days: 3, outdated: false,
            }),
            none: block({
              listening: listening(false), watchlist: listening(false), watch_days: 3,
              outdated: false,
            }),
            silent: block({
              listening: listening(true), watchlist: listening(false), watch_days: 0,
              outdated: false,
            }),
            outdated: block({
              listening: listening(true), watchlist: listening(false), watch_days: 3,
              outdated: true,
            }),
            status: R.statusText(game, card.kind, T, hass),
            unwatched: R.remindHtml(game, card.kind, T, { reminded: {}, status: null }),
          };
        }
      }
      if (!remind && card.kind === "coming" && games.length) {
        // The reminder part of the dialog of the first announced game, for each answer
        // of the status command.
        const game = games[0];
        const block = (status, extra = {}) =>
          R.remindHtml(game, card.kind, T, { reminded, status, ...extra });
        const listening = (value) =>
          Object.fromEntries(["console", "pc", "ea_play"].map((p) => [p, value]));
        // The same game in a list of one platform: a bell only for that platform.
        const single = (platform) =>
          R.listHtml([{ ...game, game_pass: [platform] }], card.kind, T, hass, { reminded });
        remind = {
          console: single("console"),
          pc: single("pc"),
          game: game.title,
          platforms: R.remindPlatforms(game, card.kind, reminded),
          loading: block(null),
          none: block({ listening: listening(false), outdated: false }),
          some: block({ listening: { ...listening(true), pc: false }, outdated: false }),
          outdated: block({ listening: listening(false), outdated: true }),
          all: block({ listening: listening(true), outdated: false }),
          busy: block(null, { pending: ["pc"], error: "Fehler <b>" }),
          dialog: R.dialogHtml(game, null, "loading", {
            kind: card.kind, T, hass, showPlatforms: card.show_platforms, trailers: "none",
            remind: { reminded, status: null },
          }),
        };
      }
      if (!dialog && games.length && details) {
        const ctx = { kind: card.kind, T, hass, showPlatforms: card.show_platforms, trailers: "hlsjs" };
        dialog = {
          game: games[0].title,
          loading: R.dialogHtml(games[0], null, "loading", ctx),
          done: R.dialogHtml(games[0], details, "done", ctx),
          native: R.dialogHtml(games[0], details, "done", { ...ctx, trailers: "native" }),
          no_video: R.dialogHtml(games[0], details, "done", { ...ctx, trailers: "none" }),
          failed: R.dialogHtml(games[0], null, "error", { ...ctx, trailers: "none" }),
        };
      }
    }
  }
}

// The search card on an answer of search_catalog: its filters, the chosen values and the games.
let search = null;
if (searchPath) {
  // answer: asked with filters; whole: asked without any, for the long filters.
  const { answer, filters, whole } = JSON.parse(readFileSync(searchPath, "utf8"));
  const facetsOf = (a) => ({ facets: a.facets, price_limits: a.price_limits, currency: a.currency });
  const facets = facetsOf(answer);
  const all = facetsOf(whole);
  const state = (extra = {}) => ({
    filters, open: {}, expanded: {}, narrow: {}, ...extra,
  });
  const unfiltered = (extra = {}) => ({ ...state(extra), filters: {} });
  const many = R.searchGroups.find(
    (group) => (whole.facets[group] || []).filter(([, n]) => n > 0).length > 12,
  );
  const narrow = many ? whole.facets[many][0][0].slice(0, 4) : "";
  search = {
    many,
    facets: R.facetsHtml(facets, state(), T, hass),
    long: many ? R.facetsHtml(all, unfiltered(), T, hass) : "",
    expanded: many ? R.facetsHtml(all, unfiltered({ expanded: { [many]: true } }), T, hass) : "",
    narrowed: many ? R.facetsHtml(all, unfiltered({ narrow: { [many]: narrow } }), T, hass) : "",
    narrow,
    closed: R.facetsHtml(facets, state({ open: { platform: false } }), T, hass),
    active: R.activeHtml(R.activeItems(filters), facets, T, hass),
    games: R.listHtml(answer.games, "search", T, hass, { showPlatforms: true, reminded, plan }),
    prices: ["free", "0", "1", "2", "3"].map((value) => R.priceLabel(value, T, hass, facets)),
    labels: Object.fromEntries(
      R.searchGroups.map((group) => [
        group,
        (answer.facets[group] || []).map(([value]) => R.facetLabel(group, value, T, hass, facets)),
      ]),
    ),
    titles: Object.fromEntries(R.searchGroups.map((group) => [group, R.groupTitle(group, T)])),
  };
}

process.stdout.write(
  JSON.stringify({
    search,
    dashboard,
    suggestion: Strategy.getCreateSuggestions(hass),
    registered: context.customStrategies,
    cards: context.customCards,
    stub: Card.getStubConfig(hass),
    lists,
    dialog,
    remind,
    watch,
    plans,
    plan,
    support: R.supportHtml(T),
    // Every language's texts, and the days left of a game in its last days.
    texts: Object.fromEntries(R.languages.map((language) => [language, R.texts({ language })])),
    days: Object.fromEntries([3, 1, 0].map((n) => [n, R.daysText({ days_left: n }, T)])),
  }),
);
