"""Build test cases and city statistics for the route demo."""
import json

import duckdb
import pandas as pd

from src.features.calendar_ny import CALENDAR
from src.models.history import DATA, OUTPUT, ROOT, ZONES


def city_stats():
    db = duckdb.connect(config={"threads": 5, "memory_limit": "5GB"})
    lookup = pd.read_csv(ROOT / "data/raw/taxi_zone_lookup.csv")
    db.register("lookup", lookup)
    db.execute(f"CREATE VIEW trips AS SELECT * FROM '{DATA.as_posix()}/*/*.parquet'")
    total, first, last, days = db.sql("""
        SELECT count(*), min(pickup)::DATE, max(pickup)::DATE, count(distinct pickup::DATE)
        FROM trips
    """).fetchone()
    if (str(first), str(last), days) != ("2023-01-01", "2024-12-31", 731):
        raise ValueError("Expected complete 2023 and 2024 splits")
    zones = db.sql("""
        SELECT pulocationid, count(*) trip_count, avg(fare_amount) mean_fare,
               median(fare_amount) median_fare, avg(duration_min) mean_duration_min,
               median(duration_min) median_duration_min
        FROM trips GROUP BY 1 HAVING count(*) >= 30 ORDER BY 1
    """).df().set_index("pulocationid")
    boroughs = db.sql("""
        SELECT Borough, avg(fare_amount) fare, avg(duration_min) AS minutes,
               median(fare_amount) median_fare, median(duration_min) median_minutes,
               count(*) AS count
        FROM trips JOIN lookup ON pulocationid=LocationID GROUP BY 1 ORDER BY 1
    """).df().set_index("Borough")
    hourly = db.sql("""
        SELECT weekday >= 5 AS weekend, hour, avg(fare_amount), avg(duration_min)
        FROM trips GROUP BY 1,2 ORDER BY 1,2
    """).df().set_index(["weekend", "hour"])
    assert boroughs["count"].sum() == total and len(hourly) == 48
    return dict(period="2023–2024", total=total, zones=zones.round(2).to_dict("index"),
                boroughs=boroughs.round(2).to_dict("index"),
                hours=[hourly.loc[w].round(2).values.tolist() for w in (False, True)])


def examples():
    lookup = pd.read_csv(ROOT / "data/raw/taxi_zone_lookup.csv", index_col="LocationID")
    centroids = pd.read_csv(ROOT / "data/processed/zone_centroids.csv", index_col="locationid")
    manhattan = tuple(lookup.index[lookup.Borough == "Manhattan"].tolist())
    db = duckdb.connect(config={"threads": 4, "memory_limit": "3GB"})
    db.execute(f"""
        CREATE TEMP TABLE eligible AS
        SELECT f.*, d.duration_min, d.estimate AS pred_min,
               abs(f.estimate-f.fare_amount) fe, abs(d.estimate-d.duration_min) de
        FROM '{OUTPUT.as_posix()}/fare_amount_2024-*.parquet' f
        JOIN '{OUTPUT.as_posix()}/duration_min_2024-*.parquet' d
        USING (pickup, test_row, pulocationid, dolocationid, distance_km, is_holiday)
        WHERE pickup >= DATE '2024-10-01' AND pickup < DATE '2025-01-01'
          AND (distance_km <= 3 OR distance_km >= 15)
          AND pulocationid <> dolocationid
          AND pulocationid NOT IN (1,103,104,105) AND dolocationid NOT IN (1,103,104,105)
          AND NOT (pulocationid=132 AND dolocationid IN {manhattan})
          AND NOT (dolocationid=132 AND pulocationid IN {manhattan})
    """)
    cases = []
    for condition in ("distance_km <= 3", "distance_km >= 15"):
        group = db.sql(f"""
            SELECT *, fe/fare_amount + de/duration_min best,
                   abs(fe/avg(fe) OVER ()-1) + abs(de/avg(de) OVER ()-1) typical
            FROM eligible WHERE {condition}
        """).df()
        selected = []
        for kind in ("best", "typical"):
            for festive, count in ((1, 1), (0, 4)):
                rows = (group[group.is_holiday == festive].sort_values([kind, "pickup", "test_row"])
                        .drop_duplicates(ZONES).head(count))
                if len(rows) != count:
                    raise ValueError("Insufficient distinct test routes")
                selected.append(rows.assign(kind=kind))
                used = pd.MultiIndex.from_frame(rows[ZONES])
                group = group[~pd.MultiIndex.from_frame(group[ZONES]).isin(used)]
        for t in pd.concat(selected).sort_values("distance_km").itertuples():
            ids = [t.pulocationid, t.dolocationid]
            cases.append(dict(kind=t.kind, ids=ids, split="test", test_row=t.test_row,
                              pickup=t.pickup.isoformat(), holiday=CALENDAR.get(t.pickup.date().isoformat()),
                              points=centroids.loc[ids, ["latitude", "longitude"]].values.tolist(),
                              date=t.pickup.strftime("%b %d, %Y · %H:%M"), km=round(t.distance_km, 2),
                              fare=[t.fare_amount, t.estimate], minutes=[t.duration_min, t.pred_min]))
    return cases


if __name__ == "__main__":
    path = ROOT / "app/map/gallery.json"
    data = city_stats()
    data["cases"] = examples()
    path.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
