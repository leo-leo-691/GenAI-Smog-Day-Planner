import { fetchPlan } from "./api.js";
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

export { resetState };

/**
 * Switch the active UI language and re-render localized strings and results.
 * @param {"en" | "hi"} lang - Target language code.
 */
export function applyLanguage(lang) {
  setLang(lang);
  const currentLang = getLang();
  document.documentElement.lang = currentLang;

  document.getElementById("lang-en").setAttribute("aria-pressed", String(currentLang === "en"));
  document.getElementById("lang-hi").setAttribute("aria-pressed", String(currentLang === "hi"));

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (key) {
      el.textContent = t(key);
    }
  });

  document.getElementById("city-input").setAttribute("placeholder", t("cityPlaceholder"));
  document.getElementById("routine-note").setAttribute("placeholder", t("notePlaceholder"));

  const activeCoords = getActiveCoords();
  if (activeCoords) {
    const geoStatus = document.getElementById("geo-status");
    geoStatus.textContent = `${t("geoActive")} ${activeCoords.latitude.toFixed(3)}, ${activeCoords.longitude.toFixed(3)}`;
  }

  const lastPlanData = getLastPlanData();
  if (lastPlanData) {
    renderPlan(lastPlanData);
  }
}

/**
 * Handle planner form submission, validation, API call, and error states.
 * @param {Event} event - Form submit event.
 * @returns {Promise<void>} Resolves once submission flow completes.
 */
export async function handleSubmit(event) {
  event.preventDefault();
  setStatus("");

  const cityInput = document.getElementById("city-input");
  const city = cityInput.value.trim();
  const activeCoords = getActiveCoords();
  if (!city && !activeCoords) {
    cityInput.setAttribute("aria-invalid", "true");
    setStatus(t("missingLocationErr"), "error");
    cityInput.focus();
    return;
  }
  cityInput.removeAttribute("aria-invalid");

  const household = Array.from(
    document.querySelectorAll('input[name="household"]:checked')
  ).map((el) => el.value);

  const payload = {
    city: city || null,
    latitude: activeCoords ? activeCoords.latitude : null,
    longitude: activeCoords ? activeCoords.longitude : null,
    household,
    commute_mode: document.getElementById("commute-select").value,
    cooking_fuel: document.getElementById("cooking-select").value,
    home_type: document.getElementById("home-select").value,
    has_air_purifier: document.getElementById("purifier-select").value === "true",
    language: getLang(),
    routine_note: document.getElementById("routine-note").value.trim(),
  };

  const submitBtn = document.getElementById("submit-btn");
  const resultsSection = document.getElementById("results-section");
  submitBtn.disabled = true;
  resultsSection.setAttribute("aria-busy", "true");
  setStatus(t("loadingMsg"), "info");

  try {
    const body = await fetchPlan(payload);
    setStatus("");
    renderPlan(body);
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Request failed.";
    setStatus(msg, "error");
  } finally {
    submitBtn.disabled = false;
    resultsSection.removeAttribute("aria-busy");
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
  navigator.geolocation.getCurrentPosition(
    (position) => {
      const coords = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      };
      setActiveCoords(coords);
      const geoStatus = document.getElementById("geo-status");
      geoStatus.textContent = `${t("geoActive")} ${coords.latitude.toFixed(3)}, ${coords.longitude.toFixed(3)}`;
      geoStatus.hidden = false;
      document.getElementById("clear-geo-btn").hidden = false;
      setStatus("");
    },
    () => {
      setStatus(t("geoDenied"), "error");
    },
    { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 }
  );
}

/**
 * Clear stored browser geolocation coordinates and reset GPS status UI.
 */
export function clearGeo() {
  setActiveCoords(null);
  const geoStatus = document.getElementById("geo-status");
  geoStatus.hidden = true;
  geoStatus.textContent = "";
  document.getElementById("clear-geo-btn").hidden = true;
}

/**
 * Attach DOM event listeners on page load.
 */
export function initApp() {
  document.getElementById("lang-en").addEventListener("click", () => applyLanguage("en"));
  document.getElementById("lang-hi").addEventListener("click", () => applyLanguage("hi"));
  document.getElementById("geo-btn").addEventListener("click", handleGeoRequest);
  document.getElementById("clear-geo-btn").addEventListener("click", clearGeo);
  document.getElementById("city-input").addEventListener("input", (event) => {
    event.currentTarget.removeAttribute("aria-invalid");
  });
  document.getElementById("planner-form").addEventListener("submit", handleSubmit);
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", initApp);
}
