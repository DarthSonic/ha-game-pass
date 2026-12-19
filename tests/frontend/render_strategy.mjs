// Runs the dashboard strategy and the game card's HTML builders outside a browser.
// Usage: node render_strategy.mjs <strategy.js> <hass.json> [config-json] [details.json]
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [, , strategyPath, hassPath, configJson, detailsPath] = process.argv;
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

// The reminders sensor, as the card reads it: { game id: [platforms] }.
const reminded = {};
for (const [entityId, state] of Object.entries(hass.states)) {
  if (hass.entities[entityId]?.translation_key !== "reminders") continue;
  for (const game of state.attributes.games || []) reminded[game.id] = game.reminders || [];
}

// What each game card of the dashboard shows, and the dialog of its first game.
const lists = [];
let dialog = null;
let remind = null;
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
      });
      lists.push({ entity: card.entity, kind: card.kind, count: games.length, html });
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

process.stdout.write(
  JSON.stringify({
    dashboard,
    suggestion: Strategy.getCreateSuggestions(hass),
    registered: context.customStrategies,
    cards: context.customCards,
    stub: Card.getStubConfig(hass),
    lists,
    dialog,
    remind,
  }),
);
