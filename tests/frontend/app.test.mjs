import test from "node:test";
import assert from "node:assert/strict";

import { fetchPlan } from "../../static/js/api.js";
import { getDom, resetDomCache } from "../../static/js/dom.js";
import { t } from "../../static/js/i18n.js";
import * as app from "../../static/js/main.js";
import * as render from "../../static/js/render.js";
import * as state from "../../static/js/state.js";

function createMockElement(id = "", tagName = "div") {
  const attrs = new Map();
  return {
    id,
    tagName: tagName.toUpperCase(),
    textContent: "",
    value: "",
    hidden: false,
    disabled: false,
    focused: false,
    className: "",
    children: [],
    style: {},
    setAttribute(name, val) {
      attrs.set(name, String(val));
    },
    getAttribute(name) {
      return attrs.has(name) ? attrs.get(name) : null;
    },
    removeAttribute(name) {
      attrs.delete(name);
    },
    append(...nodes) {
      this.children.push(...nodes);
    },
    appendChild(node) {
      this.children.push(node);
      return node;
    },
    replaceChildren(...nodes) {
      this.children = [...nodes];
    },
    focus() {
      this.focused = true;
    },
    addEventListener() {},
  };
}

function setupMockDom() {
  const ids = [
    "lang-en",
    "lang-hi",
    "planner-form",
    "city-input",
    "geo-btn",
    "clear-geo-btn",
    "geo-status",
    "commute-select",
    "cooking-select",
    "home-select",
    "purifier-select",
    "routine-note",
    "submit-btn",
    "status-banner",
    "results-section",
    "risk-banner",
    "location-heading",
    "risk-icon-badge",
    "risk-label-text",
    "aqi-value",
    "advice-summary",
    "advice-source-badge",
    "metric-pm25",
    "metric-pm10",
    "metric-no2",
    "metric-best-window",
    "metric-worst-window",
    "hourly-chart",
    "day-plan-list",
    "indoor-list",
    "swaps-list",
    "impacts-list",
  ];
  const registry = new Map(ids.map((id) => [id, createMockElement(id)]));
  registry.get("commute-select").value = "bus_metro";
  registry.get("cooking-select").value = "lpg";
  registry.get("home-select").value = "apartment_sealed";
  registry.get("purifier-select").value = "false";
  registry.get("results-section").hidden = true;

  globalThis.document = {
    documentElement: { lang: "en" },
    getElementById(id) {
      return registry.get(id) || null;
    },
    querySelectorAll(selector) {
      if (selector === "[data-i18n]") {
        return [];
      }
      if (selector === 'input[name="household"]:checked') {
        return [{ value: "kids" }];
      }
      return [];
    },
    createElement(tag) {
      return createMockElement("", tag);
    },
    createTextNode(text) {
      return { textContent: text };
    },
    addEventListener() {},
  };

  resetDomCache();
  return registry;
}

const samplePlan = {
  air_quality: {
    location_name: "Delhi",
    country: "India",
    hourly: [
      { hour: 13, us_aqi: 145 },
      { hour: 14, us_aqi: 138 },
      { hour: 19, us_aqi: 245 },
    ],
  },
  risk: {
    aqi: 215,
    pm2_5: 128.5,
    pm10: 192.0,
    no2: 47.0,
    who_pm25_ratio: 8.6,
    risk_level: "very_unhealthy",
    risk_label_en: "Very Unhealthy",
    risk_label_hi: "बहुत अस्वस्थ",
    risk_icon: "skull",
    best_outdoor_window: { start_hour: 13, end_hour: 15, label: "13:00-15:00" },
    worst_outdoor_window: {
      start_hour: 19,
      end_hour: 21,
      label: "19:00-21:00",
    },
  },
  impacts: [
    {
      metric_label: "Mask filtration",
      value_text: "80% conservative exposure drop",
      source_citation: "NIOSH 42 CFR Part 84",
    },
  ],
  advice: {
    language: "en",
    source: "deterministic_fallback",
    summary: "Delhi is at US AQI 215 (Very Unhealthy).",
    day_plan: [
      {
        title: "Best window 13:00-15:00",
        action: "Step out only for essentials.",
        why_it_matters: "Why it matters: lower afternoon concentration.",
        impact_badge: "-107 AQI points",
      },
    ],
    indoor_hacks: [
      {
        title: "Seal drafts",
        action: "Keep windows closed during peak smog.",
        why_it_matters: "Why it matters: reduces indoor PM2.5.",
        impact_badge: "Indoor sealing",
      },
    ],
    low_emission_swaps: [
      {
        title: "Use metro",
        action: "Avoid solo petrol car trips.",
        why_it_matters: "Why it matters: ~1.35 kg CO2e/day avoided.",
        impact_badge: "~1.35 kg CO2e/day avoided",
      },
    ],
  },
};

