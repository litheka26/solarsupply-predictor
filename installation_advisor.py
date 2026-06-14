"""
installation_advisor.py
Detailed solar installation advisor with panel types, mounting options,
government subsidies, and full financial analysis.
"""
import numpy as np
from datetime import datetime

# ── Panel technology database ──────────────────────────────────────────────
PANEL_TYPES = {
    "mono_perc": {
        "name": "Mono-PERC",
        "efficiency": 0.21,
        "cost_per_w": 38,          # ₹/Wp
        "degradation": 0.005,      # per year
        "temp_coeff": -0.0035,
        "best_for": "High efficiency, limited roof space",
        "warranty_years": 25,
    },
    "polycrystalline": {
        "name": "Polycrystalline",
        "efficiency": 0.17,
        "cost_per_w": 28,
        "degradation": 0.007,
        "temp_coeff": -0.004,
        "best_for": "Budget-friendly, large installations",
        "warranty_years": 25,
    },
    "bifacial": {
        "name": "Bifacial Mono",
        "efficiency": 0.23,
        "cost_per_w": 45,
        "degradation": 0.004,
        "temp_coeff": -0.003,
        "best_for": "Ground-mount, carport — captures reflected light",
        "warranty_years": 30,
    },
    "thin_film": {
        "name": "Thin Film (CdTe)",
        "efficiency": 0.14,
        "cost_per_w": 22,
        "degradation": 0.008,
        "temp_coeff": -0.002,
        "best_for": "Low-light / diffuse radiation regions",
        "warranty_years": 20,
    },
    "hjt": {
        "name": "HJT (TOPCon)",
        "efficiency": 0.245,
        "cost_per_w": 55,
        "degradation": 0.003,
        "temp_coeff": -0.0025,
        "best_for": "Premium installations, hot climates",
        "warranty_years": 30,
    },
}

# ── Government subsidy scheme (PM Surya Ghar Muft Bijli Yojana 2024) ───────
SUBSIDY_SLABS = [
    {"max_kw": 2,  "subsidy_pct": 0.40, "label": "40% (up to 2 kWp)"},
    {"max_kw": 3,  "subsidy_pct": 0.20, "label": "+20% (2–3 kWp)"},
    {"max_kw": 10, "subsidy_pct": 0.00, "label": "No subsidy (> 3 kWp residential)"},
]

GRID_TARIFF_PER_KWH = 8.5   # average India ₹/kWh

def compute_subsidy(system_kw: float, system_cost: float) -> dict:
    """Calculate PM Surya Ghar subsidy."""
    if system_kw <= 2:
        subsidy = system_cost * 0.40
        label = "40% subsidy on full system"
    elif system_kw <= 3:
        # 40% on first 2 kWp + 20% on next 1 kWp
        cost_per_kw = system_cost / system_kw
        subsidy = (cost_per_kw * 2 * 0.40) + (cost_per_kw * 1 * 0.20)
        label = "40% on 2 kWp + 20% on next 1 kWp"
    else:
        cost_per_kw = system_cost / system_kw
        subsidy = (cost_per_kw * 2 * 0.40) + (cost_per_kw * 1 * 0.20)
        label = "Subsidy capped at 3 kWp residential limit"
    return {"amount": round(subsidy), "label": label}


