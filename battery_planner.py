"""
battery_planner.py
Battery storage sizing planner with chemistry comparison, 
cost analysis, and autonomy calculation.
"""
import numpy as np

# ── Battery chemistry database ─────────────────────────────────────────────
BATTERY_TYPES = {
    "lifepo4": {
        "name": "LiFePO₄ (Lithium Iron Phosphate)",
        "short": "LiFePO₄",
        "usable_dod": 0.90,         # depth of discharge
        "round_trip_eff": 0.96,
        "cycle_life": 4000,
        "cost_per_kwh": 18000,      # ₹/kWh
        "temp_range": "-20 to 60°C",
        "self_discharge_per_month": 0.02,
        "pros": ["Long cycle life", "Very safe (no thermal runaway)", "Wide temp range"],
        "cons": ["Higher upfront cost", "Lower energy density than NMC"],
        "recommended": True,
        "warranty_years": 10,
    },
    "nmc": {
        "name": "NMC (Lithium Nickel Manganese Cobalt)",
        "short": "NMC",
        "usable_dod": 0.85,
        "round_trip_eff": 0.97,
        "cycle_life": 2000,
        "cost_per_kwh": 15000,
        "temp_range": "0 to 45°C",
        "self_discharge_per_month": 0.03,
        "pros": ["Higher energy density", "Lower cost", "Fast charge"],
        "cons": ["Less stable at high temp", "Shorter cycle life"],
        "recommended": False,
        "warranty_years": 8,
    },
    "lead_acid": {
        "name": "VRLA / AGM Lead-Acid",
        "short": "Lead-Acid",
        "usable_dod": 0.50,
        "round_trip_eff": 0.80,
        "cycle_life": 700,
        "cost_per_kwh": 6000,
        "temp_range": "10 to 40°C",
        "self_discharge_per_month": 0.05,
        "pros": ["Very low cost", "Widely available", "Easy to recycle"],
        "cons": ["Short cycle life", "Heavy", "Needs ventilation", "Low DoD"],
        "recommended": False,
        "warranty_years": 3,
    },
    "sodium_ion": {
        "name": "Sodium-Ion (Na-Ion)",
        "short": "Na-Ion",
        "usable_dod": 0.85,
        "round_trip_eff": 0.94,
        "cycle_life": 3000,
        "cost_per_kwh": 12000,
        "temp_range": "-20 to 60°C",
        "self_discharge_per_month": 0.025,
        "pros": ["No lithium needed", "Performs well in heat", "Emerging cost reduction"],
        "cons": ["Lower energy density", "Less mature supply chain"],
        "recommended": False,
        "warranty_years": 8,
    },
}

GRID_TARIFF = 8.5    # ₹/kWh

