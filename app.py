"""
app.py — Solar Supply Predictor v2.0
Flask backend: routes + API endpoints
New: 7-day forecast, installation advisor, battery planner, heatmap data
"""
from flask import Flask, render_template, jsonify, request
from weather_service import get_weather_data
from solar_model import predict_solar_intensity
from forecast_model import generate_7day_forecast
from installation_advisor import solar_installation_advisor
from battery_planner import plan_battery_storage
import traceback

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/predict", methods=["POST"])
def predict():
    try:
        body = request.get_json(force=True)
        city = (body.get("city") or "").strip()
        if not city:
            return jsonify({"error": "City name is required."}), 400
        weather = get_weather_data(city)
        solar   = predict_solar_intensity(weather)
        return jsonify({"status": "ok", "weather": weather, "solar": solar})
    except Exception:
        traceback.print_exc()
        return jsonify({"error": "Internal server error. Check console."}), 500


@app.route("/api/forecast", methods=["POST"])
def forecast():
    try:
        body = request.get_json(force=True)
        city = (body.get("city") or "").strip()
        if not city:
            return jsonify({"error": "City name is required."}), 400
        weather  = get_weather_data(city)
        fc       = generate_7day_forecast(weather)
        return jsonify({"status": "ok", "weather": weather, "forecast": fc})
    except Exception:
        traceback.print_exc()
        return jsonify({"error": "Forecast failed."}), 500


@app.route("/api/install-advisor", methods=["POST"])
def install_advisor():
    try:
        body        = request.get_json(force=True)
        city        = (body.get("city") or "Delhi").strip()
        monthly_kwh = float(body.get("monthly_kwh", 300))
        roof_area   = float(body.get("roof_area", 50))
        budget      = float(body.get("budget", 300000))
        panel_type  = body.get("panel_type", "mono_perc")
        mounting    = body.get("mounting", "rooftop")

        weather = get_weather_data(city)
        solar   = predict_solar_intensity(weather)

        report = solar_installation_advisor(
            city=city,
            reliability=solar["reliability_score"],
            daily_kwh_per_kw=solar["daily_kwh_per_kw"],
            monthly_consumption_kwh=monthly_kwh,
            roof_area_sqm=roof_area,
            budget_inr=budget,
            panel_type_key=panel_type,
            mounting=mounting,
        )
        return jsonify({"status": "ok", "city": city, "report": report})
    except Exception:
        traceback.print_exc()
        return jsonify({"error": "Installation advisor failed."}), 500


@app.route("/api/battery-planner", methods=["POST"])
def battery_planner_route():
    try:
        body          = request.get_json(force=True)
        city          = (body.get("city") or "Delhi").strip()
        monthly_kwh   = float(body.get("monthly_kwh", 300))
        system_kwp    = float(body.get("system_kwp", 5))
        backup_hours  = float(body.get("backup_hours", 6))
        critical_load = float(body.get("critical_load_kw", 1.5))
        battery_type  = body.get("battery_type", "lifepo4")

        weather = get_weather_data(city)
        solar   = predict_solar_intensity(weather)

        plan = plan_battery_storage(
            city=city,
            reliability_score=solar["reliability_score"],
            daily_kwh_per_kw=solar["daily_kwh_per_kw"],
            system_kwp=system_kwp,
            monthly_consumption_kwh=monthly_kwh,
            backup_hours=backup_hours,
            critical_load_kw=critical_load,
            battery_type_key=battery_type,
        )
        return jsonify({"status": "ok", "city": city, "plan": plan})
    except Exception:
        traceback.print_exc()
        return jsonify({"error": "Battery planner failed."}), 500


@app.route("/api/heatmap-data")
def heatmap_data():
    data = _india_heatmap_data()
    return jsonify({"status": "ok", "cities": data})


