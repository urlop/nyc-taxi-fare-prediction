-- SQLite schema for the cleaned NYC TLC yellow taxi trips (task D7).
-- Column names match the cleaned parquet files written by the cleaning step (task D3).
-- Datetimes are stored as ISO text ('YYYY-MM-DD HH:MM:SS'), so SQLite date functions work on them.

CREATE TABLE zones (
    location_id   INTEGER PRIMARY KEY,
    borough       TEXT,
    zone          TEXT,
    service_zone  TEXT
);

CREATE TABLE trips (
    trip_id                  INTEGER PRIMARY KEY,
    source_month             TEXT    NOT NULL,                  -- 'YYYY-MM' of the source file
    vendorid                 INTEGER NOT NULL CHECK (vendorid IN (1, 2)),
    tpep_pickup_datetime     TEXT    NOT NULL,
    tpep_dropoff_datetime    TEXT    NOT NULL,
    passenger_count          INTEGER NOT NULL CHECK (passenger_count BETWEEN 1 AND 6),
    passenger_count_imputed  INTEGER NOT NULL CHECK (passenger_count_imputed IN (0, 1)),
    trip_distance            REAL    NOT NULL CHECK (trip_distance > 0),
    ratecodeid               INTEGER NOT NULL,
    store_and_fwd_flag       TEXT    NOT NULL CHECK (store_and_fwd_flag IN ('Y', 'N')),
    pulocationid             INTEGER NOT NULL REFERENCES zones (location_id),
    dolocationid             INTEGER NOT NULL REFERENCES zones (location_id),
    payment_type             INTEGER NOT NULL,
    fare_amount              REAL    NOT NULL,
    extra                    REAL    NOT NULL,
    mta_tax                  REAL    NOT NULL,
    tip_amount               REAL    NOT NULL,
    tolls_amount             REAL    NOT NULL,
    improvement_surcharge    REAL    NOT NULL,
    total_amount             REAL    NOT NULL,
    congestion_surcharge     REAL    NOT NULL,
    airport_fee              REAL    NOT NULL,
    CHECK (tpep_dropoff_datetime > tpep_pickup_datetime)
);

-- One row per loaded file: lets anyone check that the database matches the parquet files.
CREATE TABLE loads (
    source_file  TEXT PRIMARY KEY,
    source_month TEXT    NOT NULL,
    rows         INTEGER NOT NULL,
    loaded_at    TEXT    NOT NULL
);

-- @after-load: indexes are created after the bulk insert, which is much faster than keeping them updated.
CREATE INDEX idx_trips_pickup ON trips (tpep_pickup_datetime);
CREATE INDEX idx_trips_month ON trips (source_month);
CREATE INDEX idx_trips_route ON trips (pulocationid, dolocationid);
