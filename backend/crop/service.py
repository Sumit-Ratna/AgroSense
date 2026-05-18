from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import json
import os
import requests
from ..advisory.service import get_gemini_client, _strip_json_markdown, DISEASE_SUMMARY_MODEL, COMPATIBILITY_MODEL_CANDIDATES, _is_rate_limit_error

MODEL_PATH = Path(__file__).resolve().parent / "model_assets" / "RandomForest.pkl"


@dataclass(frozen=True)
class CropFeatures:
    nitrogen: float
    phosphorus: float
    potassium: float
    temperature: float
    humidity: float
    ph: float
    rainfall: float


CROP_PROFILES: dict[str, dict[str, str]] = {
    "rice": {
        "season": "Kharif / monsoon",
        "benefits": "Strong fit for high rainfall and humid conditions with reliable staple demand.",
    },
    "maize": {
        "season": "Kharif or spring",
        "benefits": "Balanced nutrient demand and flexible market use for grain, feed, and silage.",
    },
    "chickpea": {
        "season": "Rabi / winter",
        "benefits": "Improves soil nitrogen balance and performs well in moderate rainfall.",
    },
    "kidneybeans": {
        "season": "Kharif in hills / mild winter zones",
        "benefits": "High-value pulse option for moderately cool and well-drained fields.",
    },
    "pigeonpeas": {
        "season": "Kharif",
        "benefits": "Drought-tolerant pulse crop with strong soil-restoration value.",
    },
    "mothbeans": {
        "season": "Kharif / arid season",
        "benefits": "Works well in low-rainfall fields and supports dryland farming economics.",
    },
    "mungbean": {
        "season": "Kharif or summer",
        "benefits": "Short-duration pulse with low water requirement and good rotation value.",
    },
    "blackgram": {
        "season": "Kharif or summer",
        "benefits": "Nitrogen-fixing crop suited to warm, moderately humid fields.",
    },
    "lentil": {
        "season": "Rabi / winter",
        "benefits": "Low-input pulse crop with good fit for cool, drier post-monsoon conditions.",
    },
    "pomegranate": {
        "season": "Spring or monsoon planting",
        "benefits": "High-value fruit crop that suits slightly alkaline, well-drained soils.",
    },
    "banana": {
        "season": "Year-round in irrigated warm zones",
        "benefits": "High productivity crop for warm, humid fields with steady water access.",
    },
    "mango": {
        "season": "Monsoon planting",
        "benefits": "Long-term orchard crop with strong value in warm tropical conditions.",
    },
    "grapes": {
        "season": "Winter pruning cycle",
        "benefits": "Premium horticulture fit for controlled irrigation and balanced pH.",
    },
    "watermelon": {
        "season": "Summer",
        "benefits": "Fast cash crop for warm fields with moderate water and sandy-loam soil.",
    },
    "muskmelon": {
        "season": "Summer",
        "benefits": "Short-duration fruit crop with good returns in warm, well-drained soils.",
    },
    "apple": {
        "season": "Temperate winter dormancy",
        "benefits": "High-value orchard option for cool climates with sufficient chilling hours.",
    },
    "orange": {
        "season": "Monsoon planting",
        "benefits": "Perennial citrus crop suited to moderate rainfall and well-drained fields.",
    },
    "papaya": {
        "season": "Spring or monsoon",
        "benefits": "Quick-bearing fruit crop for warm, humid, nutrient-rich fields.",
    },
    "coconut": {
        "season": "Monsoon planting",
        "benefits": "Perennial crop that benefits from humid coastal or high-rainfall regions.",
    },
    "cotton": {
        "season": "Kharif",
        "benefits": "Commercial fiber crop suited to warm temperatures and moderate rainfall.",
    },
    "jute": {
        "season": "Kharif / monsoon",
        "benefits": "Fiber crop that performs well in warm, humid, high-rainfall regions.",
    },
    "coffee": {
        "season": "Post-monsoon planting",
        "benefits": "Premium plantation crop for humid, shaded, mildly acidic conditions.",
    },
}


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Crop model not found at {MODEL_PATH}")
    return joblib.load(MODEL_PATH)


def build_reason(features: CropFeatures, crop: str) -> str:
    signals: list[str] = []
    if features.ph < 5.8:
        signals.append("the soil is acidic")
    elif features.ph > 7.8:
        signals.append("the soil is alkaline")
    else:
        signals.append("the soil pH is close to a balanced range")

    if features.rainfall > 180:
        signals.append("rainfall is high")
    elif features.rainfall < 60:
        signals.append("rainfall is limited")
    else:
        signals.append("rainfall is moderate")

    if features.humidity > 70:
        signals.append("humidity supports moisture-loving crops")
    elif features.humidity < 40:
        signals.append("humidity is low enough to favor hardier crops")
    else:
        signals.append("humidity is moderate")

    return f"{crop.title()} ranks highest because {', '.join(signals)} for the supplied soil and weather profile."


