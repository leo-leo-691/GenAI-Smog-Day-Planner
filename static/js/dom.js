// @ts-check

/**
 * @typedef {object} DomRegistry
 * @property {HTMLButtonElement} langEn
 * @property {HTMLButtonElement} langHi
 * @property {HTMLFormElement} plannerForm
 * @property {HTMLInputElement} cityInput
 * @property {HTMLButtonElement} geoBtn
 * @property {HTMLButtonElement} clearGeoBtn
 * @property {HTMLElement} geoStatus
 * @property {HTMLSelectElement} commuteSelect
 * @property {HTMLSelectElement} cookingSelect
 * @property {HTMLSelectElement} homeSelect
 * @property {HTMLSelectElement} purifierSelect
 * @property {HTMLInputElement} routineNote
 * @property {HTMLButtonElement} submitBtn
 * @property {HTMLElement} statusBanner
 * @property {HTMLElement} resultsSection
 * @property {HTMLElement} riskBanner
 * @property {HTMLElement} locationHeading
 * @property {HTMLElement} riskIconBadge
 * @property {HTMLElement} riskLabelText
 * @property {HTMLElement} aqiValue
 * @property {HTMLElement} adviceSummary
 * @property {HTMLElement} adviceSourceBadge
 * @property {HTMLElement} metricPm25
 * @property {HTMLElement} metricPm10
 * @property {HTMLElement} metricNo2
 * @property {HTMLElement} metricBestWindow
 * @property {HTMLElement} metricWorstWindow
 * @property {HTMLElement} hourlyChart
 * @property {HTMLElement} dayPlanList
 * @property {HTMLElement} indoorList
 * @property {HTMLElement} swapsList
 * @property {HTMLElement} impactsList
 */

/** @type {Readonly<DomRegistry> | null} */
let cachedDom = null;

/** @type {Document | null} */
let cachedDoc = null;

/**
 * Look up a required element by ID or throw an explicit error.
 * @param {string} id - Element ID without '#'.
 * @returns {HTMLElement} Matching DOM element.
 */
function requireElement(id) {
  const el = document.getElementById(id);
  if (!el) {
    throw new Error(`Missing required DOM element: #${id}`);
  }
  return el;
}

/**
 * Look up and return all required UI DOM references once per document as a frozen object.
 * @returns {Readonly<DomRegistry>} Frozen registry of required UI elements.
 */
export function getDom() {
  if (cachedDom && cachedDoc === document) {
    return cachedDom;
  }
  cachedDoc = document;
  const registry = Object.freeze({
    langEn: /** @type {HTMLButtonElement} */ (requireElement("lang-en")),
    langHi: /** @type {HTMLButtonElement} */ (requireElement("lang-hi")),
    plannerForm: /** @type {HTMLFormElement} */ (
      requireElement("planner-form")
    ),
    cityInput: /** @type {HTMLInputElement} */ (requireElement("city-input")),
    geoBtn: /** @type {HTMLButtonElement} */ (requireElement("geo-btn")),
    clearGeoBtn: /** @type {HTMLButtonElement} */ (
      requireElement("clear-geo-btn")
    ),
    geoStatus: requireElement("geo-status"),
    commuteSelect: /** @type {HTMLSelectElement} */ (
      requireElement("commute-select")
    ),
    cookingSelect: /** @type {HTMLSelectElement} */ (
      requireElement("cooking-select")
    ),
    homeSelect: /** @type {HTMLSelectElement} */ (
      requireElement("home-select")
    ),
    purifierSelect: /** @type {HTMLSelectElement} */ (
      requireElement("purifier-select")
    ),
    routineNote: /** @type {HTMLInputElement} */ (
      requireElement("routine-note")
    ),
    submitBtn: /** @type {HTMLButtonElement} */ (requireElement("submit-btn")),
    statusBanner: requireElement("status-banner"),
    resultsSection: requireElement("results-section"),
    riskBanner: requireElement("risk-banner"),
    locationHeading: requireElement("location-heading"),
    riskIconBadge: requireElement("risk-icon-badge"),
    riskLabelText: requireElement("risk-label-text"),
    aqiValue: requireElement("aqi-value"),
    adviceSummary: requireElement("advice-summary"),
    adviceSourceBadge: requireElement("advice-source-badge"),
    metricPm25: requireElement("metric-pm25"),
    metricPm10: requireElement("metric-pm10"),
    metricNo2: requireElement("metric-no2"),
    metricBestWindow: requireElement("metric-best-window"),
    metricWorstWindow: requireElement("metric-worst-window"),
    hourlyChart: requireElement("hourly-chart"),
    dayPlanList: requireElement("day-plan-list"),
    indoorList: requireElement("indoor-list"),
    swapsList: requireElement("swaps-list"),
    impactsList: requireElement("impacts-list"),
  });
  cachedDom = registry;
  return registry;
}

/**
 * Clear cached DOM references (intended for isolated test harnesses).
 */
export function resetDomCache() {
  cachedDom = null;
  cachedDoc = null;
}