test("form validation blocks empty city without GPS and focuses city input", async () => {
  const dom = setupMockDom();
  let fetchCalled = false;
  globalThis.fetch = async () => {
    fetchCalled = true;
    throw new Error("should not be called");
  };

  state.resetState();
  await app.handleSubmit({ preventDefault() {} });

  const cityInput = dom.get("city-input");
  const statusBanner = dom.get("status-banner");
  assert.equal(fetchCalled, false);
  assert.equal(cityInput.focused, true);
  assert.equal(cityInput.getAttribute("aria-invalid"), "true");
  assert.equal(statusBanner.hidden, false);
  assert.equal(statusBanner.getAttribute("data-tone"), "error");
  assert.equal(statusBanner.getAttribute("role"), "alert");
});

test("renderPlan displays risk level, non-color badge, advice sections, and Hindi toggle", () => {
  const dom = setupMockDom();
  state.resetState();

  render.renderPlan(samplePlan);

  assert.equal(dom.get("results-section").hidden, false);
  assert.equal(
    dom.get("risk-banner").getAttribute("data-risk"),
    "very_unhealthy",
  );
  assert.equal(dom.get("risk-icon-badge").textContent, "VERY HIGH");
  assert.equal(dom.get("risk-label-text").textContent, "Very Unhealthy");
  assert.equal(dom.get("aqi-value").textContent, "215");
  assert.equal(dom.get("day-plan-list").children.length, 1);
  assert.equal(dom.get("indoor-list").children.length, 1);
  assert.equal(dom.get("swaps-list").children.length, 1);
  assert.equal(dom.get("hourly-chart").children.length, 3);

  app.applyLanguage("hi");
  assert.equal(globalThis.document.documentElement.lang, "hi");
  assert.equal(dom.get("risk-label-text").textContent, "बहुत अस्वस्थ");
});

test("handleSubmit surfaces API error state cleanly and restores button", async () => {
  const dom = setupMockDom();
  dom.get("city-input").value = "Delhi";

  globalThis.fetch = async () => ({
    ok: false,
    json: async () => ({ detail: "City not found." }),
  });

  state.resetState();
  await app.handleSubmit({ preventDefault() {} });

  assert.equal(dom.get("status-banner").hidden, false);
  assert.equal(dom.get("status-banner").getAttribute("data-tone"), "error");
  assert.equal(dom.get("status-banner").textContent, "City not found.");
  assert.equal(dom.get("submit-btn").disabled, false);
  assert.equal(dom.get("results-section").getAttribute("aria-busy"), null);
});

test("i18n t() falls back cleanly for missing keys and unknown languages", () => {
  assert.equal(t("non_existent_key"), "non_existent_key");
  assert.equal(t("appTitle", "fr"), "Smog-Day Planner");
  assert.equal(t("appTitle", "hi"), "स्मॉग-डे प्लानर");
});

test("state.js setters, getters, and resetState behave deterministically", () => {
  state.resetState();
  assert.equal(state.getLang(), "en");
  assert.equal(state.getActiveCoords(), null);
  assert.equal(state.getLastPlanData(), null);

  state.setLang("hi");
  assert.equal(state.getLang(), "hi");
  state.setLang("unknown");
  assert.equal(state.getLang(), "en");

  const coords = { latitude: 28.65, longitude: 77.23 };
  state.setActiveCoords(coords);
  assert.deepEqual(state.getActiveCoords(), coords);

  state.setLastPlanData(samplePlan);
  assert.equal(state.getLastPlanData(), samplePlan);

  state.resetState();
  assert.equal(state.getLang(), "en");
  assert.equal(state.getActiveCoords(), null);
  assert.equal(state.getLastPlanData(), null);
});

test("api.js fetchPlan handles success, non-2xx errors, and network failures", async () => {
  const payload = {
    city: "Delhi",
    latitude: null,
    longitude: null,
    household: ["kids"],
    commute_mode: "car",
    cooking_fuel: "lpg",
    home_type: "apartment_sealed",
    has_air_purifier: false,
    language: "en",
    routine_note: "",
  };

  globalThis.fetch = async () => ({
    ok: true,
    json: async () => samplePlan,
  });
  const okResult = await fetchPlan(payload);
  assert.equal(okResult.risk.aqi, 215);

  globalThis.fetch = async () => ({
    ok: false,
    json: async () => ({ detail: "Rate limit exceeded." }),
  });
  await assert.rejects(() => fetchPlan(payload), /Rate limit exceeded\./);

  globalThis.fetch = async () => {
    throw new TypeError("Failed to fetch");
  };
  await assert.rejects(
    () => fetchPlan(payload),
    /Unable to reach server\. Please check your connection\./,
  );
});

test("dom.js getDom() returns frozen object and throws on missing required element", () => {
  setupMockDom();
  const dom = getDom();
  assert.equal(Object.isFrozen(dom), true);
  assert.equal(getDom(), dom);

  globalThis.document = {
    getElementById(id) {
      return id === "city-input" ? null : createMockElement(id);
    },
  };
  resetDomCache();
  assert.throws(() => getDom(), /Missing required DOM element: #city-input/);
});
