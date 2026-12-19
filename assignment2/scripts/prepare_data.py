#!/usr/bin/env python3
"""Normalize the UCI Seoul Bike Sharing Demand CSV into MongoDB JSON.

Run from the assignment2-seoul-bike folder:
    python3 scripts/prepare_data.py
Requires only the Python standard library. The source CSV is retained unchanged.
"""
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "SeoulBikeData.csv"
CLEAN = ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)

FIELDS = {
    "Rented Bike Count": ("rented_bike_count", int),
    "Hour": ("hour", int),
    "Temperature(캜)": ("temperature_c", float),
    "Humidity(%)": ("humidity_pct", int),
    "Wind speed (m/s)": ("wind_speed_m_s", float),
    "Visibility (10m)": ("visibility_10m_units", int),
    "Dew point temperature(캜)": ("dew_point_c", float),
    "Solar Radiation (MJ/m2)": ("solar_radiation_mj_m2", float),
    "Rainfall(mm)": ("rainfall_mm", float),
    "Snowfall (cm)": ("snowfall_cm", float),
    "Seasons": ("season", str),
    "Holiday": ("holiday", str),
    "Functioning Day": ("functioning_day", str),
}

with SOURCE.open("r", encoding="cp949", newline="") as stream:
    reader = csv.DictReader(stream)
    raw = list(reader)

clean = []
errors = Counter()
seen = set()
for row in raw:
    try:
        parsed_date = datetime.strptime(row["Date"], "%d/%m/%Y").date()
        doc = {"date": parsed_date.isoformat(), "weekday": parsed_date.weekday()}
        for source_field, (field, cast) in FIELDS.items():
            raw_value = row[source_field]
            if raw_value is None or raw_value.strip() == "":
                raise ValueError(f"missing {source_field}")
            value = cast(raw_value) if cast is not str else raw_value.strip()
            doc[field] = value
    except (KeyError, TypeError, ValueError) as exc:
        errors[f"invalid_or_missing_value:{exc}"] += 1
        continue

    doc["record_id"] = f"{doc['date']}_{doc['hour']:02d}"
    if doc["record_id"] in seen:
        errors["duplicate_date_hour"] += 1
        continue
    seen.add(doc["record_id"])

    if not 0 <= doc["hour"] <= 23:
        errors["hour_out_of_range"] += 1
        continue
    if doc["rented_bike_count"] < 0:
        errors["negative_rentals"] += 1
        continue
    if not 0 <= doc["humidity_pct"] <= 100:
        errors["humidity_out_of_range"] += 1
        continue
    if doc["rainfall_mm"] < 0 or doc["snowfall_cm"] < 0 or doc["wind_speed_m_s"] < 0:
        errors["negative_weather_measure"] += 1
        continue
    if doc["season"] not in {"Winter", "Spring", "Summer", "Autumn"}:
        errors["unknown_season"] += 1
        continue
    if doc["holiday"] not in {"Holiday", "No Holiday"}:
        errors["unknown_holiday_value"] += 1
        continue
    if doc["functioning_day"] not in {"Yes", "No"}:
        errors["unknown_functioning_value"] += 1
        continue
    clean.append(doc)

clean.sort(key=lambda x: (x["date"], x["hour"]))
(CLEAN / "hourly_rentals.json").write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8")

# Recheck the cleaned data for completeness, types, ranges and unique date-hour keys.
expected_fields = {"record_id", "date", "weekday", *[v[0] for v in FIELDS.values()]}
missing_fields = sum(1 for d in clean for field in expected_fields if field not in d)
ids = [d["record_id"] for d in clean]
audit = {
    "source_record_count": len(raw),
    "clean_record_count": len(clean),
    "date_min": min(d["date"] for d in clean),
    "date_max": max(d["date"] for d in clean),
    "raw_validation_findings": dict(sorted(errors.items())),
    "raw_missing_required_cells": sum(1 for row in raw for field in ["Date", *FIELDS] if not row.get(field, "").strip()),
    "raw_duplicate_date_hour_keys": len(raw) - len({(r["Date"], r["Hour"]) for r in raw}),
    "raw_functioning_day_counts": dict(Counter(r["Functioning Day"] for r in raw)),
    "observed_numeric_extrema": {
        "rented_bike_count": [min(d["rented_bike_count"] for d in clean), max(d["rented_bike_count"] for d in clean)],
        "temperature_c": [min(d["temperature_c"] for d in clean), max(d["temperature_c"] for d in clean)],
        "dew_point_c": [min(d["dew_point_c"] for d in clean), max(d["dew_point_c"] for d in clean)],
        "humidity_pct": [min(d["humidity_pct"] for d in clean), max(d["humidity_pct"] for d in clean)],
        "wind_speed_m_s": [min(d["wind_speed_m_s"] for d in clean), max(d["wind_speed_m_s"] for d in clean)],
        "visibility_10m_units": [min(d["visibility_10m_units"] for d in clean), max(d["visibility_10m_units"] for d in clean)],
        "solar_radiation_mj_m2": [min(d["solar_radiation_mj_m2"] for d in clean), max(d["solar_radiation_mj_m2"] for d in clean)],
        "rainfall_mm": [min(d["rainfall_mm"] for d in clean), max(d["rainfall_mm"] for d in clean)],
        "snowfall_cm": [min(d["snowfall_cm"] for d in clean), max(d["snowfall_cm"] for d in clean)],
    },
    "clean_validation": {
        "missing_fields": missing_fields,
        "duplicate_record_ids": len(ids) - len(set(ids)),
        "records_with_invalid_hour": sum(not 0 <= d["hour"] <= 23 for d in clean),
        "records_with_invalid_weekday": sum(not 0 <= d["weekday"] <= 6 for d in clean),
        "records_with_negative_rentals": sum(d["rented_bike_count"] < 0 for d in clean),
        "records_with_invalid_humidity": sum(not 0 <= d["humidity_pct"] <= 100 for d in clean),
        "records_with_negative_weather_measure": sum(d["rainfall_mm"] < 0 or d["snowfall_cm"] < 0 or d["wind_speed_m_s"] < 0 or d["solar_radiation_mj_m2"] < 0 for d in clean),
        "records_outside_plausible_weather_ranges": sum(not -50 <= d["temperature_c"] <= 60 or not -60 <= d["dew_point_c"] <= 50 or not 0 <= d["visibility_10m_units"] <= 2000 or d["wind_speed_m_s"] > 75 for d in clean),
        "invalid_categories": sum(d["season"] not in {"Winter", "Spring", "Summer", "Autumn"} or d["holiday"] not in {"Holiday", "No Holiday"} or d["functioning_day"] not in {"Yes", "No"} for d in clean),
    },
    "transformations": [
        "Renamed source headers to snake_case field names.",
        "Parsed Date from DD/MM/YYYY and stored ISO YYYY-MM-DD string.",
        "Converted numeric columns to integer or float types as listed in data_dictionary.csv.",
        "Derived weekday from the parsed date using Monday=0 through Sunday=6.",
        "Created record_id from date and hour to enforce the natural composite key.",
    ],
}
(CLEAN / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
print(json.dumps(audit, indent=2))
