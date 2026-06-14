"""
forecast_model.py
7-day ML solar forecast using GradientBoosting + seasonal decomposition.
"""
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from datetime import datetime, timedelta

# ── Train once at import time ──────────────────────────────────────────────
def _build_forecast_model():
    rng = np.random.default_rng(7)
    n = 3000
    temp        = rng.uniform(15, 45, n)
    humidity    = rng.uniform(20, 95, n)
    cloud_cover = rng.uniform(0, 100, n)
    month       = rng.integers(1, 13, n).astype(float)
    day_offset  = rng.integers(0, 7, n).astype(float)   # forecast day index

    seasonal    = 0.75 + 0.25 * np.sin((month - 3) * np.pi / 6)
    cloud_atten = 1 - (cloud_cover / 100) ** 0.65
    hum_atten   = 1 - 0.0018 * humidity
    temp_boost  = 1 + 0.0025 * (temp - 25)
    day_noise   = 1 - 0.01 * day_offset   # slight uncertainty growth

    daily_ghi = 6.5 * seasonal * cloud_atten * hum_atten * temp_boost * day_noise
    daily_ghi = np.clip(daily_ghi + rng.normal(0, 0.3, n), 0, 9)

    X = np.column_stack([temp, humidity, cloud_cover, month, day_offset])
    model = GradientBoostingRegressor(n_estimators=120, max_depth=5,
                                       learning_rate=0.08, random_state=7)
    model.fit(X, daily_ghi)
    return model

_forecast_model = _build_forecast_model()

# ── India regional bias table (avg GHI kWh/m²/day) ───────────────────────
_REGION_BIAS = {
    "rajasthan": 6.2, "gujarat": 5.9, "madhya pradesh": 5.7,
    "maharashtra": 5.4, "karnataka": 5.3, "telangana": 5.5,
    "andhra pradesh": 5.6, "tamil nadu": 5.2, "kerala": 4.8,
    "punjab": 5.0, "haryana": 5.1, "uttar pradesh": 4.9,
    "bihar": 4.7, "west bengal": 4.5, "odisha": 5.0,
    "jharkhand": 4.8, "chhattisgarh": 5.1, "himachal pradesh": 4.6,
    "jammu": 4.5, "default": 5.0,
}

def _get_region_bias(city: str) -> float:
    city_l = city.lower()
    city_to_state = {
        "jaipur": "rajasthan", "jodhpur": "rajasthan", "bikaner": "rajasthan",
        "ahmedabad": "gujarat", "surat": "gujarat", "vadodara": "gujarat",
        "bhopal": "madhya pradesh", "indore": "madhya pradesh",
        "mumbai": "maharashtra", "pune": "maharashtra", "nagpur": "maharashtra",
        "bengaluru": "karnataka", "mysuru": "karnataka",
        "hyderabad": "telangana", "warangal": "telangana",
        "visakhapatnam": "andhra pradesh", "vijayawada": "andhra pradesh",
        "chennai": "tamil nadu", "coimbatore": "tamil nadu", "madurai": "tamil nadu",
        "kochi": "kerala", "thiruvananthapuram": "kerala",
        "delhi": "haryana", "new delhi": "haryana",
        "chandigarh": "punjab", "amritsar": "punjab",
        "lucknow": "uttar pradesh", "varanasi": "uttar pradesh",
        "patna": "bihar", "kolkata": "west bengal",
        "bhubaneswar": "odisha", "raipur": "chhattisgarh",
        "ranchi": "jharkhand",
    }
    state = city_to_state.get(city_l, "default")
    return _REGION_BIAS.get(state, _REGION_BIAS["default"])


def generate_7day_forecast(weather: dict) -> dict:
    """
    Returns 7-day forecast data: daily GHI, reliability, confidence bands.
    """
    base_temp   = weather["temperature"]
    base_hum    = weather["humidity"]
    base_cloud  = weather["cloud_cover"]
    city        = weather["city"]
    month       = datetime.now().month
    bias        = _get_region_bias(city)

    rng = np.random.default_rng(abs(hash(city.lower())) % (2**31))

    days = []
    labels = []
    daily_ghi_vals = []
    lower_band = []
    upper_band = []
    reliability_vals = []
    condition_icons = []

    today = datetime.now()
    for d in range(7):
        date_obj = today + timedelta(days=d)
        label = "Today" if d == 0 else date_obj.strftime("%a %d")
        labels.append(label)

        # Drift weather params with uncertainty
        uncertainty = 1 + (d * 0.04)
        cloud_d = float(np.clip(base_cloud + rng.normal(0, 8 * uncertainty), 0, 100))
        hum_d   = float(np.clip(base_hum   + rng.normal(0, 5 * uncertainty), 20, 95))
        temp_d  = float(np.clip(base_temp  + rng.normal(0, 2 * uncertainty), 10, 50))

        X_d = np.array([[temp_d, hum_d, cloud_d, month, float(d)]])
        ghi_d = float(_forecast_model.predict(X_d)[0])
        # Apply regional bias scaling
        bias_factor = bias / 5.0
        ghi_d = float(np.clip(ghi_d * bias_factor, 0, 9))

        conf_half = 0.15 + d * 0.12   # wider confidence over time
        lo = max(0, ghi_d - conf_half)
        hi = min(9, ghi_d + conf_half)

        # Reliability for that day
        cloud_score   = max(0, 100 - cloud_d * 1.1)
        hum_score     = max(0, 100 - max(0, hum_d - 40) * 1.2)
        rel_d = float(np.clip(0.6 * cloud_score + 0.4 * hum_score, 0, 100))
        reliability_vals.append(round(rel_d, 1))

        # Condition icon
        if cloud_d < 20:   cond = "☀️"
        elif cloud_d < 45: cond = "⛅"
        elif cloud_d < 70: cond = "🌥️"
        else:              cond = "☁️"
        condition_icons.append(cond)

        daily_ghi_vals.append(round(ghi_d, 2))
        lower_band.append(round(lo, 2))
        upper_band.append(round(hi, 2))

        days.append({
            "day":         label,
            "date":        date_obj.strftime("%d %b"),
            "ghi":         round(ghi_d, 2),
            "lower":       round(lo, 2),
            "upper":       round(hi, 2),
            "reliability": round(rel_d, 1),
            "condition":   cond,
            "cloud":       round(cloud_d, 1),
            "temp":        round(temp_d, 1),
        })

    # Best day to harvest
    best_idx  = int(np.argmax(daily_ghi_vals))
    worst_idx = int(np.argmin(daily_ghi_vals))

    return {
        "days":        days,
        "labels":      labels,
        "ghi_vals":    daily_ghi_vals,
        "lower_band":  lower_band,
        "upper_band":  upper_band,
        "reliability": reliability_vals,
        "icons":       condition_icons,
        "best_day":    days[best_idx]["day"],
        "worst_day":   days[worst_idx]["day"],
        "best_ghi":    daily_ghi_vals[best_idx],
        "week_avg":    round(float(np.mean(daily_ghi_vals)), 2),
    }
