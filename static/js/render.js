// @ts-check

import { getDom } from "./dom.js";
import { t } from "./i18n.js";
import { getLang, setLastPlanData } from "./state.js";

/**
 * @typedef {import("./api.js").AdviceItem} AdviceItem
 * @typedef {import("./api.js").HourlyPoint} HourlyPoint
 * @typedef {import("./api.js").ImpactEstimate} ImpactEstimate
 * @typedef {import("./api.js").PlanResponse} PlanResponse
 * @typedef {import("./api.js").RiskAssessment} RiskAssessment
 */

/**
 * Non-color text badges paired with semantic risk icon identifiers.
 * @type {Record<string, string>}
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
  const { statusBanner: banner } = getDom();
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
 * Render advice cards inside a target section container element.
 * @param {HTMLElement} container - Target container element.
 * @param {AdviceItem[]} items - AdviceItem entries to render.
 */
export function renderAdviceCards(container, items) {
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
 * Build one accessible list item representing a single forecast hour bar.
 * @param {HourlyPoint} point - Forecast data point.
 * @param {number} maxAqi - Scale ceiling for bar height calculation.
 * @param {Set<number>} bestSet - Hours included in best outdoor window.
 * @param {Set<number>} worstSet - Hours included in peak smog window.
 * @returns {HTMLLIElement} Constructed chart bar list element.
 */
function createHourlyBar(point, maxAqi, bestSet, worstSet) {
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
  const pct = Math.max(
    8,
    Math.min(100, Math.round((point.us_aqi / maxAqi) * 100)),
  );
  fill.style.height = `${pct}%`;
  track.appendChild(fill);

  const aqiSpan = document.createElement("span");
  aqiSpan.textContent = String(Math.round(point.us_aqi));

  const hourLabel = `${String(point.hour).padStart(2, "0")}:00`;
  const timeSpan = document.createElement("span");
  timeSpan.textContent = hourLabel;

  const tagSpan = document.createElement("span");
  tagSpan.className = "hour-tag";
  tagSpan.textContent = tagText;

  li.setAttribute(
    "aria-label",
    `${hourLabel}, AQI ${Math.round(point.us_aqi)}${tagText ? `, ${tagText}` : ""}`,
  );
  li.append(aqiSpan, track, timeSpan, tagSpan);
  return li;
}

/**
 * Render the 12-hour forecast bar chart highlighting best and peak windows.
 * @param {HourlyPoint[]} hourly - Hourly forecast entries.
 * @param {RiskAssessment} risk - RiskAssessment payload containing window bounds.
 */
export function renderHourlyChart(hourly, risk) {
  const { hourlyChart: list } = getDom();
  list.replaceChildren();
  const slice = hourly.slice(0, 12);
  if (!slice.length) {
    return;
  }

  const maxAqi = Math.max(100, ...slice.map((p) => p.us_aqi));
  const bestStart = risk.best_outdoor_window.start_hour;
  const worstStart = risk.worst_outdoor_window.start_hour;
  const bestSet = new Set([bestStart, (bestStart + 1) % 24]);
  const worstSet = new Set([worstStart, (worstStart + 1) % 24]);

  slice.forEach((point) => {
    list.appendChild(createHourlyBar(point, maxAqi, bestSet, worstSet));
  });
}

/**
 * Populate risk summary banner and pollutant metrics strip.
 * @param {PlanResponse} data - Validated API response payload.
 */
function renderRiskSummary(data) {
  const dom = getDom();
  const { air_quality: aq, risk, advice } = data;
  dom.riskBanner.setAttribute("data-risk", risk.risk_level);
  dom.locationHeading.textContent = aq.country
    ? `${aq.location_name}, ${aq.country}`
    : aq.location_name;
  dom.riskIconBadge.textContent = ICON_TEXT[risk.risk_icon] || "AQI";
  dom.riskLabelText.textContent =
    getLang() === "hi" ? risk.risk_label_hi : risk.risk_label_en;
  dom.aqiValue.textContent = String(Math.round(risk.aqi));
  dom.adviceSummary.textContent = advice.summary;

  dom.metricPm25.textContent = `${risk.pm2_5.toFixed(1)} ug/m3 (${risk.who_pm25_ratio.toFixed(1)}x WHO)`;
  dom.metricPm10.textContent = `${risk.pm10.toFixed(1)} ug/m3`;
  dom.metricNo2.textContent = `${risk.no2.toFixed(1)} ug/m3`;
  dom.metricBestWindow.textContent = risk.best_outdoor_window.label;
  dom.metricWorstWindow.textContent = risk.worst_outdoor_window.label;
  dom.adviceSourceBadge.textContent =
    advice.source === "gemini" ? t("sourceGemini") : t("sourceFallback");
}

/**
 * Populate documented impact estimates and citations list.
 * @param {ImpactEstimate[]} impacts - List of calculated impacts.
 */
function renderImpacts(impacts) {
  const { impactsList } = getDom();
  impactsList.replaceChildren();
  impacts.forEach((impact) => {
    const li = document.createElement("li");
    const strong = document.createElement("strong");
    strong.textContent = `${impact.metric_label}: `;
    li.append(
      strong,
      document.createTextNode(
        `${impact.value_text} — ${impact.source_citation}`,
      ),
    );
    impactsList.appendChild(li);
  });
}

/**
 * Render the complete smog-day plan results panel from an API response.
 * @param {PlanResponse} data - PlanResponse payload from /api/v1/plan.
 */
export function renderPlan(data) {
  setLastPlanData(data);
  const dom = getDom();
  renderRiskSummary(data);
  renderHourlyChart(data.air_quality.hourly, data.risk);
  renderAdviceCards(dom.dayPlanList, data.advice.day_plan);
  renderAdviceCards(dom.indoorList, data.advice.indoor_hacks);
  renderAdviceCards(dom.swapsList, data.advice.low_emission_swaps);
  renderImpacts(data.impacts);
  dom.resultsSection.hidden = false;
}
