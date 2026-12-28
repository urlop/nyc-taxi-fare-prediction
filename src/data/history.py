"""Build monthly V3 inputs and run pre-training checks for 2023–24."""
import duckdb
import pandas as pd

from src.data.download_history import ROOT, MONTHS
from src.features.calendar_ny import CALENDAR

DATA = ROOT / "data/processed/history"
CUTOFF = "2024-10-01"


def prepare(db, month):
    split = "train" if month < CUTOFF[:7] else "test"
    out = DATA / split / f"{month}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = ROOT / f"data/raw/yellow_tripdata_{month}.parquet"
    db.execute(f"CREATE OR REPLACE VIEW raw AS SELECT * FROM read_parquet('{raw.as_posix()}')")
    n = db.sql("SELECT count(*) FROM raw").fetchone()[0]
    # Same charge key as clean.py. Keep one positive charge and remove full reversals.
    db.execute(f"""
    COPY (
      WITH ranked AS (
        SELECT VendorID, tpep_pickup_datetime pickup, tpep_dropoff_datetime arrival,
          PULocationID::SMALLINT pu, DOLocationID::SMALLINT dest, trip_distance,
          fare_amount, total_amount, passenger_count, RatecodeID,
          date_diff('second',pickup,arrival)/60.0 ride_min,
          sum(total_amount) OVER w net, min(total_amount) OVER w lowest,
          row_number() OVER (w ORDER BY total_amount DESC, fare_amount DESC) rn
        FROM raw
        WINDOW w AS (PARTITION BY VendorID,tpep_pickup_datetime,tpep_dropoff_datetime,
                     PULocationID,DOLocationID,trip_distance)
      ), valid AS (
        SELECT *, coalesce(RatecodeID, IF((pu=132 OR dest=132) AND fare_amount=70,2,1)) rc
        FROM ranked
        WHERE rn=1 AND total_amount>=0 AND (lowest>=0 OR abs(net)>=0.01)
          AND pickup >= DATE '{month}-01' AND pickup < DATE '{month}-01' + INTERVAL 1 MONTH
          AND (pickup>=DATE '{CUTOFF}' OR arrival<DATE '{CUTOFF}')
          AND fare_amount BETWEEN 2.5 AND 500 AND trip_distance>0 AND trip_distance<=100
          AND coalesce(passenger_count,1)<=6 AND ride_min BETWEEN 1 AND 180
          AND trip_distance*60<=80*ride_min AND pu BETWEEN 1 AND 263 AND dest BETWEEN 1 AND 263
          AND VendorID IN (1,2) AND rc IN (1,2,3,4,5)
          AND (rc<>2 OR pu=132 OR dest=132)
          AND (rc<>1 OR trip_distance<0.3 OR fare_amount/trip_distance BETWEEN 2 AND 30)
      )
      SELECT pickup,arrival,pu pulocationid,dest dolocationid,trip_distance*1.609344 distance_km,
        hour(pickup)::UTINYINT AS hour,(isodow(pickup)-1)::UTINYINT AS weekday,
        (h.day IS NOT NULL)::UTINYINT is_holiday,rc::UTINYINT ratecodeid,
        fare_amount,ride_min duration_min,RatecodeID IS NULL imputed
      FROM valid LEFT JOIN holidays h ON pickup::DATE=h.day
      ORDER BY pickup,pu,dest,arrival,distance_km,fare_amount
    ) TO '{out.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    stats = db.sql(f"""SELECT count(*) kept, countif(ratecodeid=1) standard, sum(is_holiday) festive,
      countif(imputed) imputed, count(distinct pickup::DATE) AS days,
      avg(fare_amount) filter(ratecodeid=1) fare, avg(duration_min) ride_min, avg(distance_km) km,
      countif(pickup is null or duration_min is null or distance_km is null or fare_amount is null) missing
      FROM '{out.as_posix()}'""").df().iloc[0].to_dict()
    assert stats["days"] == pd.Period(month).days_in_month and not stats["missing"]
    print(month, n, int(stats["kept"]), flush=True)
    return dict(month=month, split=split, raw=n, **stats)


def summarize():
    db = duckdb.connect(config={"threads": 5, "memory_limit": "5GB"})
    db.execute(f"CREATE VIEW trips AS SELECT * FROM read_parquet('{DATA.as_posix()}/*/*.parquet')")
    db.sql(f"""SELECT if(pickup<DATE '{CUTOFF}', 'train','test') split, is_holiday,
      count(*) trips, count(distinct pickup::DATE) AS days, min(pickup) first_pickup, max(pickup) last_pickup,
      max(arrival) last_arrival, countif(ratecodeid=1) fares,
      avg(fare_amount) filter(ratecodeid=1) mean_fare, median(fare_amount) filter(ratecodeid=1) median_fare,
      avg(duration_min) mean_duration, median(duration_min) median_duration, avg(distance_km) km
      FROM trips GROUP BY ALL ORDER BY 1,2""").df().to_csv(DATA / "summary.csv", index=False)
    db.sql("""SELECT pickup::date AS day,count(*) trips, countif(ratecodeid=1) fares,
              avg(fare_amount) filter(ratecodeid=1) fare, avg(duration_min) ride_min,
              avg(distance_km) km FROM trips WHERE is_holiday=1 GROUP BY 1 ORDER BY 1"""
           ).df().to_csv(DATA / "holidays.csv", index=False)
    db.sql("""SELECT ratecodeid,count(*) trips,median(fare_amount) median_fare,
              countif(imputed) imputed FROM trips GROUP BY 1 ORDER BY 1"""
           ).df().to_csv(DATA / "rates.csv", index=False)
    db.sql(f"""SELECT pulocationid, dolocationid, median(fare_amount) ref_fare
               FROM trips WHERE ratecodeid=1 AND pickup < DATE '{CUTOFF}'
               GROUP BY 1,2 HAVING count(*)>=5""").to_parquet(str(DATA / "reference.parquet"))


def main():
    db = duckdb.connect(config={"threads": 6, "memory_limit": "6GB"})
    db.register("holidays", pd.DataFrame({"day": pd.to_datetime(list(CALENDAR))}))
    rows = [prepare(db,m) for m in MONTHS]
    pd.DataFrame(rows).to_csv(DATA / "monthly.csv", index=False)
    db.close()
    summarize()


if __name__ == "__main__":
    main()
