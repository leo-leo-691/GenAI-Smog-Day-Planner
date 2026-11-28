"use strict";

const I18N = {
  en: {
    skipLink: "Skip to main content",
    appTitle: "Smog-Day Planner",
    appSubtitle:
      "Tailored daily routines, indoor air hacks, and low-emission swaps for severe smog.",
    formHeading: "Your Location & Household Profile",
    formIntro: "Enter your city or use your current location to get a personalized smog-day plan.",
    cityLabel: "City or town",
    cityPlaceholder: "e.g., Delhi, Gurugram, Lucknow",
    cityHint: "Required unless using browser location below.",
    useLocationBtn: "Use my location",
    clearGeoBtn: "Clear GPS",
    householdLegend: "Household members needing extra care",
    hhKids: "Children / school-goers",
    hhElderly: "Older adults (60+)",
    hhAsthma: "Asthma or respiratory condition",
    commuteLabel: "Primary commute mode",
    optBusMetro: "Bus or Metro",
    optCar: "Personal Car",
    optTwoWheeler: "Two-wheeler / Scooter",
    optWalkCycle: "Walk or Cycle",
    optWfh: "Work / Study from Home",
    cookingLabel: "Primary cooking fuel",
    optLpg: "LPG Cylinder",
    optPng: "Piped Natural Gas (PNG)",
    optInduction: "Electric / Induction",
    optBiomass: "Wood / Crop Residue / Coal",
    optKerosene: "Kerosene",
    homeLabel: "Home type",
    optAptSealed: "Apartment (well-sealed windows)",
    optDrafty: "Older home (drafty windows/doors)",
    optIndependent: "Independent house",
    optRoadside: "Ground floor near busy road",
    purifierLabel: "HEPA air purifier at home?",
    optNo: "No",
    optYes: "Yes",
    noteLabel: "Optional daily note (max 140 chars)",
    notePlaceholder: "e.g., Morning school drop at 8am, evening grocery walk",
    submitBtn: "Get Smog-Day Plan",
    loadingMsg: "Fetching live air quality and building your plan...",
    missingLocationErr: "Please enter a city name or click 'Use my location'.",
    geoUnsupported: "Browser geolocation is not supported on this device.",
    geoDenied: "Could not read location permission. Please enter your city instead.",
    geoActive: "Using browser GPS coordinates:",
    usAqiLabel: "US AQI",
    bestWindowLabel: "Best window",
    worstWindowLabel: "Peak smog",
    forecastHeading: "24-Hour Air Quality Forecast",
    forecastHint:
      "Lowest-AQI daytime window is marked Best; peak pollution hours are marked Peak.",
    dayPlanHeading: "1. Day Plan & Safe Hours",
    indoorHeading: "2. Indoor Air Quality Hacks",
    swapsHeading: "3. Low-Emission Swaps",
    impactsHeading: "Documented Impact Constants & Sources",
    footerNote:
      "Live & forecast AQI from Open-Meteo (no key required). Impact constants cite US EPA, WHO 2021, NIOSH, UK DEFRA/DESNZ, and CCAC. Informational guidance only — seek medical care for breathing emergencies.",
    sourceGemini: "Source: Gemini AI (grounded in rule engine)",
    sourceFallback: "Source: Deterministic rule engine",
    bestTag: "Best",
    peakTag: "Peak",
  },
  hi: {
    skipLink: "मुख्य सामग्री पर जाएं",
    appTitle: "स्मॉग-डे प्लानर",
    appSubtitle: "गंभीर स्मॉग के लिए दैनिक दिनचर्या, घर के अंदर हवा सुधारने के उपाय और कम-उत्सर्जन विकल्प।",
    formHeading: "आपका स्थान और परिवार विवरण",
    formIntro: "व्यक्तिगत स्मॉग-डे योजना पाने के लिए शहर का नाम लिखें या वर्तमान लोकेशन चुनें।",
    cityLabel: "शहर या कस्बा",
    cityPlaceholder: "जैसे: दिल्ली, गुरुग्राम, लखनऊ",
    cityHint: "यदि नीचे ब्राउज़र लोकेशन उपयोग नहीं कर रहे हैं तो आवश्यक है।",
    useLocationBtn: "मेरी लोकेशन उपयोग करें",
    clearGeoBtn: "GPS हटाएं",
    householdLegend: "परिवार में विशेष देखभाल वाले सदस्य",
    hhKids: "बच्चे / स्कूल जाने वाले",
    hhElderly: "बुजुर्ग (60+)",
    hhAsthma: "दमा या श्वसन समस्या",
    commuteLabel: "यात्रा का मुख्य साधन",
    optBusMetro: "बस या मेट्रो",
    optCar: "निजी कार",
    optTwoWheeler: "दोपहिया / स्कूटर",
    optWalkCycle: "पैदल या साइकिल",
    optWfh: "घर से काम / पढ़ाई",
    cookingLabel: "खाना पकाने का मुख्य ईंधन",
    optLpg: "LPG सिलेंडर",
    optPng: "पाइप्ड प्राकृतिक गैस (PNG)",
    optInduction: "इलेक्ट्रिक / इंडक्शन",
    optBiomass: "लकड़ी / उपले / कोयला",
    optKerosene: "केरोसिन",
    homeLabel: "घर का प्रकार",
    optAptSealed: "अपार्टमेंट (अच्छी तरह सील खिड़कियां)",
    optDrafty: "पुराना घर (दरारों वाली खिड़की-दरवाजे)",
    optIndependent: "स्वतंत्र मकान",
    optRoadside: "व्यस्त सड़क के पास ग्राउंड फ्लोर",
    purifierLabel: "क्या घर में HEPA एयर प्यूरीफायर है?",
    optNo: "नहीं",
    optYes: "हां",
    noteLabel: "वैकल्पिक दैनिक नोट (अधिकतम 140 अक्षर)",
    notePlaceholder: "जैसे: सुबह 8 बजे स्कूल ड्रॉप, शाम को किराना वॉक",
    submitBtn: "स्मॉग-डे योजना पाएं",
    loadingMsg: "लाइव वायु गुणवत्ता डेटा लाया जा रहा है और योजना बन रही है...",
    missingLocationErr: "कृपया शहर का नाम लिखें या 'मेरी लोकेशन उपयोग करें' दबाएं।",
    geoUnsupported: "इस डिवाइस पर ब्राउज़र लोकेशन उपलब्ध नहीं है।",
    geoDenied: "लोकेशन अनुमति नहीं मिली। कृपया शहर का नाम लिखें।",
    geoActive: "ब्राउज़र GPS निर्देशांक उपयोग हो रहे हैं:",
    usAqiLabel: "US AQI",
    bestWindowLabel: "बेहतर समय",
    worstWindowLabel: "पीक स्मॉग",
    forecastHeading: "24 घंटे का वायु गुणवत्ता पूर्वानुमान",
    forecastHint: "दिन का सबसे कम AQI समय 'बेहतर' और सबसे अधिक प्रदूषण समय 'पीक' के रूप में चिह्नित है।",
    dayPlanHeading: "1. दिन की योजना और सुरक्षित घंटे",
    indoorHeading: "2. घर के अंदर हवा सुधारने के उपाय",
    swapsHeading: "3. कम उत्सर्जन वाले विकल्प",
    impactsHeading: "प्रलेखित प्रभाव आंकड़े और स्रोत",
    footerNote:
      "Open-Meteo से लाइव और पूर्वानुमान AQI (बिना कुंजी)। प्रभाव आंकड़े US EPA, WHO 2021, NIOSH, UK DEFRA/DESNZ और CCAC पर आधारित हैं। यह केवल सामान्य जानकारी है — सांस की आपात स्थिति में डॉक्टर से मिलें।",
    sourceGemini: "स्रोत: Gemini AI (नियम इंजन पर आधारित)",
    sourceFallback: "स्रोत: निश्चयात्मक नियम इंजन",
    bestTag: "बेहतर",
    peakTag: "पीक",
  },
};

