// @ts-check

import { fetchPlan } from "./api.js";
import { getDom, resetDomCache } from "./dom.js";
import { t } from "./i18n.js";
import { renderPlan, setStatus } from "./render.js";
import {
  getActiveCoords,
  getLang,
  getLastPlanData,
  resetState,
  setActiveCoords,
  setLang,
} from "./state.js";

/**
 * @typedef {import("./api.js").PlanPayload} PlanPayload
 */

export { resetDomCache, resetState };

/**
 * Switch the active UI language and re-render localized strings and results.
 * @param {"en" | "hi"} lang - Target language code.
 */
export function applyLanguage(lang) {
  setLang(lang);
  const currentLang = getLang();
  const dom = getDom();
  document.documentElement.lang = currentLang;

  dom.langEn.setAttribute("aria-pressed", String(currentLang === "en"));
  dom.langHi.setAttribute("aria-pressed", String(currentLang === "hi"));

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (key) {
      el.textContent = t(key);
    }
  });

  dom.cityInput.setAttribute("placeholder", t("cityPlaceholder"));
  dom.routineNote.setAttribute("placeholder", t("notePlaceholder"));

  const activeCoords = getActiveCoords();
  if (activeCoords) {
    dom.geoStatus.textContent = `${t("geoActive")} ${activeCoords.latitude.toFixed(3)}, ${activeCoords.longitude.toFixed(3)}`;
  }

  const lastPlanData = getLastPlanData();
  if (lastPlanData) {
    renderPlan(lastPlanData);
  }
}

/**
 * Collect form inputs into a PlanPayload request object.
 * @param {string} city - Trimmed city string.
 * @returns {PlanPayload} Serialized request payload.
 */
function buildPayload(city) {
  const dom = getDom();
  const activeCoords = getActiveCoords();
  const household = Array.from(
    document.querySelectorAll('input[name="household"]:checked'),
  ).map((el) => /** @type {HTMLInputElement} */ (el).value);

  return {
    city: city || null,
    latitude: activeCoords ? activeCoords.latitude : null,
    longitude: activeCoords ? activeCoords.longitude : null,
    household,
    commute_mode: dom.commuteSelect.value,
    cooking_fuel: dom.cookingSelect.value,
    home_type: dom.homeSelect.value,
    has_air_purifier: dom.purifierSelect.value === "true",
    language: getLang(),
    routine_note: dom.routineNote.value.trim(),
  };
}

/**
 * Handle planner form submission, validation, API call, and error states.
 * @param {Event} event - Form submit event.
 * @returns {Promise<void>} Resolves once submission flow completes.
 */
export async function handleSubmit(event) {
  event.preventDefault();
  setStatus("");

  const dom = getDom();
  const city = dom.cityInput.value.trim();
  if (!city && !getActiveCoords()) {
    dom.cityInput.setAttribute("aria-invalid", "true");
    setStatus(t("missingLocationErr"), "error");
    dom.cityInput.focus();
    return;
  }
  dom.cityInput.removeAttribute("aria-invalid");

  dom.submitBtn.disabled = true;
  dom.resultsSection.setAttribute("aria-busy", "true");
  setStatus(t("loadingMsg"), "info");

  try {
    const body = await fetchPlan(buildPayload(city));
    setStatus("");
    renderPlan(body);
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Request failed.";
    setStatus(msg, "error");
  } finally {
    dom.submitBtn.disabled = false;
    dom.resultsSection.removeAttribute("aria-busy");
  }
}

/**
 * Request browser geolocation coordinates and update location status UI.
 */
export function handleGeoRequest() {
  if (!navigator.geolocation) {
    setStatus(t("geoUnsupported"), "error");
    return;
  }
  const dom = getDom();
  navigator.geolocation.getCurrentPosition(
    (position) => {
      const coords = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      };
      setActiveCoords(coords);
      dom.geoStatus.textContent = `${t("geoActive")} ${coords.latitude.toFixed(3)}, ${coords.longitude.toFixed(3)}`;
      dom.geoStatus.hidden = false;
      dom.clearGeoBtn.hidden = false;
      setStatus("");
    },
    () => {
      setStatus(t("geoDenied"), "error");
    },
    { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 },
  );
}

/**
 * Clear stored browser geolocation coordinates and reset GPS status UI.
 */
export function clearGeo() {
  const dom = getDom();
  setActiveCoords(null);
  dom.geoStatus.hidden = true;
  dom.geoStatus.textContent = "";
  dom.clearGeoBtn.hidden = true;
}

/**
 * Attach DOM event listeners on page load.
 */
export function initApp() {
  const dom = getDom();
  dom.langEn.addEventListener("click", () => applyLanguage("en"));
  dom.langHi.addEventListener("click", () => applyLanguage("hi"));
  dom.geoBtn.addEventListener("click", handleGeoRequest);
  dom.clearGeoBtn.addEventListener("click", clearGeo);
  dom.cityInput.addEventListener("input", () => {
    dom.cityInput.removeAttribute("aria-invalid");
  });
  dom.plannerForm.addEventListener("submit", handleSubmit);
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", initApp);
}
