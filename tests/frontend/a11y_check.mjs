import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

import * as domMod from "../../static/js/dom.js";
import * as render from "../../static/js/render.js";
import * as state from "../../static/js/state.js";

const require = createRequire(import.meta.url);
const { JSDOM } = require("jsdom");
const axe = require("axe-core");

const rootDir = path.resolve(import.meta.dirname, "../..");
const html = fs.readFileSync(path.join(rootDir, "static/index.html"), "utf8");
const css = fs.readFileSync(path.join(rootDir, "static/styles.css"), "utf8");

const dom = new JSDOM(html, {
  url: "http://localhost:8080/",
  pretendToBeVisual: true,
  runScripts: "outside-only",
});

const styleEl = dom.window.document.createElement("style");
styleEl.textContent = css;
dom.window.document.head.appendChild(styleEl);
dom.window.eval(axe.source);

globalThis.window = dom.window;
globalThis.document = dom.window.document;

domMod.resetDomCache();
state.resetState();

async function runAxeAudit(label) {
  const results = await dom.window.axe.run(
    dom.window.document.documentElement,
    {
      runOnly: {
        type: "tag",
        values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"],
      },
      rules: {
        // jsdom does not compute layout/CSS color painting; contrast is verified in CSS palette.
        "color-contrast": { enabled: false },
      },
    },
  );

  if (results.violations.length > 0) {
    const details = results.violations
      .map((v) => `${v.id} (${v.impact}): ${v.help} [${v.nodes.length} nodes]`)
      .join("\n");
    assert.fail(`axe-core found WCAG violations in ${label}:\n${details}`);
  }
  console.log(
    `axe-core passed (${label}): ${results.passes.length} checks passed, 0 violations.`,
  );
}

await runAxeAudit("initial form state");

render.renderPlan({
  air_quality: {
    location_name: "Delhi",
    country: "India",
    hourly: [
      { hour: 8, us_aqi: 240 },
      { hour: 14, us_aqi: 155 },
    ],
  },
  risk: {
    aqi: 240,
    pm2_5: 150.0,
    pm10: 210.0,
    no2: 50.0,
    who_pm25_ratio: 10.0,
    risk_level: "very_unhealthy",
    risk_label_en: "Very Unhealthy",
    risk_label_hi: "बहुत अस्वस्थ",
    risk_icon: "skull",
    best_outdoor_window: { start_hour: 14, end_hour: 16, label: "14:00-16:00" },
    worst_outdoor_window: { start_hour: 8, end_hour: 10, label: "08:00-10:00" },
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
    summary: "Delhi is at US AQI 240 (Very Unhealthy).",
    day_plan: [
      {
        title: "Best window 14:00-16:00",
        action: "Use 14:00-16:00 for essential errands.",
        why_it_matters: "Why it matters: lowest afternoon AQI.",
        impact_badge: "-85 AQI points",
      },
    ],
    indoor_hacks: [
      {
        title: "Run HEPA purifier",
        action: "Keep bedroom doors shut and run purifier.",
        why_it_matters: "Why it matters: ~50%+ indoor PM2.5 drop.",
        impact_badge: "~50%+ indoor PM2.5 drop",
      },
    ],
    low_emission_swaps: [
      {
        title: "Use metro",
        action: "Replace solo car trips with metro.",
        why_it_matters: "Why it matters: ~1.35 kg CO2e/day avoided.",
        impact_badge: "~1.35 kg CO2e/day avoided",
      },
    ],
  },
});

await runAxeAudit("rendered results state");
