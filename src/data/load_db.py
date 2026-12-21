"""Load the cleaned trips into a SQLite database (task D7).

Builds the database **from scratch** on every run: the schema (``schema.sql``) is created in a temporary
file, the zones and the cleaned monthly parquet files (output of the cleaning step, task D3) are loaded,
the row counts are checked against the parquet files, and only then the temporary file replaces the
database. A failed load never leaves a half-built database behind.

Usage (from the repo root)::

    python -m src.data.load_db                      # every data/processed/yellow_tripdata_*_clean.parquet
    python -m src.data.load_db data/processed/yellow_tripdata_2022-05_clean.parquet
    python -m src.data.load_db --queries-only       # only run the test queries (queries.sql)
"""

from __future__ import annotations

import argparse
import logging
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

log = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
SCHEMA_SQL = HERE / 'schema.sql'
QUERIES_SQL = HERE / 'queries.sql'
DEFAULT_DB = Path('data/processed/nyc_taxi.db')
DEFAULT_ZONES = Path('data/raw/taxi_zone_lookup.csv')
DEFAULT_PATTERN = 'data/processed/yellow_tripdata_*_clean.parquet'
AFTER_LOAD = '-- @after-load'

TRIP_COLUMNS = ['vendorid', 'tpep_pickup_datetime', 'tpep_dropoff_datetime', 'passenger_count',
                'passenger_count_imputed', 'trip_distance', 'ratecodeid', 'store_and_fwd_flag',
                'pulocationid', 'dolocationid', 'payment_type', 'fare_amount', 'extra', 'mta_tax',
                'tip_amount', 'tolls_amount', 'improvement_surcharge', 'total_amount',
                'congestion_surcharge', 'airport_fee']
DATETIME_COLUMNS = ['tpep_pickup_datetime', 'tpep_dropoff_datetime']


def month_of(path: str | Path) -> str:
    """``'YYYY-MM'`` from a file name such as ``yellow_tripdata_2022-05_clean.parquet``."""
    m = re.search(r'(\d{4})-(\d{2})', Path(path).name)
    if not m:
        raise ValueError(f'Cannot infer the month from {Path(path).name}')
    return f'{m.group(1)}-{m.group(2)}'


def split_schema(sql: str) -> tuple[str, str]:
    """Split ``schema.sql`` into the table definitions and the statements to run after the load."""
    tables, _, after = sql.partition(AFTER_LOAD)
    return tables, after.partition('\n')[2]   # drop the rest of the marker's comment line


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def load_zones(conn: sqlite3.Connection, zones_csv: str | Path) -> int:
    zones = pd.read_csv(zones_csv)
    rows = [(int(r.LocationID), *(None if pd.isna(v) else v for v in (r.Borough, r.Zone, r.service_zone)))
            for r in zones.itertuples(index=False)]
    conn.executemany('INSERT INTO zones (location_id, borough, zone, service_zone) VALUES (?, ?, ?, ?)', rows)
    return len(rows)


def load_trips(conn: sqlite3.Connection, parquet_path: str | Path, batch_size: int = 250_000) -> int:
    """Insert one cleaned parquet file into ``trips`` in batches. Returns the number of rows inserted."""
    parquet_path = Path(parquet_path)
    month = month_of(parquet_path)
    pf = pq.ParquetFile(parquet_path)
    missing = set(TRIP_COLUMNS) - set(pf.schema_arrow.names)
    if missing:
        raise ValueError(f'{parquet_path.name} is missing columns {sorted(missing)}: is it a cleaned file?')

    sql = (f'INSERT INTO trips (source_month, {", ".join(TRIP_COLUMNS)}) '
           f'VALUES ({", ".join("?" * (len(TRIP_COLUMNS) + 1))})')
    inserted = 0
    for batch in pf.iter_batches(batch_size=batch_size, columns=TRIP_COLUMNS):
        df = batch.to_pandas()
        for c in DATETIME_COLUMNS:
            df[c] = df[c].dt.strftime('%Y-%m-%d %H:%M:%S')
        df['passenger_count_imputed'] = df.passenger_count_imputed.astype(int)
        # Series.tolist() returns plain Python values, which is what sqlite3 accepts
        columns = [[month] * len(df)] + [df[c].astype(object).where(df[c].notna(), None).tolist() for c in TRIP_COLUMNS]
        conn.executemany(sql, zip(*columns))
        inserted += len(df)

    expected = pf.metadata.num_rows
    if inserted != expected:
        raise RuntimeError(f'{parquet_path.name}: inserted {inserted:,} rows but the file has {expected:,}')
    conn.execute('INSERT INTO loads VALUES (?, ?, ?, ?)',
                 (parquet_path.name, month, inserted, datetime.now(timezone.utc).isoformat(timespec='seconds')))
    return inserted