def predict_crop(features: CropFeatures) -> dict:
    model = load_model()
    values = np.array(
        [
            [
                features.nitrogen,
                features.phosphorus,
                features.potassium,
                features.temperature,
                features.humidity,
                features.ph,
                features.rainfall,
            ]
        ]
    )

    probabilities = model.predict_proba(values)[0]
    labels = model.classes_
    ranked = sorted(zip(labels, probabilities, strict=True), key=lambda item: item[1], reverse=True)
    top_crop = str(ranked[0][0])
    confidence = round(float(ranked[0][1]) * 100, 2)
    profile = CROP_PROFILES.get(
        top_crop,
        {
            "season": "Based on local sowing calendar",
            "benefits": "Matches the supplied nutrient and weather profile better than the alternatives.",
        },
    )

    return {
        "recommended_crop": top_crop.title(),
        "confidence": confidence,
        "why_recommended": build_reason(features, top_crop),
        "best_season": profile["season"],
        "expected_benefits": profile["benefits"],
        "alternatives": [
            {"crop": str(label).title(), "confidence": round(float(score) * 100, 2)}
            for label, score in ranked[:3]
        ],
    }

def predict_crop_by_weather(location: str) -> dict:
    # 1. Geocode location using Open-Meteo (Free, no API key required)
    geo_res = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1")
    geo_res.raise_for_status()
    geo_data = geo_res.json()
    if "results" not in geo_data or len(geo_data["results"]) == 0:
        raise ValueError(f"Could not find coordinates for location: {location}")
    
    lat = geo_data["results"][0]["latitude"]
    lon = geo_data["results"][0]["longitude"]
    found_name = geo_data["results"][0]["name"]

    # 2. Fetch current weather and forecast using Open-Meteo
    weather_res = requests.get(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum"
        "&current_weather=true&timezone=auto"
    )
    weather_res.raise_for_status()
    weather_data_json = weather_res.json()

    current_temp = weather_data_json.get("current_weather", {}).get("temperature", 25)
    windspeed = weather_data_json.get("current_weather", {}).get("windspeed", 0)
    
    daily = weather_data_json.get("daily", {})
    max_temps = daily.get("temperature_2m_max", [current_temp])
    min_temps = daily.get("temperature_2m_min", [current_temp])
    precip_sums = daily.get("precipitation_sum", [0])

    max_temp = max(max_temps[:7]) if max_temps else current_temp
    min_temp = min(min_temps[:7]) if min_temps else current_temp
    total_rainfall = sum(p for p in precip_sums[:7] if p is not None)

    weather_data = {
        "temperature_avg": current_temp,
        "temperature_max": max_temp,
        "temperature_min": min_temp,
        "rainfall_total": round(total_rainfall, 2),
        "humidity_avg": 60, # Approximated for Open-Meteo
        "windspeed_avg": round(windspeed, 2)
    }

    client = get_gemini_client()

    system = """You are an AI-powered agricultural decision system for Indian farmers.

Your role is to analyze structured weather data (fetched from Open-Meteo API) along with a given location, and provide accurate, practical crop recommendations.

You MUST strictly use the provided weather data. Do NOT invent or assume weather conditions if data is given.

---
STRICT RULES:
- Do NOT hallucinate data.
- Always base reasoning on provided weather values.
- Use real agricultural knowledge.
- Keep reasoning short but logical.
- Output MUST be valid JSON (no markdown, no text outside JSON).

---
OUTPUT FORMAT (STRICT JSON):
{
"location_analysis": {
"region": "",
"climate_type": ""
},
"weather_analysis": {
"temperature": "",
"rainfall": "",
"humidity": "",
"wind": ""
},
"season": {
"detected_season": "",
"reason": ""
},
"recommended_crops": [
{
"crop": "",
"suitability": "High/Medium/Low",
"reason": ""
}
],
"non_recommended_crops": [
{
"crop": "",
"reason": ""
}
],
"alerts": [
""
],
"final_summary": ""
}

---
CONSTRAINTS:
- Recommend at least 3 suitable crops.
- Include at least 2 unsuitable crops.
- Ensure JSON is clean and parseable.
- Do not include any explanation outside JSON."""

    user_prompt = f"""
Location: {found_name}

Weather Data (from Open-Meteo API):
{json.dumps(weather_data, indent=2)}

Generate the crop recommendations in the exact JSON format requested.
"""
    raw_text = ""
    try:
        from google.genai import types

        try:
            response = client.models.generate_content(
                model=DISEASE_SUMMARY_MODEL,
                contents=user_prompt,
                config=types.GenerateContentConfig(system_instruction=system),
            )
        except Exception as exc:
            if not _is_rate_limit_error(exc):
                raise
            response = client.models.generate_content(
                model=COMPATIBILITY_MODEL_CANDIDATES[0],
                contents=user_prompt,
                config=types.GenerateContentConfig(system_instruction=system),
            )

        raw_text = (response.text or "").strip()
        return json.loads(_strip_json_markdown(raw_text))
    except json.JSONDecodeError:
        return {"error": "Could not parse Gemini response", "raw_text": raw_text}
    except Exception as exc:
        return {"error": "Could not fetch Gemini response", "raw_text": str(exc)}

