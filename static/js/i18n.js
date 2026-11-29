// @ts-check

import { getLang } from "./state.js";

/**
 * Bilingual UI string dictionary keyed by language ("en", "hi").
 * @type {Record<string, Record<string, string>>}
 */
export const I18N = {
  en: {
    skipLink: "Skip to main content",
    appTitle: "Smog-Day Planner",
    appSubtitle:
      "Tailored daily routines, indoor air hacks, and low-emission swaps for severe smog.",
    formHeading: "Your Location & Household Profile",
    formIntro:
      "Enter your city or use your current location to get a personalized smog-day plan.",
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
    geoDenied:
      "Could not read location permission. Please enter your city instead.",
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
    appSubtitle:
      "गंभीर स्मॉग के लिए दैनिक दिनचर्या, घर के अंदर हवा सुधारने के उपाय और कम-उत्सर्जन विकल्प।",
    formHeading: "आपका स्थान और परिवार विवरण",
    formIntro:
      "व्यक्तिगत स्मॉग-डे योजना पाने के लिए शहर का नाम लिखें या वर्तमान लोकेशन चुनें।",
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
    forecastHint:
      "दिन का सबसे कम AQI समय 'बेहतर' और सबसे अधिक प्रदूषण समय 'पीक' के रूप में चिह्नित है।",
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

/**
 * Translate a UI message key using the active or specified language.
 * @param {string} key - Dictionary key to look up.
 * @param {string} [lang] - Optional language override.
 * @returns {string} Localized string or fallback English string.
 */
export function t(key, lang = getLang()) {
  return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
}
