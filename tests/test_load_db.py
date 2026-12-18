"""Tests for src/data/load_db.py with a small cleaned parquet file."""

import sqlite3

import pandas as pd
import pytest

from src.data.load_db import build_database, month_of, read_queries, run_queries


def cleaned_trips(n, month='2022-05'):
    """n trips with the columns and dtypes of the cleaned parquet files (task D3)."""
    pickup = pd.date_range(f'{month}-01 00:30', periods=n, freq='37min')
    return pd.DataFrame({
        'vendorid': [1, 2] * (n // 2) + [2] * (n % 2),
        'tpep_pickup_datetime': pickup,
        'tpep_dropoff_datetime': pickup + pd.Timedelta(minutes=12),
        'passenger_count': pd.array([1] * n, dtype='Int8'),
        'trip_distance': 2.0,
        'ratecodeid': pd.array([1] * n, dtype='Int8'),
        'store_and_fwd_flag': 'N',
        'pulocationid': [237, 161, 132] * (n // 3) + [237] * (n % 3),
        'dolocationid': 236,
        'payment_type': 1,
        'fare_amount': 10.0, 'extra': 0.5, 'mta_tax': 0.5, 'tip_amount': 2.0, 'tolls_amount': 0.0,
        'improvement_surcharge': 0.3, 'total_amount': 15.8, 'congestion_surcharge': 2.5, 'airport_fee': 0.0,
        'passenger_count_imputed': [False] * (n - 1) + [True],
    })


@pytest.fixture
def setup(tmp_path):
    zones = tmp_path / 'zones.csv'
    pd.DataFrame({'LocationID': [132, 161, 236, 237, 264], 'Borough': ['Queens', 'Manhattan', 'Manhattan', 'Manhattan', 'Unknown'],
                  'Zone': ['JFK Airport', 'Midtown Center', 'Upper East Side North', 'Upper East Side South', None],
                  'service_zone': ['Airports', 'Yellow Zone', 'Yellow Zone', 'Yellow Zone', None]}).to_csv(zones, index=False)
    may, june = tmp_path / 'yellow_tripdata_2022-05_clean.parquet', tmp_path / 'yellow_tripdata_2022-06_clean.parquet'
    cleaned_trips(100).to_parquet(may, index=False)
    cleaned_trips(40, '2022-06').to_parquet(june, index=False)
    return tmp_path / 'trips.db', zones, [may, june]


def test_month_of():
    assert month_of('yellow_tripdata_2022-05_clean.parquet') == '2022-05'


def test_build_loads_every_file_and_records_it(setup):
    db, zones, files = setup
    assert build_database(files, db, zones) == 140
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT COUNT(*) FROM trips').fetchone()[0] == 140
        assert conn.execute('SELECT COUNT(*) FROM zones').fetchone()[0] == 5
        assert conn.execute('SELECT source_month, rows FROM loads ORDER BY 1').fetchall() == [('2022-05', 100), ('2022-06', 40)]
        first = conn.execute('SELECT tpep_pickup_datetime, passenger_count_imputed FROM trips ORDER BY trip_id').fetchone()
        assert first == ('2022-05-01 00:30:00', 0)
        indexes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
        assert {'idx_trips_pickup', 'idx_trips_month', 'idx_trips_route'} <= indexes
    assert not db.with_name(db.name + '.tmp').exists()


def test_rebuild_starts_from_scratch(setup):
    db, zones, files = setup
    build_database(files, db, zones)
    build_database(files[:1], db, zones)               # second run replaces, never appends
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT COUNT(*) FROM trips').fetchone()[0] == 100


def test_failed_load_keeps_previous_database(setup, tmp_path):
    db, zones, files = setup
    build_database(files, db, zones)
    bad = tmp_path / 'yellow_tripdata_2022-07_clean.parquet'
    cleaned_trips(10, '2022-07').assign(pulocationid=999).to_parquet(bad, index=False)   # zone not in lookup
    with pytest.raises(sqlite3.IntegrityError):
        build_database(files + [bad], db, zones)
    with sqlite3.connect(db) as conn:
        assert conn.execute('SELECT COUNT(*) FROM trips').fetchone()[0] == 140
    assert not db.with_name(db.name + '.tmp').exists()


def test_rejects_a_file_that_is_not_cleaned(setup, tmp_path):
    db, zones, _ = setup
    raw = tmp_path / 'yellow_tripdata_2022-05.parquet'
    cleaned_trips(5).drop(columns='passenger_count_imputed').to_parquet(raw, index=False)
    with pytest.raises(ValueError, match='passenger_count_imputed'):
        build_database([raw], db, zones)


def test_no_files_gives_a_clear_error(setup):
    db, zones, _ = setup
    with pytest.raises(FileNotFoundError, match='cleaning step'):
        build_database([], db, zones)


def test_queries_run_on_the_built_database(setup):
    db, zones, files = setup
    build_database(files, db, zones)
    assert len(read_queries()) == 3
    results = run_queries(db)
    by_month = results['Rows and date range by month']
    assert by_month.trips.tolist() == [100, 40]
    top = results['Top 5 pickup zones']
    assert top.trips.sum() == 140 and top.zone.iloc[0] in {'Upper East Side South', 'Midtown Center', 'JFK Airport'}
