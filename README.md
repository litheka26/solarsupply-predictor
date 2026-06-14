# ☀️ Solar Supply Predictor
**AI-Based Regional Solar Energy Forecast System**  
*Built for India's 500 GW Renewable Energy Mission 2030*

---

## 🚀 Quick Start (Run Locally in 3 Steps)

### 1. Install Dependencies
```bash
cd solar-supply-predictor
pip install -r requirements.txt
```

### 2. (Optional) Add Your OpenWeatherMap API Key
Open `weather_service.py` and replace:
```python
OPENWEATHER_API_KEY = "YOUR_OPENWEATHER_API_KEY"
```
Get a free key at https://openweathermap.org/api

> **Without a key**, the app uses realistic simulated weather data — fully functional for demo/hackathon use.

### 3. Run the App
```bash
python app.py
```
Open your browser at **http://127.0.0.1:5000**

---

## 📁 Project Structure
```
solar-supply-predictor/
├── app.py              ← Flask backend + API routes
├── solar_model.py      ← ML prediction model (RandomForest)
├── weather_service.py  ← OpenWeatherMap API integration
├── requirements.txt    ← Python dependencies
├── templates/
│   └── index.html      ← Dashboard UI
└── static/
    ├── style.css       ← Dark solar-themed stylesheet
    └── script.js       ← Chart.js + API calls
```

---

## ✨ Features

| Feature | Description |
|--------|-------------|
| 🌦 Weather Integration | Real-time temp, humidity, cloud cover, wind speed |
| 🤖 ML Prediction | RandomForest model trained on physics-inspired synthetic data |
| 📊 Reliability Score | 0–100 weighted solar generation reliability index |
| 🕐 Best Window | Optimal 3-hour solar generation window |
| 🚨 Risk Alerts | Warns about clouds, humidity, wind, heat stress |
| ⚡ Smart Recs | Suggests when to run EV charging, irrigation, battery charging |
| 🏗 Infra Advisor | Recommends panel capacity, ROI, and annual savings |
| 🟢🟡🔴 Potential | Color-coded solar potential indicator |
| 📈 Charts | Hourly GHI forecast + solar condition radar chart |

---

## 🗜 Generate ZIP Archive
```bash
python -c "import shutil; shutil.make_archive('solar-supply-predictor', 'zip', '.', 'solar-supply-predictor')"
```

---

## 📦 Sample Output (Jaipur)
```
City: Jaipur, IN
Temperature: 33°C | Humidity: 38% | Cloud Cover: 12%
Solar Intensity: 742 W/m²
Reliability Score: 84.2 / 100
Potential: 🟢 HIGH
Best Window: 10:00 – 13:00 (avg 810 W/m²)
Daily Yield: 5.8 kWh/kWp
Alert: ✅ Conditions are favorable for optimal solar generation
```
