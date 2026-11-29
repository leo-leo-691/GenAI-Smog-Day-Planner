/**
 * Shared client-side application state for language, GPS coordinates, and latest plan.
 */

let currentLang = "en";
let activeCoords = null;
let lastPlanData = null;

/**
 * Get the currently active UI language code ("en" or "hi").
 * @returns {string} Active language code.
 */
export function getLang() {
  return currentLang;
}

/**
 * Set the active UI language code ("en" or "hi").
 * @param {string} lang - Language code to activate.
 */
export function setLang(lang) {
  currentLang = lang === "hi" ? "hi" : "en";
}

/**
 * Get active browser geolocation coordinates, or null if cleared.
 * @returns {{ latitude: number, longitude: number } | null} Coordinates or null.
 */
export function getActiveCoords() {
  return activeCoords;
}

/**
 * Store or clear browser geolocation coordinates.
 * @param {{ latitude: number, longitude: number } | null} coords - Coordinates or null.
 */
export function setActiveCoords(coords) {
  activeCoords = coords;
}

/**
 * Get the most recently rendered plan payload.
 * @returns {object | null} Last API response object or null.
 */
export function getLastPlanData() {
  return lastPlanData;
}

/**
 * Store the latest plan payload for re-rendering on language change.
 * @param {object | null} data - API response object or null.
 */
export function setLastPlanData(data) {
  lastPlanData = data;
}

/**
 * Reset all client state back to initial defaults (used in tests).
 */
export function resetState() {
  currentLang = "en";
  activeCoords = null;
  lastPlanData = null;
}
