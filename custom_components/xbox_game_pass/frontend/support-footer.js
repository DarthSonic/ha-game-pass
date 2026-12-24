/* From the template ha-integration-template: change it there, not in a project.
 *
 * The footer of the dashboard: a low bar with links to support the project. Its x hides it for
 * 30 days. A view of the dashboard gets it with
 *
 *   view.footer = { card: { type: "custom:xbox-game-pass-support" }, max_width: 10000 };
 *
 * Home Assistant keeps a footer in sight at the bottom of the screen, on a long page above its
 * content. By default it is 600 px wide and centred; the large max_width makes it as wide as the
 * view.
 */

const TYPE = "xbox-game-pass-support";
const LINKS = {
  github: "https://github.com/sponsors/DarthSonic",
  kofi: "https://ko-fi.com/darthsonic",
};
// Where there is little room the buttons show only the name of the site.
const NAMES = { github: "GitHub", kofi: "Ko-fi" };
const TEXT = {
  en: {
    github: "Sponsor me on GitHub", kofi: "Support me on Ko-fi", close: "Hide for 30 days",
  },
  de: {
    github: "Auf GitHub sponsern", kofi: "Auf Ko-fi unterstützen", close: "Für 30 Tage ausblenden",
  },
  fr: {
    github: "Me soutenir sur GitHub", kofi: "Me soutenir sur Ko-fi",
    close: "Masquer pendant 30 jours",
  },
  es: {
    github: "Patrocíname en GitHub", kofi: "Apóyame en Ko-fi", close: "Ocultar durante 30 días",
  },
  it: {
    github: "Sponsorizzami su GitHub", kofi: "Sostienimi su Ko-fi",
    close: "Nascondi per 30 giorni",
  },
};

/* --- closed for 30 days ------------------------------------------------------------- */

// Home Assistant keeps the moment with the user, as it does for its own notices, so it counts on
// all their devices and needs no entity.
const KEY = "xbox_game_pass_support";
const PAUSE = 30 * 24 * 60 * 60 * 1000;
// What is kept, once for the footers of all views; undefined until Home Assistant has answered.
const state = { kept: undefined, asked: null };

function isClosed(kept, now) {
  // Measured in both directions: a clock that was wrong cannot hide the footer for good.
  return Math.abs(now - Date.parse(kept?.closed)) < PAUSE;
}

function ask(hass) {
  state.asked ??= (async () => {
    let kept = null;
    try {
      kept = (await hass.callWS({ type: "frontend/get_user_data", key: KEY })).value;
    } catch {
      // Without an answer the footer shows.
    }
    state.kept ??= kept ?? null;
  })();
  return state.asked;
}

/* --- the bar -------------------------------------------------------------------------- */

// Drawn here, like the buttons of the README: the dashboard loads nothing from other sites. The
// heart is Octicons' heart-fill (MIT, GitHub Inc.).
const MARKS = {
  github:
    '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="' +
    "M7.655 14.916v-.001h-.002l-.006-.003-.018-.01a22.066 22.066 0 0 1-3.744-2.584C2.045 " +
    "10.731 0 8.35 0 5.5 0 2.836 2.086 1 4.25 1 5.797 1 7.153 1.802 8 3.02 8.847 1.802 10.203 " +
    "1 11.75 1 13.914 1 16 2.836 16 5.5c0 2.85-2.044 5.231-3.886 6.818a22.094 22.094 0 0 " +
    "1-3.433 2.48 20.11 20.11 0 0 1-.31.17l-.018.01-.008.004a.75.75 0 0 1-.69 0Z" +
    '"/></svg>',
  kofi: '<ha-icon icon="mdi:coffee" aria-hidden="true"></ha-icon>',
};

