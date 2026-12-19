# Two Business Problems, Analysed With Queries

**Student:** Dhruv Singh  
**Roll number:** 075023  
**Course:** Big Data Management & Analytics (BDMA)  
**Assignment:** 2 — Two Business Problems, Analysed With Queries

## 1. Dataset source and scope

This assignment uses the UCI Machine Learning Repository's [**Seoul Bike Sharing Demand** dataset](https://archive.ics.uci.edu/dataset/560/seoul%2Bbike%2Bsharing%2Bdemand), not the synthetic library-loans data from Assignment 1. The public file contains 8,760 hourly observations for the Seoul bike-sharing system, covering **1 December 2017 through 30 November 2018**. Each source row represents one hour and includes rented bike count, weather measures, season, holiday status, and whether the system was functioning.

UCI reports no missing values and licenses the dataset under **Creative Commons Attribution 4.0 International (CC BY 4.0)**. Attribution: Sathishkumar Veerappampalayam Easwaramoorthy, “Seoul Bike Sharing Demand,” UCI Machine Learning Repository (2020), DOI [10.24432/C5F62R](https://doi.org/10.24432/C5F62R). The source CSV is included unchanged in `data/raw/SeoulBikeData.csv`. This submission renames columns, parses dates and numeric fields, derives weekday, and adds a composite record key; it does not redistribute confidential data.

## 2. Data preparation and MongoDB model

One MongoDB document represents one date-hour observation. The prepared JSON is in `data/clean/hourly_rentals.json`; the field definitions, types, units and allowed values are in [`data_dictionary.csv`](data_dictionary.csv). `record_id` combines ISO date and hour, such as `2017-12-01_00`, and uniquely identifies the natural date-hour key. A single `hourly_rentals` collection fits the data because every observation contains its weather, calendar context and rental count; no separate entity join is needed for these two questions.

Recreate the cleaned dataset and machine-readable audit, then recompute the reference result summaries, with:

```sh
python3 scripts/prepare_data.py
python3 scripts/reference_results.py
```

This uses only the Python standard library. The raw CSV is retained byte-for-byte as downloaded. See [`cleaning_log.md`](cleaning_log.md) for the checks, outcomes and cleaning decisions. All 8,760 rows pass validation; no row is removed. `Functioning Day = No` is retained in the dataset and excluded from demand comparisons because those hours do not represent operating service.

To import and run the analyses in a local MongoDB instance, follow [`scripts/load_data.md`](scripts/load_data.md). Query pipelines are in [`scripts/queries.js`](scripts/queries.js); indexes are in [`scripts/indexes.js`](scripts/indexes.js). No credentials or connection strings are included.

## 3. Business problem 1 — Which weekday-hour slots need the strongest availability and staffing coverage?

- **Stakeholder:** Seoul bike-share operations manager.
- **Decision:** Set crew coverage and bike availability planning around the busiest operating periods.
- **Population and period:** Rows with `functioning_day = "Yes"`, across 1 December 2017–30 November 2018. The 295 non-functioning hours are excluded from demand averages, since zero/low rental counts during a non-operating day would misstate active demand.
- **Metric:** Mean bikes rented per eligible hour for each weekday and hour, `sum(rented_bike_count) / eligible_hours`. The pipeline also returns the total bikes and denominator for every ranked slot.
- **Fields:** `functioning_day`, derived `weekday`, `hour`, and `rented_bike_count`.
- **Threshold:** A slot must have at least 30 eligible observations before it is ranked. Each weekday-hour slot has 48–52 observations here; the 30-hour floor prevents a thinly observed slot from ranking above a well-covered slot.

**Query stages:** Match functioning records; derive a weekday label; group by weekday and hour; sum rides, count eligible hourly rows, and calculate average rides/hour; apply the 30-row floor; sort by mean descending and return the top ten. The denominator is the number of operating-hour records for that exact weekday/hour group, not the number of calendar days in the full year.

**Reference output from the cleaned records:**

| Rank | Weekday | Hour | Total rentals | Eligible hours | Mean rentals/hour |
|---:|---|---:|---:|---:|---:|
| 1 | Friday | 18 | 93,675 | 51 | 1,836.8 |
| 2 | Wednesday | 18 | 86,741 | 50 | 1,734.8 |
| 3 | Monday | 18 | 88,140 | 52 | 1,695.0 |
| 4 | Tuesday | 18 | 80,722 | 48 | 1,681.7 |
| 5 | Thursday | 18 | 83,459 | 50 | 1,669.2 |
| 6 | Tuesday | 8 | 66,368 | 48 | 1,382.7 |
| 7 | Friday | 19 | 70,302 | 51 | 1,378.5 |
| 8 | Friday | 8 | 68,236 | 51 | 1,338.0 |
| 9 | Wednesday | 19 | 66,462 | 50 | 1,329.2 |
| 10 | Wednesday | 8 | 65,003 | 50 | 1,300.1 |

**Finding and recommendation:** Every weekday's highest-ranked slot is 18:00, and Friday 18:00 has the highest mean at about 1,837 rentals/hour. Plan the strongest evening crew and bike-availability checks for weekday 18:00 peaks, with extra attention to Friday. The 08:00 slots are also among the top-ranked periods, so morning coverage should remain in the schedule.

## 4. Business problem 2 — How does hourly rental volume differ between dry and precipitation hours?

- **Stakeholder:** Operations manager responsible for service reliability and weather contingency planning.
- **Decision:** Decide whether rainy/snowy operating hours warrant a contingency staffing and fleet-availability plan, and how to tailor it by season.
- **Population and period:** Functioning hours across the same 2017-12-01 to 2018-11-30 period.
- **Metric:** Mean rentals per functioning hour for each season and weather group. `precipitation` means `rainfall_mm > 0` **or** `snowfall_cm > 0`; `dry` means both are zero. For each group, numerator is total rentals and denominator is eligible functioning-hour records. Counts are shown alongside rates; no rate ranking is made, so no minimum-volume ranking threshold is applied.
- **Fields:** `functioning_day`, `season`, `rainfall_mm`, `snowfall_cm`, and `rented_bike_count`.

**Query stages:** Filter to functioning hours; derive a mutually exclusive dry/precipitation label from rainfall and snowfall; group by season and label; sum bikes, count eligible hours, calculate average bikes/hour, then sort by season and exposure. The season grouping helps describe seasonal differences, though it does not control for hour-of-day, weekday, holiday, or other factors.

**Reference output from the cleaned records:**

| Season | Weather group | Total rentals | Eligible hours | Mean rentals/hour |
|---|---|---:|---:|---:|
| Autumn | Dry | 1,755,476 | 1,801 | 974.7 |
| Autumn | Precipitation | 34,526 | 136 | 253.9 |
| Spring | Dry | 1,594,373 | 1,969 | 809.7 |
| Spring | Precipitation | 17,536 | 191 | 91.8 |
| Summer | Dry | 2,232,429 | 2,011 | 1,110.1 |
| Summer | Precipitation | 50,805 | 197 | 257.9 |
| Winter | Dry | 424,399 | 1,753 | 242.1 |
| Winter | Precipitation | 62,770 | 407 | 154.2 |

Across all functioning hours, the dry group has 6,006,677 rentals across 7,534 hours (797.3/hour); the precipitation group has 165,637 rentals across 931 hours (177.9/hour). The precipitation-group mean is 77.7% lower overall. The within-season difference ranges from 36.3% lower in winter to 88.7% lower in spring.

**Finding and recommendation:** Observed rental volume is lower in precipitation hours in every season, with the size of the difference varying by season. Use forecasts as a prompt to review staffing and operational readiness, and retain enough coverage for safe, reliable service. Treat the size of any staffing change as a pilot to evaluate against future local data; do not assume that rainfall or snowfall caused the observed difference.

## 5. Reconciliation, output status, and limitations

UCI lists 8,760 instances; the downloaded CSV contains 8,760 data rows. The preparation audit confirms 8,760 distinct date-hour keys, 8,465 functioning-hour rows, and 295 non-functioning-hour rows. Q03 reconciles the weather-group numerators and denominators to 6,172,314 rentals across 8,465 functioning-hour rows; Q00 confirms 8,760 total rows. Query Q00 returns five top individual functioning-hour observations: 2018-06-19 18:00 (3,556 rentals), 2018-06-21 18:00 (3,418), 2018-06-12 18:00 (3,404), 2018-06-20 18:00 (3,384), and 2018-06-04 18:00 (3,380). The business-query outcome tables above were captured by running `scripts/queries.js` in MongoDB after importing the normalized records. Full console output is in [`data/clean/mongosh_results.txt`](data/clean/mongosh_results.txt). The same independent reference calculations are also written to `data/clean/reference_results.json` by `scripts/reference_results.py`. The temporary review database was removed after capturing the MongoDB output; the import and query steps are documented for reproduction.

The data covers one city and one year. It has no station-level counts, bike availability inventory, trips, origins/destinations, or waiting times; it cannot say where bikes should be rebalanced or establish whether unmet demand occurred. The weather comparison is observational, and weather exposure may be associated with different seasons, hours, weekdays, holidays, or operating patterns. It supports a cautious contingency-planning question, not a causal claim. This analysis describes the historical dataset and should not be treated as a current Seoul demand forecast.

## 6. AI assistance disclosure

AI assistance was used to plan the business questions, prepare the dataset conversion and MongoDB pipelines, calculate reference summaries from the included dataset, and draft this report. The student should run the MongoDB commands locally, inspect the query output, and be ready to explain the definitions, pipeline stages, denominators and limitations.