def plan_battery_storage(
    city: str,
    reliability_score: float,
    daily_kwh_per_kw: float,
    system_kwp: float = 5.0,
    monthly_consumption_kwh: float = 300,
    backup_hours: float = 6.0,
    critical_load_kw: float = 1.5,
    battery_type_key: str = "lifepo4",
    num_batteries: int = 1,
) -> dict:
    """
    Full battery storage planning report.
    """
    batt = BATTERY_TYPES.get(battery_type_key, BATTERY_TYPES["lifepo4"])

    # ── 1. Load analysis ─────────────────────────────────────────────────
    daily_consumption   = monthly_consumption_kwh / 30
    peak_load_kw        = critical_load_kw
    energy_to_backup    = critical_load_kw * backup_hours     # kWh needed

    # ── 2. Battery sizing ────────────────────────────────────────────────
    # Required gross capacity accounting for DoD and round-trip efficiency
    gross_capacity      = energy_to_backup / (batt["usable_dod"] * batt["round_trip_eff"])
    gross_capacity      = round(gross_capacity, 2)

    # Battery units (assume 5 kWh per unit for LiFePO4, else scale)
    kwh_per_unit_map    = {"lifepo4": 5.12, "nmc": 4.8, "lead_acid": 2.0, "sodium_ion": 5.0}
    kwh_per_unit        = kwh_per_unit_map.get(battery_type_key, 5.0)
    units_needed        = max(1, int(np.ceil(gross_capacity / kwh_per_unit)))
    total_kwh           = round(units_needed * kwh_per_unit, 2)
    usable_kwh          = round(total_kwh * batt["usable_dod"], 2)

    # ── 3. Solar-battery match ───────────────────────────────────────────
    daily_solar_gen     = system_kwp * daily_kwh_per_kw
    daily_surplus       = max(0, daily_solar_gen - daily_consumption)
    daily_deficit       = max(0, daily_consumption - daily_solar_gen)
    battery_covers      = min(usable_kwh, daily_deficit)
    grid_dependency_pct = max(0, (daily_deficit - battery_covers) / daily_consumption * 100)
    self_sufficiency    = 100 - grid_dependency_pct

    # Charge cycles per year (conservative)
    cycles_per_year     = 300 if reliability_score >= 60 else 240
    calendar_life_yrs   = batt["cycle_life"] / cycles_per_year
    battery_life_yrs    = min(calendar_life_yrs, batt["warranty_years"] + 2)

    # ── 4. Cost analysis ─────────────────────────────────────────────────
    battery_cost        = total_kwh * batt["cost_per_kwh"]
    bms_cost            = units_needed * 3500       # BMS per unit
    inverter_add        = 15000 if system_kwp <= 5 else 25000   # hybrid inverter upgrade
    installation        = 8000
    total_batt_cost     = battery_cost + bms_cost + inverter_add + installation

    # Annual savings from battery (avoid peak grid tariff)
    peak_tariff_premium = 3.0   # ₹/kWh extra during peak
    annual_batt_savings = battery_covers * 365 * peak_tariff_premium
    # Backup value (avoided outage losses)
    backup_value        = backup_hours * critical_load_kw * GRID_TARIFF * 50  # 50 outages/yr
    total_annual_benefit= annual_batt_savings + backup_value
    payback_years       = round(total_batt_cost / max(total_annual_benefit, 1), 1)

    # ── 5. Autonomy scenarios ────────────────────────────────────────────
    autonomy_scenarios  = _autonomy_table(usable_kwh, batt["round_trip_eff"])

    # ── 6. Compare all chemistries ───────────────────────────────────────
    comparison          = _compare_batteries(gross_capacity)

    # ── 7. Operational tips ──────────────────────────────────────────────
    tips                = _operational_tips(city, reliability_score, batt["short"])

    return {
        "load_analysis": {
            "daily_consumption_kwh": round(daily_consumption, 2),
            "critical_load_kw": critical_load_kw,
            "backup_hours_target": backup_hours,
            "energy_to_backup_kwh": round(energy_to_backup, 2),
        },
        "sizing": {
            "gross_capacity_kwh": gross_capacity,
            "units_needed": units_needed,
            "kwh_per_unit": kwh_per_unit,
            "total_installed_kwh": total_kwh,
            "usable_kwh": usable_kwh,
            "battery_type": batt["name"],
            "dod": f"{int(batt['usable_dod']*100)}%",
        },
        "solar_match": {
            "daily_solar_gen_kwh": round(daily_solar_gen, 2),
            "daily_surplus_kwh": round(daily_surplus, 2),
            "daily_deficit_kwh": round(daily_deficit, 2),
            "self_sufficiency_pct": round(self_sufficiency, 1),
            "grid_dependency_pct": round(grid_dependency_pct, 1),
        },
        "costs": {
            "battery_cost": round(battery_cost),
            "bms_cost": round(bms_cost),
            "inverter_upgrade": round(inverter_add),
            "installation": installation,
            "total_battery_system_cost": round(total_batt_cost),
            "annual_savings_inr": round(total_annual_benefit),
            "payback_years": payback_years,
            "battery_life_years": round(battery_life_yrs, 1),
        },
        "performance": {
            "round_trip_efficiency": f"{int(batt['round_trip_eff']*100)}%",
            "cycle_life": batt["cycle_life"],
            "cycles_per_year": cycles_per_year,
            "calendar_life_yrs": round(calendar_life_yrs, 1),
            "self_discharge_monthly": f"{int(batt['self_discharge_per_month']*100)}%",
            "temp_range": batt["temp_range"],
        },
        "autonomy_scenarios": autonomy_scenarios,
        "battery_comparison": comparison,
        "tips": tips,
        "pros": batt["pros"],
        "cons": batt["cons"],
        "recommended_chemistry": "LiFePO₄ — safest for Indian climate conditions",
        "inverter_recommendation": _inverter_rec(system_kwp, total_kwh),
    }