function barHtml(T) {
  // Only texts of this file; nothing from outside may get in here without being escaped.
  const link = ([key, url]) =>
    `<a class="sponsor ${key}" href="${url}" target="_blank" rel="noreferrer noopener" ` +
    `title="${T[key]}" aria-label="${T[key]}">${MARKS[key]}` +
    `<span class="long">${T[key]}</span><span class="short">${NAMES[key]}</span></a>`;
  return (
    `<div class="support">${Object.entries(LINKS).map(link).join("")}` +
    `<button class="close" type="button" title="${T.close}" aria-label="${T.close}">` +
    `<ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button></div>`
  );
}

// In the colour of the page, a little darker and half transparent.
const STYLE = `
  :host { display: block; container-type: inline-size; }
  :host([hidden]) { display: none; }
  .support {
    display: flex; flex-wrap: wrap; justify-content: flex-end; align-items: center;
    gap: 6px 8px; padding: 6px 8px; border-radius: var(--ha-card-border-radius, 12px);
    background: color-mix(in srgb,
      color-mix(in srgb, var(--primary-background-color, #fafafa) 92%, #000) 60%, transparent);
    -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px);
  }
  .sponsor {
    box-sizing: border-box; display: inline-flex; align-items: center; gap: 6px;
    height: 24px; padding: 0 10px 0 8px; border-radius: 6px; white-space: nowrap;
    color: #202020; text-decoration: none; font-size: 12px; font-weight: 600; line-height: 1;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial,
      sans-serif;
  }
  .sponsor:hover { filter: brightness(1.07); }
  .sponsor:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .github { background: #ea4aaa; }
  .github svg { width: 14px; height: 14px; fill: #fff; }
  .kofi { background: #72a4f2; }
  .kofi ha-icon { --mdc-icon-size: 16px; color: #fff; }
  .close {
    position: relative; display: inline-flex; align-items: center; justify-content: center;
    width: 24px; height: 24px; padding: 0; border: 0; border-radius: 6px; background: none;
    color: var(--secondary-text-color, #727272); cursor: pointer; --mdc-icon-size: 16px;
  }
  .close::after { content: ""; position: absolute; inset: -6px -8px -6px -4px; } /* for fingers */
  .close:hover { color: var(--primary-text-color, #212121); }
  .close:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -2px; }
  .short { display: none; }
  @container (max-width: 480px) {
    .long { display: none; }
    .short { display: inline; }
  }
`;

class SupportCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
  }

  set hass(hass) {
    this._hass = hass;
    const language = String(hass.locale?.language || hass.language || "en").split("-")[0];
    const T = TEXT[language] || TEXT.en;
    if (this._texts !== T) this._draw(T); // once per language
    if (!this._asked) {
      this._asked = true;
      ask(hass).then(() => this._show());
    }
    this._show();
  }

  // Home Assistant sets it while the dashboard is edited.
  set preview(preview) {
    this._preview = preview;
    this._show();
  }

  connectedCallback() {
    this._show(); // it may have been closed in another view
  }

  _draw(T) {
    this._texts = T;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>${barHtml(T)}`;
    this.shadowRoot.querySelector(".close").addEventListener("click", () => this._close());
  }

  _show() {
    // Away until the answer is there, so a closed footer does not flash up; always there while
    // the dashboard is edited, else it could not be changed or removed.
    const hidden =
      !this._preview && (state.kept === undefined || isClosed(state.kept, Date.now()));
    if (hidden === this.hidden) return;
    this.hidden = hidden;
    // Home Assistant takes the bar of the footer away with the card.
    this.dispatchEvent(new Event("card-visibility-changed", { bubbles: true, composed: true }));
  }

  _close() {
    if (this._preview) return;
    const kept = { closed: new Date().toISOString() };
    state.kept = kept;
    this._show();
    // If it cannot be kept, the footer is back after the next reload.
    this._hass
      .callWS({ type: "frontend/set_user_data", key: KEY, value: kept })
      .catch(() => {});
  }

  getCardSize() {
    return 1;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto" };
  }
}

// Not in the card picker: it is the footer of the dashboard.
if (!customElements.get(TYPE)) customElements.define(TYPE, SupportCard);
