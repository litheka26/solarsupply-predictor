"""
solar_model.py
ML-based solar intensity prediction and all derived metrics.
Uses a pre-trained (synthetic) RandomForest model.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler
from datetime import datetime

# ---------------------------------------------------------------------------
# Train a lightweight model on synthetic physics-inspired data at import time
# ---------------------------------------------------------------------------

def _generate_training_data(n: int = 2000) -> tuple:
    rng = np.random.default_rng(42)
    temp        = rng.uniform(15, 45, n)
    humidity    = rng.uniform(20, 95, n)
    cloud_cover = rng.uniform(0, 100, n)
    wind_speed  = rng.uniform(0, 15, n)
    hour        = rng.uniform(6, 18, n)          # daylight hours only
    month       = rng.integers(1, 13, n).astype(float)

    # Physics-inspired target (W/m²)
    solar_noon  = np.clip(1 - abs(hour - 12) / 6.5, 0, 1)
    seasonal    = 0.7 + 0.3 * np.sin((month - 3) * np.pi / 6)
    cloud_atten = 1 - (cloud_cover / 100) ** 0.7
    hum_atten   = 1 - 0.002 * humidity
    temp_boost  = 1 + 0.003 * (temp - 25)

    ghi = 950 * solar_noon * seasonal * cloud_atten * hum_atten * temp_boost
    ghi = np.clip(ghi + rng.normal(0, 30, n), 0, 1000)

    X = np.column_stack([temp, humidity, cloud_cover, wind_speed, hour, month])
    return X, ghi


_X_train, _y_train = _generate_training_data()
_model = RandomForestRegressor(n_estimators=80, max_depth=8, random_state=42, n_jobs=-1)
_model.fit(_X_train, _y_train)

_scaler = MinMaxScaler()
_scaler.fit(_X_train)

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def predict_solar_intensity(weather: dict) -> dict:
    """
    Main prediction entry point.
    Returns a rich dict with all metrics needed by the frontend.
    """
    temp        = weather["temperature"]
    humidity    = weather["humidity"]
    cloud_cover = weather["cloud_cover"]
    wind_speed  = weather["wind_speed"]
    now_hour    = datetime.now().hour + datetime.now().minute / 60
    month       = datetime.now().month

    # --- current GHI prediction ---
    X_now = np.array([[temp, humidity, cloud_cover, wind_speed, now_hour, month]])
    ghi_now = float(np.clip(_model.predict(X_now)[0], 0, 1000))

    # --- hourly predictions for chart ---
    hours = list(range(6, 19))
    hourly_ghi = []
    for h in hours:
        X_h = np.array([[temp, humidity, cloud_cover, wind_speed, h, month]])
        ghi_h = float(np.clip(_model.predict(X_h)[0], 0, 1000))
        hourly_ghi.append(round(ghi_h, 1))

    # --- reliability score (0–100) ---
    reliability = _compute_reliability(cloud_cover, humidity, temp, ghi_now)

    # --- solar potential level ---
    if reliability >= 70:
        potential_level = "HIGH"
        potential_color = "#22c55e"
        potential_label = "🟢 High Solar Potential"
    elif reliability >= 40:
        potential_level = "MEDIUM"
        potential_color = "#eab308"
        potential_label = "🟡 Medium Solar Potential"
    else:
        potential_level = "LOW"
        potential_color = "#ef4444"
        potential_label = "🔴 Low Solar Potential"

    # --- best generation window ---
    best_window = _best_window(hours, hourly_ghi)

    # --- risk alerts ---
    alerts = _generate_alerts(weather)

    # --- smart recommendations ---
    recommendations = _smart_recommendations(reliability, best_window, weather)

    # --- infrastructure advisor ---
    infra = _infrastructure_advisor(reliability, weather["city"])

    # --- peak GHI & energy estimate ---
    peak_ghi = max(hourly_ghi)
    daily_kwh_per_kw = sum(hourly_ghi) / 1000  # rough kWh/kWp

    return {
        "ghi_now": round(ghi_now, 1),
        "peak_ghi": round(peak_ghi, 1),
        "reliability_score": round(reliability, 1),
        "potential_level": potential_level,
        "potential_color": potential_color,
        "potential_label": potential_label,
        "best_window": best_window,
        "hourly_labels": [f"{h}:00" for h in hours],
        "hourly_ghi": hourly_ghi,
        "daily_kwh_per_kw": round(daily_kwh_per_kw, 2),
        "alerts": alerts,
        "recommendations": recommendations,
        "infrastructure": infra,
        "model_features": {
            "temperature": temp,
            "humidity": humidity,
            "cloud_cover": cloud_cover,
            "wind_speed": wind_speed,
        }
    }


def _compute_reliability(cloud: float, humidity: float, temp: float, ghi: float) -> float:
    """Weighted score 0-100."""
    cloud_score   = max(0, 100 - cloud * 1.1)
    humidity_score= max(0, 100 - max(0, humidity - 40) * 1.2)
    temp_score    = 100 - abs(temp - 28) * 1.5
    ghi_score     = min(100, ghi / 9.5)
    score = 0.35 * cloud_score + 0.25 * humidity_score + 0.15 * temp_score + 0.25 * ghi_score
    return float(np.clip(score, 0, 100))


def _best_window(hours: list, ghi_vals: list) -> dict:
    """Find 3-hour window with highest average GHI."""
    best_avg, best_start = 0, hours[0]
    for i in range(len(hours) - 2):
        avg = sum(ghi_vals[i:i+3]) / 3
        if avg > best_avg:
            best_avg = avg
            best_start = hours[i]
    return {
        "start": f"{best_start:02d}:00",
        "end":   f"{best_start+3:02d}:00",
        "avg_ghi": round(best_avg, 1),
    }


def _generate_alerts(weather: dict) -> list:
    alerts = []
    cc = weather["cloud_cover"]
    hum = weather["humidity"]
    temp = weather["temperature"]
    ws = weather["wind_speed"]

    if cc >= 75:
        alerts.append({"level": "danger",  "icon": "⛈️",  "message": "Heavy cloud cover detected — solar output severely reduced today."})
    elif cc >= 50:
        alerts.append({"level": "warning", "icon": "🌥️", "message": f"Moderate cloud cover ({cc}%) — expect 40–60% reduced solar generation."})

    if hum >= 80:
        alerts.append({"level": "warning", "icon": "💧", "message": f"High humidity ({hum}%) — atmospheric absorption will reduce irradiance."})

    if ws >= 8:
        alerts.append({"level": "info", "icon": "💨", "message": f"High winds ({ws} m/s) — panels may face soiling reduction; check mounting."})

    if temp >= 40:
        alerts.append({"level": "warning", "icon": "🌡️", "message": f"Extreme heat ({temp}°C) — panel efficiency may drop by 10–15%."})

    if not alerts:
        alerts.append({"level": "success", "icon": "✅", "message": "Conditions are favorable for optimal solar energy generation today."})

    return alerts


def _smart_recommendations(reliability: float, window: dict, weather: dict) -> list:
    start = window["start"]
    end   = window["end"]
    recs  = []

    if reliability >= 60:
        recs.append({"activity": "⚡ EV Charging",        "time": f"{start} – {end}", "priority": "HIGH",   "reason": "Peak solar window — use grid-free solar charging."})
        recs.append({"activity": "🌾 Irrigation Pumps",   "time": f"{start} – {end}", "priority": "HIGH",   "reason": "Run pumps during peak generation to reduce grid cost."})
        recs.append({"activity": "🔋 Battery Charging",   "time": f"{start} – {end}", "priority": "HIGH",   "reason": "Charge storage systems now for evening use."})
        recs.append({"activity": "🏭 Heavy Appliances",   "time": f"{start} – {end}", "priority": "MEDIUM", "reason": "Run AC, washing machines, and industrial loads during solar peak."})
    elif reliability >= 40:
        recs.append({"activity": "🔋 Battery Charging",   "time": f"{start} – {end}", "priority": "MEDIUM", "reason": "Partial solar available — prioritise storage charging."})
        recs.append({"activity": "⚡ EV Charging",        "time": f"{start} – {end}", "priority": "MEDIUM", "reason": "Supplement with grid; expect ~50% solar contribution."})
        recs.append({"activity": "🌾 Irrigation Pumps",   "time": "07:00 – 09:00",   "priority": "LOW",    "reason": "Early morning generation; avoid peak cloud period."})
    else:
        recs.append({"activity": "🔌 Defer Heavy Loads",  "time": "Tomorrow",         "priority": "HIGH",   "reason": "Poor solar conditions today — shift energy-heavy tasks."})
        recs.append({"activity": "🔋 Use Stored Energy",  "time": "Now",              "priority": "HIGH",   "reason": "Draw from battery reserves; minimal solar generation expected."})

    return recs


def _infrastructure_advisor(reliability: float, city: str) -> dict:
    if reliability >= 70:
        capacity_kw   = "5–10 kWp"
        panel_count   = "15–30 panels"
        roi_years     = "4–6 years"
        annual_saving = "₹60,000–₹1,20,000"
        advice        = "Excellent location for solar investment. Large rooftop or ground-mount systems recommended."
    elif reliability >= 40:
        capacity_kw   = "3–5 kWp"
        panel_count   = "10–15 panels"
        roi_years     = "6–9 years"
        annual_saving = "₹30,000–₹60,000"
        advice        = "Moderate solar potential. Hybrid system with battery storage recommended."
    else:
        capacity_kw   = "1–3 kWp"
        panel_count   = "4–10 panels"
        roi_years     = "9–12 years"
        annual_saving = "₹12,000–₹35,000"
        advice        = "Low solar potential. Consider higher-efficiency mono-PERC panels and battery backup."

    return {
        "recommended_capacity": capacity_kw,
        "panel_count":          panel_count,
        "roi_years":            roi_years,
        "annual_saving":        annual_saving,
        "advice":               advice,
    }
