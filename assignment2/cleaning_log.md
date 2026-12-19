# Dataset checks and preparation log

The source file is UCI's Seoul Bike Sharing Demand `SeoulBikeData.csv`. UCI describes the dataset as hourly public-bike rental counts with weather and holiday information and reports 8,760 instances with no missing values. The source CSV contains 8,760 observations from 2017-12-01 to 2018-11-30. See the README for attribution and licence.

| Check | Raw/source finding | Action | Before → after |
|---|---|---|---:|
| Source row count and coverage | 8,760 rows spanning 365 calendar days; each day has 24 hourly records | Keep all rows; normalized date-hour key is created | 8,760 → 8,760 |
| Missing required fields | No missing values in the source columns | Record no issue | 0 missing required cells |
| Duplicate date-hour keys | None | Keep all distinct hourly records | 0 duplicate keys |
| Type consistency | Numeric source columns parse consistently; date strings use `DD/MM/YYYY`; categorical values are consistent | Convert each numeric column to integer/float, parse date, rename fields | 0 type parse failures |
| Date validity | All dates parse and fall within stated source period | Convert to ISO `YYYY-MM-DD` string | 8,760 valid dates |
| Count and range validity | Rental counts are 0–3,556; temperature −17.8–39.4°C; dew point −30.6–27.2°C; humidity 0–98%; wind 0–7.4 m/s; visibility 27–2,000 (10 m units); solar radiation 0–3.52 MJ/m²; rainfall 0–35 mm; snowfall 0–8.8 cm. Values are within broad documented/physical plausibility bounds | Keep the observed extremes; do not discard high-demand or heavy-weather observations solely for being large | 0 range violations |
| Categories and spelling | Season, holiday and operating-day fields use the documented categories | Keep source labels unchanged | 0 invalid categories |
| Cross-field/coverage check | 365 × 24 = 8,760 expected date-hour keys; all are present once | Compare composite keys across the full interval | 0 missing or duplicate keys |
| Functioning status | 8,465 rows marked `Yes`; 295 marked `No` | Retain all 8,760 source rows; exclude `No` hours only from business-demand comparisons | 8,760 retained |

No records needed removal or value imputation. Preparation changes are reproducible in `scripts/prepare_data.py`: rename columns, parse dates and numeric types, derive weekday (Monday=0), create a unique date-hour `record_id`, run validation checks, and write MongoDB-ready JSON. Null/missing values are not invented. The complete check output is stored in `data/clean/audit.json`.

## Scope limits

The data is from one Seoul bike-sharing system for one year. It has no station-level origin/destination or fleet inventory, so it cannot identify where in the city bikes should be moved or predict exact stockouts. Its hourly observations also do not establish that weather causes changes in demand.
