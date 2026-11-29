/**
 * Submit a smog-day planning request to the backend API.
 * @param {object} payload - Validated PlanRequest payload object.
 * @returns {Promise<object>} Parsed PlanResponse JSON payload.
 * @throws {Error} User-friendly error message when request or network fails.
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

  const body = await response.json();
  if (!response.ok) {
    const msg = typeof body.detail === "string" ? body.detail : "Request failed.";
    throw new Error(msg);
  }
  return body;
}