const ICON_TEXT = {
  "shield-check": "OK",
  "cloud-sun": "MOD",
  "alert-triangle": "SENS",
  "alert-octagon": "HIGH",
  skull: "VERY HIGH",
  ban: "HAZARD",
};

let currentLang = "en";
let activeCoords = null;
let lastPlanData = null;

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
}

function applyLanguage(lang) {
  currentLang = lang === "hi" ? "hi" : "en";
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

  if (activeCoords) {
    const geoStatus = document.getElementById("geo-status");
    geoStatus.textContent = `${t("geoActive")} ${activeCoords.latitude.toFixed(3)}, ${activeCoords.longitude.toFixed(3)}`;
  }

  if (lastPlanData) {
    renderPlan(lastPlanData);
  }
}

function setStatus(message, tone = "info") {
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

function renderAdviceCards(containerId, items) {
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

function renderHourlyChart(hourly, risk) {
  const list = document.getElementById("hourly-chart");
  list.replaceChildren();
  const slice = hourly.slice(0, 12);
  if (!slice.length) {
    return;
  }

  const maxAqi = Math.max(100, ...slice.map((p) => p.us_aqi));
  const bestSet = new Set([risk.best_outdoor_window.start_hour, (risk.best_outdoor_window.start_hour + 1) % 24]);
  const worstSet = new Set([risk.worst_outdoor_window.start_hour, (risk.worst_outdoor_window.start_hour + 1) % 24]);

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

function renderPlan(data) {
  lastPlanData = data;
  const { air_quality: aq, risk, impacts, advice } = data;
  const results = document.getElementById("results-section");
  const riskBanner = document.getElementById("risk-banner");

  riskBanner.setAttribute("data-risk", risk.risk_level);
  const place = aq.country ? `${aq.location_name}, ${aq.country}` : aq.location_name;
  document.getElementById("location-heading").textContent = place;
  document.getElementById("risk-icon-badge").textContent = ICON_TEXT[risk.risk_icon] || "AQI";
  document.getElementById("risk-label-text").textContent =
    currentLang === "hi" ? risk.risk_label_hi : risk.risk_label_en;
  document.getElementById("aqi-value").textContent = String(Math.round(risk.aqi));
  document.getElementById("advice-summary").textContent = advice.summary;

  document.getElementById("metric-pm25").textContent = `${risk.pm2_5.toFixed(1)} ug/m3 (${risk.who_pm25_ratio.toFixed(1)}x WHO)`;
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

async function handleSubmit(event) {
  event.preventDefault();
  setStatus("");

  const cityInput = document.getElementById("city-input");
  const city = cityInput.value.trim();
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
    language: currentLang,
    routine_note: document.getElementById("routine-note").value.trim(),
  };

  const submitBtn = document.getElementById("submit-btn");
  const resultsSection = document.getElementById("results-section");
  submitBtn.disabled = true;
  resultsSection.setAttribute("aria-busy", "true");
  setStatus(t("loadingMsg"), "info");

  try {
    const response = await fetch("/api/v1/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) {
      const msg = typeof body.detail === "string" ? body.detail : "Request failed.";
      setStatus(msg, "error");
      return;
    }
    setStatus("");
    renderPlan(body);
  } catch {
    setStatus("Unable to reach server. Please check your connection.", "error");
  } finally {
    submitBtn.disabled = false;
    resultsSection.removeAttribute("aria-busy");
  }
}

function handleGeoRequest() {
  if (!navigator.geolocation) {
    setStatus(t("geoUnsupported"), "error");
    return;
  }
  navigator.geolocation.getCurrentPosition(
    (position) => {
      activeCoords = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      };
      const geoStatus = document.getElementById("geo-status");
      geoStatus.textContent = `${t("geoActive")} ${activeCoords.latitude.toFixed(3)}, ${activeCoords.longitude.toFixed(3)}`;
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

function clearGeo() {
  activeCoords = null;
  const geoStatus = document.getElementById("geo-status");
  geoStatus.hidden = true;
  geoStatus.textContent = "";
  document.getElementById("clear-geo-btn").hidden = true;
}

function resetState() {
  currentLang = "en";
  activeCoords = null;
  lastPlanData = null;
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("lang-en").addEventListener("click", () => applyLanguage("en"));
    document.getElementById("lang-hi").addEventListener("click", () => applyLanguage("hi"));
    document.getElementById("geo-btn").addEventListener("click", handleGeoRequest);
    document.getElementById("clear-geo-btn").addEventListener("click", clearGeo);
    document.getElementById("city-input").addEventListener("input", (event) => {
      event.currentTarget.removeAttribute("aria-invalid");
    });
    document.getElementById("planner-form").addEventListener("submit", handleSubmit);
  });
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    I18N,
    ICON_TEXT,
    applyLanguage,
    setStatus,
    renderAdviceCards,
    renderHourlyChart,
    renderPlan,
    handleSubmit,
    handleGeoRequest,
    clearGeo,
    resetState,
  };
}
