// The date-hour composite is the natural key for one hourly observation.
db.hourly_rentals.createIndex({ record_id: 1 }, { unique: true });
db.hourly_rentals.createIndex({ functioning_day: 1, weekday: 1, hour: 1 });
db.hourly_rentals.createIndex({ functioning_day: 1, season: 1, rainfall_mm: 1, snowfall_cm: 1 });
