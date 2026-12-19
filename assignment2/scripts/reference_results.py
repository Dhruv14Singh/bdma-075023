#!/usr/bin/env python3
"""Recompute report reference outputs from normalized hourly records.

These reference outputs are an independent calculation from the same prepared
records; they are not a substitute for running the MongoDB query pipelines.
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "data/clean/hourly_rentals.json").read_text(encoding="utf-8"))
OUT = ROOT / "data/clean/reference_results.json"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

active = [r for r in DATA if r["functioning_day"] == "Yes"]
slots = defaultdict(list)
weather = defaultdict(list)
for row in active:
    slots[(row["weekday"], row["hour"])].append(row["rented_bike_count"])
    exposure = "precipitation" if row["rainfall_mm"] > 0 or row["snowfall_cm"] > 0 else "dry"
    weather[(row["season"], exposure)].append(row["rented_bike_count"])

ranked_slots = [
    {"weekday": WEEKDAYS[day], "hour": hour, "total_bikes": sum(values), "eligible_hours": len(values), "mean_bikes_per_hour": round(sum(values) / len(values), 1)}
    for (day, hour), values in slots.items() if len(values) >= 30
]
ranked_slots.sort(key=lambda x: (-x["mean_bikes_per_hour"], x["weekday"], x["hour"]))
weather_rows = [
    {"season": season, "weather_exposure": exposure, "total_bikes": sum(values), "eligible_hours": len(values), "mean_bikes_per_hour": round(sum(values) / len(values), 1)}
    for (season, exposure), values in weather.items()
]
weather_rows.sort(key=lambda x: (x["season"], x["weather_exposure"]))

exposure_totals = {}
for exposure in ("dry", "precipitation"):
    values = [row["rented_bike_count"] for row in active if ("precipitation" if row["rainfall_mm"] > 0 or row["snowfall_cm"] > 0 else "dry") == exposure]
    exposure_totals[exposure] = {"total_bikes": sum(values), "eligible_hours": len(values), "mean_bikes_per_hour": round(sum(values) / len(values), 1)}

results = {
    "source_total_records": len(DATA),
    "functioning_hours": len(active),
    "non_functioning_hours": len(DATA) - len(active),
    "q00_high_demand_examples": [
        {k: r[k] for k in ("date", "hour", "weekday", "season", "rented_bike_count")}
        for r in sorted([r for r in active if r["rented_bike_count"] >= 2500], key=lambda x: (-x["rented_bike_count"], x["date"]))[:5]
    ],
    "q01_top_10_weekday_hour_slots": ranked_slots[:10],
    "q02_season_by_precipitation": weather_rows,
    "q02_overall_precipitation_comparison": exposure_totals,
}
OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
print(json.dumps(results, indent=2))
