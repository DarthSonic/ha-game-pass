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

// What each game card of the dashboard shows, and the dialog of its first game.
const lists = [];
let dialog = null;
const details = detailsPath ? JSON.parse(readFileSync(detailsPath, "utf8")) : null;
for (const view of dashboard.views) {
  for (const section of view.sections || []) {
    for (const card of cards(section)) {
      if (card.type !== `custom:${"xbox-game-pass-games"}`) continue;
      const all = hass.states[card.entity]?.attributes?.games || [];
      const games = card.limit ? all.slice(0, card.limit) : all;
      const html = R.listHtml(games, card.kind, T, hass, { showPlatforms: card.show_platforms });
      lists.push({ entity: card.entity, kind: card.kind, count: games.length, html });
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
  }),
);
