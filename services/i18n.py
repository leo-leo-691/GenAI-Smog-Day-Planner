"""Bilingual template strings for deterministic fallback advice."""

from services.constants import Language

FALLBACK_TEMPLATES: dict[Language, dict[str, str]] = {
    Language.EN: {
        "summary": (
            "{location_name} is currently at US AQI {aqi:.0f} ({risk_label}, "
            "PM2.5 {pm2_5:.1f} ug/m3 — {who_pm25_ratio:.1f}x WHO 24h limit). "
            "Plan outdoor errands during {best_label}{sensitive_note}."
        ),
        "sensitive_note": " with extra protection for sensitive household members",
        "purifier_yes": (
            "Run your HEPA purifier continuously in bedrooms with doors closed during peak smog."
        ),
        "purifier_no": (
            "Wet-mop floors instead of dry sweeping and seal window drafts with damp towels."
        ),
        "cooking_solid": (
            "Transition away from solid biomass/kerosene to LPG or electric induction."
        ),
        "cooking_clean": (
            "Cover pots while cooking and run the kitchen exhaust hood on medium-high."
        ),
        "commute_high": (
            "Replace solo car or two-wheeler trips with metro/bus or combine errands into one trip."
        ),
        "commute_low": (
            "Keep low-emission transit or work-from-home routines and wear a "
            "well-fitted N95 outdoors."
        ),
        "why_prefix": "Why it matters",
        "best_window_title": "Best outdoor window: {best_label}",
        "best_window_action": (
            "Schedule essential outdoor errands and school transit near {best_label} "
            "(forecast ~{best_avg_aqi:.0f} AQI) and stay indoors during peak smog "
            "around {worst_label} (up to {worst_peak_aqi:.0f} AQI)."
        ),
        "mask_title": "Mask & exercise protection",
        "mask_action": (
            "Wear a snug N95/FFP2 mask outdoors when AQI > 100 (or > 50 for sensitive "
            "groups) and shift vigorous workouts or school PE indoors."
        ),
        "indoor_title": "Clean indoor air & dust control",
        "ventilation_title": "Smart ventilation timing",
        "ventilation_action": (
            "Keep windows shut during {worst_label}; only open briefly for fresh air "
            "during {best_label} if outdoor AQI is below 150."
        ),
        "ventilation_why": "Avoids pulling peak inversion-trapped PM2.5 indoors.",
        "commute_title": "Low-emission daily commute",
        "cooking_title": "Cleaner kitchen & heating habits",
    },
    Language.HI: {
        "summary": (
            "{location_name} में अभी US AQI {aqi:.0f} ({risk_label}, "
            "PM2.5 {pm2_5:.1f} ug/m3 — WHO सीमा से {who_pm25_ratio:.1f} गुना) है। "
            "जरूरी बाहरी काम {best_label} के बीच रखें{sensitive_note}।"
        ),
        "sensitive_note": "",
        "purifier_yes": "कमरे के दरवाजे बंद रखकर HEPA एयर प्यूरीफायर लगातार चलाएं।",
        "purifier_no": "सूखे झाड़ू की जगह गीला पोंछा लगाएं और खिड़की-दरवाजों की दरारें सील रखें।",
        "cooking_solid": "लकड़ी/उपले या केरोसिन की जगह LPG या इंडक्शन का उपयोग करें।",
        "cooking_clean": "खाना बनाते समय बर्तन ढककर रखें और चिमनी या एग्जॉस्ट फैन चलाएं।",
        "commute_high": "कार या दोपहिया की जगह मेट्रो/बस चुनें या जरूरी काम एक ही फेरे में निपटाएं।",
        "commute_low": (
            "कम उत्सर्जन वाली यात्रा जारी रखें और बाहर निकलते समय सही फिटिंग वाला N95 मास्क पहनें।"
        ),
        "why_prefix": "क्यों जरूरी है",
        "best_window_title": "बाहर जाने का बेहतर समय: {best_label}",
        "best_window_action": (
            "जरूरी काम {best_label} (लगभग {best_avg_aqi:.0f} AQI) में करें और "
            "{worst_label} (अधिकतम {worst_peak_aqi:.0f} AQI) के दौरान घर के अंदर रहें।"
        ),
        "mask_title": "मास्क और व्यायाम सुरक्षा",
        "mask_action": (
            "AQI > 100 (संवेदनशील लोगों के लिए > 50) होने पर बाहर अच्छी फिटिंग वाला N95 "
            "मास्क पहनें और तेज व्यायाम या स्कूल खेल घर के अंदर रखें।"
        ),
        "indoor_title": "घर के अंदर की हवा साफ रखें",
        "ventilation_title": "सही समय पर वेंटिलेशन",
        "ventilation_action": (
            "{worst_label} के दौरान खिड़कियां बंद रखें; बाहर AQI 150 से कम हो तभी "
            "{best_label} में थोड़ी देर वेंटिलेशन करें।"
        ),
        "ventilation_why": "पीक स्मॉग के समय बाहरी PM2.5 घर के अंदर आने से रोकता है।",
        "commute_title": "कम उत्सर्जन वाली यात्रा",
        "cooking_title": "स्वच्छ रसोई और हीटिंग",
    },
}
