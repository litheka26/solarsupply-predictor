"""
weather_service.py
Fetches real-time weather data from OpenWeatherMap API.
Falls back to simulated data if API key is not set.
"""
import requests
import numpy as np
from datetime import datetime

OPENWEATHER_API_KEY = "YOUR_OPENWEATHER_API_KEY"  # Replace with actual key
BASE_URL = "https://api.openweathermap.org/data/2.5"


def get_weather_data(city: str) -> dict:
    """
    Fetch current weather + 5-day/3-hour forecast for a city.
    Returns a unified dict with all fields needed by the solar model.
    """
    if OPENWEATHER_API_KEY == "YOUR_OPENWEATHER_API_KEY":
        return _simulated_weather(city)

    try:
        # Current weather
        cur_url = f"{BASE_URL}/weather"
        cur_resp = requests.get(cur_url, params={
            "q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"
        }, timeout=8)
        cur_resp.raise_for_status()
        cur = cur_resp.json()

        # Forecast (used for hourly solar window analysis)
        fc_url = f"{BASE_URL}/forecast"
        fc_resp = requests.get(fc_url, params={
            "q": city, "appid": OPENWEATHER_API_KEY, "units": "metric", "cnt": 8
        }, timeout=8)
        fc_resp.raise_for_status()
        fc = fc_resp.json()

        hourly = []
        for item in fc["list"]:
            hourly.append({
                "time": item["dt_txt"],
                "temp": item["main"]["temp"],
                "humidity": item["main"]["humidity"],
                "cloud_cover": item["clouds"]["all"],
                "wind_speed": item["wind"]["speed"],
                "weather_desc": item["weather"][0]["description"],
            })

        return {
            "city": cur.get("name", city),
            "country": cur["sys"].get("country", ""),
            "temperature": cur["main"]["temp"],
            "feels_like": cur["main"]["feels_like"],
            "humidity": cur["main"]["humidity"],
            "cloud_cover": cur["clouds"]["all"],
            "wind_speed": cur["wind"]["speed"],
            "weather_desc": cur["weather"][0]["description"],
            "weather_main": cur["weather"][0]["main"],
            "visibility": cur.get("visibility", 10000) / 1000,  # km
            "sunrise": cur["sys"]["sunrise"],
            "sunset": cur["sys"]["sunset"],
            "hourly_forecast": hourly,
            "simulated": False,
        }

    except Exception as e:
        print(f"[WeatherService] API error: {e}. Falling back to simulation.")
        return _simulated_weather(city)


def _simulated_weather(city: str) -> dict:
    """Generates realistic simulated weather for demo/hackathon use."""
    rng = np.random.default_rng(abs(hash(city.lower())) % (2**31))

    # India-specific seasonal bias (March = early summer, more sun)
    month = datetime.now().month
    base_temp = 28 + rng.uniform(-5, 5) + max(0, (month - 3) * 1.2)
    cloud_cover = int(rng.uniform(5, 60))
    humidity = int(rng.uniform(30, 80))
    wind_speed = round(rng.uniform(1.5, 9.0), 1)

    now_ts = int(datetime.now().timestamp())
    sunrise_ts = now_ts - 3600 * 5   # ~6 AM local
    sunset_ts = now_ts + 3600 * 7    # ~6 PM local

    hourly = []
    hours = [6, 9, 12, 15, 18, 21]
    for h in hours:
        cloud_h = max(0, min(100, cloud_cover + int(rng.uniform(-15, 15))))
        hourly.append({
            "time": f"Today {h:02d}:00",
            "temp": round(base_temp + (2 if 10 <= h <= 14 else -2), 1),
            "humidity": max(20, humidity + int(rng.uniform(-10, 10))),
            "cloud_cover": cloud_h,
            "wind_speed": round(wind_speed + rng.uniform(-1, 1), 1),
            "weather_desc": _cloud_to_desc(cloud_h),
        })

    return {
        "city": city.title(),
        "country": "IN",
        "temperature": round(base_temp, 1),
        "feels_like": round(base_temp + 2, 1),
        "humidity": humidity,
        "cloud_cover": cloud_cover,
        "wind_speed": wind_speed,
        "weather_desc": _cloud_to_desc(cloud_cover),
        "weather_main": "Clear" if cloud_cover < 30 else "Clouds",
        "visibility": round(rng.uniform(6, 15), 1),
        "sunrise": sunrise_ts,
        "sunset": sunset_ts,
        "hourly_forecast": hourly,
        "simulated": True,
    }


def _cloud_to_desc(cloud_pct: int) -> str:
    if cloud_pct < 15:
        return "clear sky"
    elif cloud_pct < 35:
        return "few clouds"
    elif cloud_pct < 60:
        return "scattered clouds"
    elif cloud_pct < 80:
        return "broken clouds"
    else:
        return "overcast clouds"