def _autonomy_table(usable_kwh: float, eff: float) -> list:
    scenarios = [
        {"load": "Essential only (lights + fans + phone)", "kw": 0.4},
        {"load": "Basic comfort (+ refrigerator + TV)",    "kw": 0.8},
        {"load": "Normal household",                        "kw": 1.5},
        {"load": "High load (AC + appliances)",             "kw": 3.0},
    ]
    rows = []
    for s in scenarios:
        hours = round(usable_kwh * eff / s["kw"], 1)
        rows.append({"scenario": s["load"], "load_kw": s["kw"], "autonomy_hours": hours})
    return rows


def _compare_batteries(required_kwh: float) -> list:
    rows = []
    for key, b in BATTERY_TYPES.items():
        gross = required_kwh / (b["usable_dod"] * b["round_trip_eff"])
        cost  = gross * b["cost_per_kwh"]
        rows.append({
            "name":         b["short"],
            "gross_kwh":    round(gross, 1),
            "cost_inr":     round(cost),
            "cycle_life":   b["cycle_life"],
            "efficiency":   f"{int(b['round_trip_eff']*100)}%",
            "warranty":     f"{b['warranty_years']} yrs",
            "recommended":  b["recommended"],
        })
    return rows


def _operational_tips(city: str, reliability: float, chem: str) -> list:
    tips = [
        f"🌡 {chem} performs best between 15–35°C — ensure shaded/ventilated battery enclosure.",
        "🔌 Set charge cut-off at 95% SoC and discharge floor at 10% to maximise cycle life.",
        "📅 Perform monthly battery health check via your BMS app.",
        "⚡ Use Time-of-Use scheduling: charge battery during peak solar (10 AM–2 PM).",
        "🔋 In monsoon months (Jun–Sep), maximise battery charging on clear-sky days.",
    ]
    if reliability < 50:
        tips.append("☁ Low solar reliability — consider a larger battery bank for multi-day autonomy.")
    if "Chennai" in city or "Kerala" in city.lower() or "Mumbai" in city:
        tips.append("🌊 Coastal location: use IP65+ enclosures to protect against humidity and salt air.")
    return tips


def _inverter_rec(kwp: float, batt_kwh: float) -> dict:
    if kwp <= 3:
        return {
            "type": "Hybrid Inverter (Single-Phase)",
            "size_kw": 3,
            "brands": ["Growatt MIN 3000TL-XH", "Deye SUN-3K-SG04LP1"],
            "price_range": "₹25,000 – ₹40,000",
        }
    elif kwp <= 6:
        return {
            "type": "Hybrid Inverter (Single/Three-Phase)",
            "size_kw": 5,
            "brands": ["Sungrow SH5.0RS", "Growatt SPH5000TL3 BH-UP"],
            "price_range": "₹45,000 – ₹75,000",
        }
    else:
        return {
            "type": "Three-Phase Hybrid Inverter",
            "size_kw": 10,
            "brands": ["Fronius Symo GEN24 10.0 Plus", "SMA Sunny Tripower Smart Energy"],
            "price_range": "₹90,000 – ₹1,50,000",
        }
