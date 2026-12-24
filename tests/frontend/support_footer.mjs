// From the template ha-integration-template: change it there, not in a project.
// Runs the footer of the dashboard outside a browser: when it shows, and what its x does.
// Usage: node support_footer.mjs <file.js> <element name>; prints the results as JSON.
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [, , file, type] = process.argv;
const code = readFileSync(file, "utf8");
const NOW = Date.parse("2026-12-24T12:00:00Z");
const DAY = 24 * 60 * 60 * 1000;
const ago = (days) => ({ closed: new Date(NOW - days * DAY).toISOString() });
const settled = () => new Promise((resolve) => setImmediate(resolve));

class FixedDate extends Date {
  constructor(...args) {
    super(...(args.length ? args : [NOW]));
  }

  static now() {
    return NOW;
  }
}

// What the card uses of an element of the browser.
class FakeElement {
  hidden = false;
  events = [];

  attachShadow() {
    this.button = { addEventListener: (_, listener) => (this.click = listener) };
    this.shadowRoot = { innerHTML: "", querySelector: () => this.button };
    return this.shadowRoot;
  }

  dispatchEvent(event) {
    this.events.push(event.type);
  }
}

// A page that has just been loaded, with Home Assistant keeping `kept` for the user.
function page(kept, { fails = false, language = "en" } = {}) {
  const elements = {};
  const context = {
    HTMLElement: FakeElement,
    Date: FixedDate,
    Event,
    customElements: {
      get: (name) => elements[name],
      define: (name, cls) => {
        elements[name] = cls;
      },
    },
    console,
  };
  context.window = context;
  vm.runInContext(code, vm.createContext(context), { filename: file });
  const sent = [];
  const hass = {
    locale: { language },
    callWS: async (message) => {
      sent.push(JSON.parse(JSON.stringify(message)));
      if (fails) throw new Error("no answer");
      return message.type === "frontend/get_user_data" ? { value: kept } : null;
    },
  };
  // The order of Home Assistant's hui-card: configuration, hass, preview, then the document.
  const card = (preview = false) => {
    const element = new elements[type]();
    element.setConfig({ type: `custom:${type}` });
    element.hass = hass;
    element.preview = preview;
    element.connectedCallback();
    return element;
  };
  return { card, hass, sent };
}

async function shows(kept, options) {
  const { card } = page(kept, options);
  const element = card();
  await settled();
  return !element.hidden;
}

function html(language) {
  return page(null, { language }).card().shadowRoot.innerHTML;
}

const result = {
  html: Object.fromEntries(
    ["en", "de", "fr", "es", "it", "de-AT", "pt-BR"].map((code) => [code, html(code)]),
  ),
  never: await shows(null),
  missing: await shows(undefined),
  closed_now: await shows(ago(0)),
  after_29_days: await shows(ago(29)),
  after_31_days: await shows(ago(31)),
  clock_a_little_ahead: await shows(ago(-0.01)),
  clock_far_ahead: await shows(ago(-31)),
  garbage: await Promise.all(["x", 5, [], {}, { closed: "x" }, { closed: {} }].map((v) => shows(v))),
  no_answer: await shows(null, { fails: true }),
};

{
  // Nothing flashes up: the card is away until the answer is there.
  const { card } = page(null);
  const element = card();
  result.before_answer = !element.hidden;
  await settled();
  result.after_answer = !element.hidden;
}
{
  // The x takes the footers of all views away, and Home Assistant is told once.
  const { card, hass, sent } = page(null);
  const [first, second, third] = [card(), card(), card()];
  await settled();
  const before = first.events.length;
  first.click();
  result.clicked = !first.hidden;
  result.click_events = first.events.slice(before);
  second.connectedCallback(); // the view is opened again
  third.hass = hass; // the view is told of a new state
  result.other_views = [!second.hidden, !third.hidden];
  await settled();
  result.sent = sent;
}
{
  // If it cannot be kept, it is closed for this page.
  const { card } = page(null, { fails: true });
  const element = card();
  await settled();
  element.click();
  await settled();
  result.clicked_not_kept = !element.hidden;
}
{
  // In the editor it always shows, and its x does nothing.
  const { card, sent } = page(ago(1));
  const element = card(true);
  await settled();
  result.editor = !element.hidden;
  element.click();
  await settled();
  result.editor_clicked = !element.hidden;
  result.editor_sent = sent.map((message) => message.type);
  element.preview = false;
  result.editor_left = !element.hidden;
}
process.stdout.write(JSON.stringify(result));