def _india_heatmap_data():
    return [
        {"city": "Jaisalmer",          "lat": 26.91, "lon": 70.91, "ghi": 6.8, "level": "HIGH"},
        {"city": "Jodhpur",            "lat": 26.29, "lon": 73.02, "ghi": 6.5, "level": "HIGH"},
        {"city": "Bikaner",            "lat": 28.01, "lon": 73.31, "ghi": 6.4, "level": "HIGH"},
        {"city": "Jaipur",             "lat": 26.91, "lon": 75.78, "ghi": 6.2, "level": "HIGH"},
        {"city": "Ahmedabad",          "lat": 23.02, "lon": 72.57, "ghi": 6.1, "level": "HIGH"},
        {"city": "Surat",              "lat": 21.17, "lon": 72.83, "ghi": 5.8, "level": "HIGH"},
        {"city": "Vadodara",           "lat": 22.30, "lon": 73.20, "ghi": 5.9, "level": "HIGH"},
        {"city": "Nagpur",             "lat": 21.14, "lon": 79.08, "ghi": 5.7, "level": "HIGH"},
        {"city": "Bhopal",             "lat": 23.25, "lon": 77.40, "ghi": 5.6, "level": "HIGH"},
        {"city": "Indore",             "lat": 22.71, "lon": 75.85, "ghi": 5.7, "level": "HIGH"},
        {"city": "Hyderabad",          "lat": 17.38, "lon": 78.48, "ghi": 5.5, "level": "HIGH"},
        {"city": "Vijayawada",         "lat": 16.50, "lon": 80.64, "ghi": 5.6, "level": "HIGH"},
        {"city": "Visakhapatnam",      "lat": 17.68, "lon": 83.21, "ghi": 5.3, "level": "MEDIUM"},
        {"city": "Bengaluru",          "lat": 12.97, "lon": 77.59, "ghi": 5.3, "level": "MEDIUM"},
        {"city": "Chennai",            "lat": 13.08, "lon": 80.27, "ghi": 5.2, "level": "MEDIUM"},
        {"city": "Coimbatore",         "lat": 11.01, "lon": 76.96, "ghi": 5.3, "level": "MEDIUM"},
        {"city": "Madurai",            "lat":  9.92, "lon": 78.11, "ghi": 5.4, "level": "MEDIUM"},
        {"city": "Tirunelveli",        "lat":  8.72, "lon": 77.69, "ghi": 5.5, "level": "HIGH"},
        {"city": "Mumbai",             "lat": 19.07, "lon": 72.87, "ghi": 5.4, "level": "MEDIUM"},
        {"city": "Pune",               "lat": 18.52, "lon": 73.85, "ghi": 5.5, "level": "HIGH"},
        {"city": "Nashik",             "lat": 19.99, "lon": 73.78, "ghi": 5.6, "level": "HIGH"},
        {"city": "Delhi",              "lat": 28.61, "lon": 77.20, "ghi": 5.1, "level": "MEDIUM"},
        {"city": "Chandigarh",         "lat": 30.73, "lon": 76.78, "ghi": 4.9, "level": "MEDIUM"},
        {"city": "Amritsar",           "lat": 31.63, "lon": 74.87, "ghi": 4.8, "level": "MEDIUM"},
        {"city": "Lucknow",            "lat": 26.84, "lon": 80.94, "ghi": 4.9, "level": "MEDIUM"},
        {"city": "Varanasi",           "lat": 25.31, "lon": 82.97, "ghi": 4.7, "level": "MEDIUM"},
        {"city": "Patna",              "lat": 25.59, "lon": 85.13, "ghi": 4.6, "level": "MEDIUM"},
        {"city": "Kolkata",            "lat": 22.57, "lon": 88.36, "ghi": 4.5, "level": "MEDIUM"},
        {"city": "Bhubaneswar",        "lat": 20.29, "lon": 85.82, "ghi": 5.0, "level": "MEDIUM"},
        {"city": "Raipur",             "lat": 21.25, "lon": 81.62, "ghi": 5.1, "level": "MEDIUM"},
        {"city": "Ranchi",             "lat": 23.34, "lon": 85.31, "ghi": 4.7, "level": "MEDIUM"},
        {"city": "Kochi",              "lat":  9.93, "lon": 76.26, "ghi": 4.7, "level": "MEDIUM"},
        {"city": "Thiruvananthapuram", "lat":  8.52, "lon": 76.94, "ghi": 4.8, "level": "MEDIUM"},
        {"city": "Guwahati",           "lat": 26.18, "lon": 91.74, "ghi": 4.2, "level": "LOW"},
        {"city": "Shillong",           "lat": 25.57, "lon": 91.88, "ghi": 3.9, "level": "LOW"},
        {"city": "Shimla",             "lat": 31.10, "lon": 77.17, "ghi": 4.5, "level": "MEDIUM"},
        {"city": "Dehradun",           "lat": 30.31, "lon": 78.03, "ghi": 4.6, "level": "MEDIUM"},
        {"city": "Jammu",              "lat": 32.73, "lon": 74.87, "ghi": 4.4, "level": "MEDIUM"},
        {"city": "Leh",                "lat": 34.16, "lon": 77.58, "ghi": 6.1, "level": "HIGH"},
        {"city": "Puducherry",         "lat": 11.93, "lon": 79.83, "ghi": 5.3, "level": "MEDIUM"},
        {"city": "Aurangabad",         "lat": 19.87, "lon": 75.34, "ghi": 5.5, "level": "HIGH"},
        {"city": "Mysuru",             "lat": 12.29, "lon": 76.63, "ghi": 5.4, "level": "MEDIUM"},
        {"city": "Gurugram",           "lat": 28.46, "lon": 77.02, "ghi": 5.0, "level": "MEDIUM"},
        {"city": "Mangaluru",          "lat": 12.91, "lon": 74.85, "ghi": 4.8, "level": "MEDIUM"},
        {"city": "Kolhapur",           "lat": 16.70, "lon": 74.23, "ghi": 5.2, "level": "MEDIUM"},
    ]


@app.route("/api/health")
def health():
    return jsonify({"status": "healthy", "version": "2.0.0"})


if __name__ == "__main__":
    print("=" * 60)
    print("  🌞  Solar Supply Predictor v2.0  –  Starting…")
    print("  🔗  http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, port=5000)
