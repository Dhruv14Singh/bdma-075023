// Assignment 2 queries for the UCI Seoul Bike Sharing Demand hourly dataset.
// Run after importing data/clean/hourly_rentals.json into hourly_rentals.

print("Q00 - Reconcile collection size and show high-demand sample records");
printjson({ total_records: db.hourly_rentals.countDocuments(),
  functioning_hours: db.hourly_rentals.countDocuments({ functioning_day: "Yes" }),
  non_functioning_hours: db.hourly_rentals.countDocuments({ functioning_day: "No" }) });
db.hourly_rentals.find(
  { functioning_day: "Yes", rented_bike_count: { $gte: 2500 } },
  { _id: 0, date: 1, hour: 1, weekday: 1, season: 1, rented_bike_count: 1 }
).sort({ rented_bike_count: -1, date: 1 }).limit(5).forEach(printjson);

print("Q01 - Business problem 1: rank operating weekday-hour slots for availability planning");
db.hourly_rentals.aggregate([
  { $match: { functioning_day: "Yes" } },
  { $set: { weekday_name: { $arrayElemAt: [["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], "$weekday"] } } },
  { $group: { _id: { weekday: "$weekday_name", hour: "$hour" },
    total_bikes: { $sum: "$rented_bike_count" },
    eligible_hours: { $sum: 1 },
    mean_bikes_per_hour: { $avg: "$rented_bike_count" } } },
  { $match: { eligible_hours: { $gte: 30 } } },
  { $sort: { mean_bikes_per_hour: -1, "_id.weekday": 1, "_id.hour": 1 } },
  { $limit: 10 },
  { $project: { _id: 0, weekday: "$_id.weekday", hour: "$_id.hour", total_bikes: 1, eligible_hours: 1, mean_bikes_per_hour: { $round: ["$mean_bikes_per_hour", 1] } } }
]).forEach(printjson);

print("Q02 - Business problem 2: compare precipitation and dry-hour demand by season");
db.hourly_rentals.aggregate([
  { $match: { functioning_day: "Yes" } },
  { $set: { weather_exposure: { $cond: [
    { $or: [{ $gt: ["$rainfall_mm", 0] }, { $gt: ["$snowfall_cm", 0] }] },
    "precipitation", "dry"
  ] } } },
  { $group: { _id: { season: "$season", weather_exposure: "$weather_exposure" },
    total_bikes: { $sum: "$rented_bike_count" },
    eligible_hours: { $sum: 1 },
    mean_bikes_per_hour: { $avg: "$rented_bike_count" } } },
  { $sort: { "_id.season": 1, "_id.weather_exposure": 1 } },
  { $project: { _id: 0, season: "$_id.season", weather_exposure: "$_id.weather_exposure", total_bikes: 1, eligible_hours: 1, mean_bikes_per_hour: { $round: ["$mean_bikes_per_hour", 1] } } }
]).forEach(printjson);

print("Q03 - Reconcile total rentals across functioning hours");
db.hourly_rentals.aggregate([
  { $match: { functioning_day: "Yes" } },
  { $group: { _id: null, functioning_hours: { $sum: 1 }, total_bikes: { $sum: "$rented_bike_count" } } },
  { $project: { _id: 0, functioning_hours: 1, total_bikes: 1 } }
]).forEach(printjson);

print("Q04 - Validation: unique keys, counts and categories");
printjson({
  record_count: db.hourly_rentals.countDocuments(),
  distinct_record_ids: db.hourly_rentals.distinct("record_id").length,
  functioning_day_values: db.hourly_rentals.distinct("functioning_day"),
  season_values: db.hourly_rentals.distinct("season"),
  missing_record_ids: db.hourly_rentals.countDocuments({ record_id: { $exists: false } }),
  missing_rental_counts: db.hourly_rentals.countDocuments({ rented_bike_count: { $exists: false } })
});