def solar_installation_advisor(
    city: str,
    reliability: float,
    daily_kwh_per_kw: float,
    monthly_consumption_kwh: float = 300,
    roof_area_sqm: float = 50,
    budget_inr: float = 300000,
    panel_type_key: str = "mono_perc",
    mounting: str = "rooftop",
) -> dict:
    """
    Full installation advisory report.
    """
    panel = PANEL_TYPES.get(panel_type_key, PANEL_TYPES["mono_perc"])
    rng   = np.random.default_rng(abs(hash(city.lower())) % (2**31))

    # ── 1. System sizing ─────────────────────────────────────────────────
    daily_demand_kwh    = monthly_consumption_kwh / 30
    solar_fraction      = 0.80   # target 80% solar coverage
    required_daily_solar= daily_demand_kwh * solar_fraction
    # kWp needed = daily kWh needed / (daily yield per kWp)
    kwp_required        = required_daily_solar / max(daily_kwh_per_kw, 2.5)
    kwp_required        = round(min(kwp_required, roof_area_sqm / 7), 2)   # ~7 m²/panel

    # ── 2. Panel count & area ────────────────────────────────────────────
    panel_watt          = 400      # standard 400 Wp panel
    panel_area_sqm      = 2.0      # ~2 m² per panel
    num_panels          = max(1, round(kwp_required * 1000 / panel_watt))
    actual_kwp          = round(num_panels * panel_watt / 1000, 2)
    area_needed         = round(num_panels * panel_area_sqm, 1)

    # ── 3. Cost analysis ─────────────────────────────────────────────────
    panel_cost          = actual_kwp * 1000 * panel["cost_per_w"]
    inverter_cost       = actual_kwp * 8000    # ₹8000/kWp for string inverter
    mounting_cost       = actual_kwp * 5000
    wiring_cost         = actual_kwp * 3000
    installation_labour = actual_kwp * 4000
    misc_cost           = actual_kwp * 2000    # permits, earthing etc.
    total_system_cost   = panel_cost + inverter_cost + mounting_cost + wiring_cost + installation_labour + misc_cost

    subsidy             = compute_subsidy(actual_kwp, total_system_cost)
    net_cost            = max(0, total_system_cost - subsidy["amount"])

    # ── 4. Financial returns ─────────────────────────────────────────────
    annual_generation   = actual_kwp * daily_kwh_per_kw * 365
    annual_savings_inr  = annual_generation * GRID_TARIFF_PER_KWH
    simple_payback      = net_cost / max(annual_savings_inr, 1)

    # 25-year cumulative savings (with 3% tariff escalation, 0.5% degradation)
    cumulative = 0
    gen = annual_generation
    tariff = GRID_TARIFF_PER_KWH
    yearly_cashflow = []
    for y in range(1, 26):
        gen     *= (1 - panel["degradation"])
        tariff  *= 1.03
        savings  = gen * tariff
        cumulative += savings
        if y <= 10:
            yearly_cashflow.append(round(savings))

    net_25yr_profit     = cumulative - net_cost
    lcoe                = net_cost / max(cumulative / GRID_TARIFF_PER_KWH, 1)   # ₹/kWh

    # ── 5. CO₂ offset ────────────────────────────────────────────────────
    co2_per_kwh_grid    = 0.72    # kg CO₂ per kWh (India grid average)
    annual_co2_saved    = round(annual_generation * co2_per_kwh_grid / 1000, 2)   # tonnes

    # ── 6. Recommendations ───────────────────────────────────────────────
    recommended_panel   = _recommend_panel(reliability, roof_area_sqm)
    orientation_tip     = _orientation_tip(city)
    inverter_type       = "String Inverter" if actual_kwp <= 5 else "Central Inverter"
    if num_panels > 8:
        inverter_type  += " + Module-level Power Electronics (MLPE) optional"

    # Compare panel types
    panel_comparison    = _compare_panels(actual_kwp, daily_kwh_per_kw)

    return {
        "sizing": {
            "monthly_consumption": monthly_consumption_kwh,
            "kwp_required": kwp_required,
            "actual_kwp": actual_kwp,
            "num_panels": num_panels,
            "panel_wattage": panel_watt,
            "area_needed_sqm": area_needed,
            "roof_area_available": roof_area_sqm,
        },
        "costs": {
            "total_system_cost": round(total_system_cost),
            "subsidy_amount": subsidy["amount"],
            "subsidy_label": subsidy["label"],
            "net_cost_after_subsidy": round(net_cost),
            "cost_breakdown": {
                "panels":       round(panel_cost),
                "inverter":     round(inverter_cost),
                "mounting":     round(mounting_cost),
                "wiring":       round(wiring_cost),
                "labour":       round(installation_labour),
                "misc":         round(misc_cost),
            }
        },
        "returns": {
            "annual_generation_kwh": round(annual_generation, 1),
            "annual_savings_inr": round(annual_savings_inr),
            "simple_payback_years": round(simple_payback, 1),
            "net_25yr_profit_inr": round(net_25yr_profit),
            "lcoe_per_kwh": round(lcoe, 2),
            "yearly_cashflow": yearly_cashflow,
            "co2_saved_tonnes_yr": annual_co2_saved,
        },
        "technical": {
            "recommended_panel": recommended_panel,
            "selected_panel": panel["name"],
            "panel_efficiency": f"{panel['efficiency']*100:.1f}%",
            "inverter_type": inverter_type,
            "orientation_tip": orientation_tip,
            "mounting_type": mounting,
            "warranty_years": panel["warranty_years"],
            "degradation_per_yr": f"{panel['degradation']*100:.1f}%",
        },
        "panel_comparison": panel_comparison,
        "government_scheme": {
            "scheme_name": "PM Surya Ghar Muft Bijli Yojana",
            "subsidy_label": subsidy["label"],
            "apply_url": "https://pmsuryaghar.gov.in",
        },
    }


def _recommend_panel(reliability: float, area: float) -> str:
    if area < 30:
        return "HJT (TOPCon) — maximum output in limited space"
    if reliability >= 70:
        return "Mono-PERC or Bifacial — excellent for high-sun regions"
    elif reliability >= 45:
        return "Mono-PERC — best efficiency/cost ratio for moderate sun"
    else:
        return "Thin Film or Mono-PERC — handles diffuse/low-light better"


def _orientation_tip(city: str) -> str:
    city_l = city.lower()
    # South India → slightly lower tilt
    south = ["chennai","bengaluru","hyderabad","kochi","coimbatore","madurai","visakhapatnam"]
    north = ["delhi","chandigarh","amritsar","shimla","jammu","srinagar"]
    if any(c in city_l for c in south):
        return "Face panels South at 10–15° tilt. Consider East-West bifacial for flat roofs."
    elif any(c in city_l for c in north):
        return "Face panels South at 25–30° tilt for maximum annual yield."
    else:
        return "Face panels South at 18–22° tilt. Avoid shading between 9 AM – 3 PM."


def _compare_panels(kwp: float, daily_yield: float) -> list:
    rows = []
    for key, p in PANEL_TYPES.items():
        cost = kwp * 1000 * p["cost_per_w"]
        ann  = kwp * daily_yield * 365 * (p["efficiency"] / 0.20)
        rows.append({
            "name":       p["name"],
            "efficiency": f"{p['efficiency']*100:.0f}%",
            "cost_inr":   round(cost),
            "ann_kwh":    round(ann),
            "warranty":   f"{p['warranty_years']} yrs",
            "best_for":   p["best_for"],
        })
    return rows
