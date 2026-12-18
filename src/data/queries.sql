-- Test queries for the trips database (task D7). Each query starts with a "-- name:" line.
-- Run them all with:  python -m src.data.load_db --queries-only

-- name: Rows and date range by month
SELECT source_month,
       COUNT(*)                   AS trips,
       MIN(tpep_pickup_datetime)  AS first_pickup,
       MAX(tpep_pickup_datetime)  AS last_pickup,
       ROUND(SUM(total_amount))   AS revenue_usd
FROM trips
GROUP BY source_month
ORDER BY source_month;

-- name: Average trips and revenue per day by hour, weekdays vs weekends (Sat-Sun)
SELECT CASE WHEN strftime('%w', tpep_pickup_datetime) IN ('0', '6') THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       CAST(strftime('%H', tpep_pickup_datetime) AS INTEGER)                                          AS hour,
       ROUND(1.0 * COUNT(*) / COUNT(DISTINCT date(tpep_pickup_datetime)))                             AS trips_per_day,
       ROUND(SUM(total_amount) / COUNT(DISTINCT date(tpep_pickup_datetime)))                          AS revenue_per_day
FROM trips
GROUP BY day_type, hour
ORDER BY day_type, hour;

-- name: Top 5 pickup zones
SELECT z.zone,
       z.borough,
       COUNT(*)                        AS trips,
       ROUND(AVG(t.fare_amount), 2)    AS avg_fare,
       ROUND(AVG(t.trip_distance), 2)  AS avg_miles
FROM trips AS t
JOIN zones AS z ON z.location_id = t.pulocationid
GROUP BY z.location_id
ORDER BY trips DESC
LIMIT 5;
