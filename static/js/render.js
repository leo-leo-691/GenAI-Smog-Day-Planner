import { t } from "./i18n.js";
import { getLang, setLastPlanData } from "./state.js";

/**
 * Non-color text badges paired with semantic risk icon identifiers.
 */
export const ICON_TEXT = {
  "shield-check": "OK",
  "cloud-sun": "MOD",
  "alert-triangle": "SENS",
  "alert-octagon": "HIGH",
  skull: "VERY HIGH",
  ban: "HAZARD",
};

/**
 * Update the screen-reader-friendly status banner or hide it when cleared.
 * @param {string} message - Message to display; empty string hides the banner.
 * @param {"info" | "error"} [tone="info"] - Banner severity tone.
 */
export function setStatus(message, tone = "info") {
  const banner = document.getElementById("status-banner");
  if (!message) {
    banner.hidden = true;
    banner.textContent = "";
    banner.setAttribute("role", "status");
    banner.removeAttribute("data-tone");
    return;
  }
  banner.hidden = false;
  banner.setAttribute("role", tone === "error" ? "alert" : "status");
  banner.setAttribute("data-tone", tone);
  banner.textContent = message;
}

/**
 * Render advice cards for a single recommendation section.
 * @param {string} containerId - DOM container element ID.
 * @param {Array<object>} items - AdviceItem entries to render.
 */
export function renderAdviceCards(containerId, items) {
  const container = document.getElementById(containerId);
  container.replaceChildren();

  items.forEach((item) => {
    const article = document.createElement("article");
    article.className = "advice-item";

    const title = document.createElement("h4");
    title.textContent = item.title;

    const action = document.createElement("p");
    action.textContent = item.action;

    const why = document.createElement("p");
    why.className = "why-text";
    why.textContent = item.why_it_matters;

    const badge = document.createElement("span");
    badge.className = "impact-badge";
    badge.textContent = item.impact_badge;

    article.append(title, action, why, badge);
    container.appendChild(article);
  });
}

/**
 * Render the 12-hour forecast bar chart highlighting best and peak windows.
 * @param {Array<object>} hourly - Hourly forecast entries.
 * @param {object} risk - RiskAssessment payload containing window bounds.
 */
export function renderHourlyChart(hourly, risk) {
  const list = document.getElementById("hourly-chart");
  list.replaceChildren();
  const slice = hourly.slice(0, 12);
  if (!slice.length) {
    return;
  }

  const maxAqi = Math.max(100, ...slice.map((p) => p.us_aqi));
  const bestSet = new Set([
    risk.best_outdoor_window.start_hour,
    (risk.best_outdoor_window.start_hour + 1) % 24,
  ]);
  const worstSet = new Set([
    risk.worst_outdoor_window.start_hour,
    (risk.worst_outdoor_window.start_hour + 1) % 24,
  ]);

  slice.forEach((point) => {
    const li = document.createElement("li");
    li.className = "hour-bar-item";
    let tagText = "";
    if (bestSet.has(point.hour)) {
      li.setAttribute("data-window", "best");
      tagText = t("bestTag");
    } else if (worstSet.has(point.hour)) {
      li.setAttribute("data-window", "worst");
      tagText = t("peakTag");
    }

    const track = document.createElement("div");
    track.className = "hour-bar-track";
    track.setAttribute("aria-hidden", "true");

    const fill = document.createElement("div");
    fill.className = "hour-bar-fill";
    const pct = Math.max(8, Math.min(100, Math.round((point.us_aqi / maxAqi) * 100)));
    fill.style.height = `${pct}%`;
    track.appendChild(fill);

    const aqiSpan = document.createElement("span");
    aqiSpan.textContent = String(Math.round(point.us_aqi));

    const timeSpan = document.createElement("span");
    timeSpan.textContent = `${String(point.hour).padStart(2, "0")}:00`;

    const tagSpan = document.createElement("span");
    tagSpan.className = "hour-tag";
    tagSpan.textContent = tagText;

    li.setAttribute(
      "aria-label",
      `${String(point.hour).padStart(2, "0")}:00, AQI ${Math.round(point.us_aqi)}${tagText ? `, ${tagText}` : ""}`
    );
    li.append(aqiSpan, track, timeSpan, tagSpan);
    list.appendChild(li);
  });
}

/**
 * Render the complete smog-day plan results panel from an API response.
 * @param {object} data - PlanResponse payload from /api/v1/plan.
 */
export function renderPlan(data) {
  setLastPlanData(data);
  const { air_quality: aq, risk, impacts, advice } = data;
  const results = document.getElementById("results-section");
  const riskBanner = document.getElementById("risk-banner");

  riskBanner.setAttribute("data-risk", risk.risk_level);
  const place = aq.country ? `${aq.location_name}, ${aq.country}` : aq.location_name;
  document.getElementById("location-heading").textContent = place;
  document.getElementById("risk-icon-badge").textContent = ICON_TEXT[risk.risk_icon] || "AQI";
  document.getElementById("risk-label-text").textContent =
    getLang() === "hi" ? risk.risk_label_hi : risk.risk_label_en;
  document.getElementById("aqi-value").textContent = String(Math.round(risk.aqi));
  document.getElementById("advice-summary").textContent = advice.summary;

  document.getElementById("metric-pm25").textContent =
    `${risk.pm2_5.toFixed(1)} ug/m3 (${risk.who_pm25_ratio.toFixed(1)}x WHO)`;
  document.getElementById("metric-pm10").textContent = `${risk.pm10.toFixed(1)} ug/m3`;
  document.getElementById("metric-no2").textContent = `${risk.no2.toFixed(1)} ug/m3`;
  document.getElementById("metric-best-window").textContent = risk.best_outdoor_window.label;
  document.getElementById("metric-worst-window").textContent = risk.worst_outdoor_window.label;

  document.getElementById("advice-source-badge").textContent =
    advice.source === "gemini" ? t("sourceGemini") : t("sourceFallback");

  renderHourlyChart(aq.hourly, risk);
  renderAdviceCards("day-plan-list", advice.day_plan);
  renderAdviceCards("indoor-list", advice.indoor_hacks);
  renderAdviceCards("swaps-list", advice.low_emission_swaps);

  const impactsList = document.getElementById("impacts-list");
  impactsList.replaceChildren();
  impacts.forEach((impact) => {
    const li = document.createElement("li");
    const strong = document.createElement("strong");
    strong.textContent = `${impact.metric_label}: `;
    li.append(strong, document.createTextNode(`${impact.value_text} — ${impact.source_citation}`));
    impactsList.appendChild(li);
  });

  results.hidden = false;
}
