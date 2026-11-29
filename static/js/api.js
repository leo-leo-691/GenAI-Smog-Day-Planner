// @ts-check

/**
 * @typedef {object} PlanPayload
 * @property {string | null} city
 * @property {number | null} latitude
 * @property {number | null} longitude
 * @property {string[]} household
 * @property {string} commute_mode
 * @property {string} cooking_fuel
 * @property {string} home_type
 * @property {boolean} has_air_purifier
 * @property {"en" | "hi"} language
 * @property {string} routine_note
 */

/**
 * @typedef {object} OutdoorWindow
 * @property {number} start_hour
 * @property {number} end_hour
 * @property {string} label
 * @property {number} [avg_aqi]
 * @property {number} [peak_aqi]
 */

/**
 * @typedef {object} HourlyPoint
 * @property {number} hour
 * @property {number} us_aqi
 */

/**
 * @typedef {object} AirQualityData
 * @property {string} location_name
 * @property {string | null} [country]
 * @property {HourlyPoint[]} hourly
 */

/**
 * @typedef {object} RiskAssessment
 * @property {number} aqi
 * @property {number} pm2_5
 * @property {number} pm10
 * @property {number} no2
 * @property {number} who_pm25_ratio
 * @property {string} risk_level
 * @property {string} risk_label_en
 * @property {string} risk_label_hi
 * @property {string} risk_icon
 * @property {OutdoorWindow} best_outdoor_window
 * @property {OutdoorWindow} worst_outdoor_window
 */

/**
 * @typedef {object} ImpactEstimate
 * @property {string} metric_label
 * @property {string} value_text
 * @property {string} source_citation
 */

/**
 * @typedef {object} AdviceItem
 * @property {string} title
 * @property {string} action
 * @property {string} why_it_matters
 * @property {string} impact_badge
 */

/**
 * @typedef {object} AdvicePlan
 * @property {"en" | "hi"} language
 * @property {"gemini" | "deterministic_fallback"} source
 * @property {string} summary
 * @property {AdviceItem[]} day_plan
 * @property {AdviceItem[]} indoor_hacks
 * @property {AdviceItem[]} low_emission_swaps
 */

/**
 * @typedef {object} PlanResponse
 * @property {AirQualityData} air_quality
 * @property {RiskAssessment} risk
 * @property {ImpactEstimate[]} impacts
 * @property {AdvicePlan} advice
 */

/**
 * Submit a smog-day planning request to the backend API.
 * @param {PlanPayload} payload - Validated PlanRequest payload object.
 * @returns {Promise<PlanResponse>} Parsed PlanResponse JSON payload.
 */
export async function fetchPlan(payload) {
  let response;
  try {
    response = await fetch("/api/v1/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("Unable to reach server. Please check your connection.");
  }

  const body = /** @type {{ detail?: unknown } & PlanResponse} */ (
    await response.json()
  );
  if (!response.ok) {
    const msg =
      typeof body.detail === "string" ? body.detail : "Request failed.";
    throw new Error(msg);
  }
  return body;
}