def build_database(parquet_files: list[str | Path], db_path: str | Path = DEFAULT_DB,
                   zones_csv: str | Path = DEFAULT_ZONES) -> int:
    """Create the database from scratch and load every file. Returns the total number of trips."""
    if not parquet_files:
        raise FileNotFoundError(f'No cleaned parquet files found. Run the cleaning step first '
                                f'(python -m src.data.clean data/raw/<file>.parquet).')
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = db_path.with_name(db_path.name + '.tmp')
    tmp.unlink(missing_ok=True)
    tables_sql, after_load_sql = split_schema(SCHEMA_SQL.read_text(encoding='utf-8'))

    conn = connect(tmp)
    try:
        conn.execute('PRAGMA journal_mode = OFF')   # temporary file: no need for crash recovery while loading
        conn.execute('PRAGMA synchronous = OFF')
        conn.executescript(tables_sql)
        with conn:
            log.info('zones: %s rows', load_zones(conn, zones_csv))
        total = 0
        for f in sorted(map(Path, parquet_files)):
            start = time.perf_counter()
            with conn:                                # one transaction per file
                n = load_trips(conn, f)
            total += n
            log.info('%s: %s rows (%.0f s)', Path(f).name, f'{n:,}', time.perf_counter() - start)
        log.info('creating indexes ...')
        conn.executescript(after_load_sql)
        conn.execute('ANALYZE')
        in_db = conn.execute('SELECT COUNT(*) FROM trips').fetchone()[0]
        if in_db != total:
            raise RuntimeError(f'trips table has {in_db:,} rows, expected {total:,}')
    except BaseException:
        conn.close()
        tmp.unlink(missing_ok=True)
        raise
    conn.close()
    tmp.replace(db_path)
    log.info('Database ready: %s (%s trips, %.0f MB)', db_path, f'{total:,}', db_path.stat().st_size / 1e6)
    return total


def read_queries(path: str | Path = QUERIES_SQL) -> dict[str, str]:
    """Named queries from ``queries.sql``: each one starts with a ``-- name: <title>`` line."""
    queries = {}
    for block in re.split(r'^-- name:', Path(path).read_text(encoding='utf-8'), flags=re.M)[1:]:
        title, _, body = block.partition('\n')
        queries[title.strip()] = body.strip().rstrip(';')
    return queries


def run_queries(db_path: str | Path = DEFAULT_DB) -> dict[str, pd.DataFrame]:
    if not Path(db_path).exists():
        raise FileNotFoundError(f'{db_path} does not exist. Build it first: python -m src.data.load_db')
    with sqlite3.connect(db_path) as conn:
        return {title: pd.read_sql_query(sql, conn) for title, sql in read_queries().items()}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description='Build the SQLite trips database from the cleaned parquet files.')
    parser.add_argument('files', nargs='*', help=f'cleaned parquet files (default: {DEFAULT_PATTERN})')
    parser.add_argument('--db', default=DEFAULT_DB, help=f'database file (default: {DEFAULT_DB})')
    parser.add_argument('--zones', default=DEFAULT_ZONES, help=f'zone lookup CSV (default: {DEFAULT_ZONES})')
    parser.add_argument('--queries-only', action='store_true', help='skip the load and only run the test queries')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(message)s')

    if not args.queries_only:
        files = args.files or sorted(Path().glob(DEFAULT_PATTERN))
        build_database(files, args.db, args.zones)
    with pd.option_context('display.width', 160, 'display.max_columns', 20, 'display.max_rows', 60):
        for title, result in run_queries(args.db).items():
            print(f'\n=== {title} ===\n{result.to_string(index=False)}')


if __name__ == '__main__':
    main()
