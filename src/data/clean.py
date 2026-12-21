"""Cleaning of NYC TLC yellow taxi monthly files (task D3).

Implements the cleaning plan of the EDA (notebooks/01_rl_eda_yellow_2022_05.ipynb, section 5.2):

* B.1 row drops, applied in the same order as the EDA funnel, logging how many rows each rule removes.
* B.2 imputation of the ``payment_type = 0`` block (nulls in 5 columns), plus the extra drop the EDA
  applies to rows whose rate was imputed as standard and is inconsistent with the distance.

Creating features (hour, airport, extra_net, est_route_dist, ...) is task D5 and is not done here.
The only added column is ``passenger_count_imputed``: once the value is imputed, it cannot be recovered.

Usage (from the repo root)::

    python -m src.data.clean data/raw/yellow_tripdata_2022-05.parquet
    python -m src.data.clean data/raw/yellow_tripdata_2022-*.parquet --out-dir data/processed
"""

from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

JFK = 132
AIRPORT_FEE_PICKUPS = [132, 138]  # JFK, LGA
UNKNOWN_ZONES = [264, 265]
VALID_VENDORS = [1, 2]
DROPPED_RATECODES = [6, 99]  # group ride, unknown
# Same trip = same vendor, times, zones and distance (EDA 2.2)
TRIP_KEY = ['vendorid', 'tpep_pickup_datetime', 'tpep_dropoff_datetime',
            'pulocationid', 'dolocationid', 'trip_distance']


def load_raw(path: str | Path) -> pd.DataFrame:
    """Read a TLC parquet file with lowercase column names (``RatecodeID`` -> ``ratecodeid``)."""
    df = pd.read_parquet(path)
    df.columns = [c.lower() for c in df.columns]
    return df


def month_from_path(path: str | Path) -> str:
    """Return ``'YYYY-MM'`` from a TLC file name such as ``yellow_tripdata_2022-05.parquet``."""
    m = re.search(r'(\d{4})-(\d{2})', Path(path).name)
    if not m:
        raise ValueError(f'Cannot infer the month from {Path(path).name}; pass month="YYYY-MM"')
    return f'{m.group(1)}-{m.group(2)}'


def duplicate_actions(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Classify charge/reversal pairs and duplicates (EDA 2.2).

    Returns ``(drop, net_total)``:

    * ``drop``: True for both rows of a fully cancelled pair (net $0), the reversal of a partial pair,
      negative rows with no matching charge, and the extra copies of a real duplicate.
    * ``net_total``: the net ``total_amount`` for the positive row of a partial pair (NaN elsewhere).
    """
    same_trip = df.duplicated(TRIP_KEY, keep=False)
    d = df.loc[same_trip, TRIP_KEY + ['total_amount']]
    groups = d.groupby(TRIP_KEY).total_amount.agg(
        positive=lambda s: (s > 0).sum(), negative=lambda s: (s < 0).sum(), net='sum')

    is_pair = (groups.positive >= 1) & (groups.negative >= 1)
    full_pair = is_pair & (groups.net.abs() < 0.01)
    partial_pair = is_pair & ~full_pair
    real_dup = groups.negative == 0

    idx = pd.MultiIndex.from_frame(df[TRIP_KEY])
    in_pair = idx.isin(groups.index[is_pair])
    in_full = idx.isin(groups.index[full_pair])
    in_partial = idx.isin(groups.index[partial_pair])
    in_real_dup = idx.isin(groups.index[real_dup])
    negative = df.total_amount.to_numpy() < 0

    drop = (in_full                                   # 1. both rows of a cancelled trip
            | (in_partial & negative)                 # 2. reversal of a partial refund
            | (negative & ~in_pair)                   # 3. orphan negatives
            | (in_real_dup & df.duplicated(TRIP_KEY, keep='first').to_numpy()))  # 4. keep one copy
    net = groups.net[partial_pair].reindex(idx).to_numpy()
    net_total = pd.Series(np.where(in_partial & (df.total_amount.to_numpy() > 0), net, np.nan), index=df.index)
    return pd.Series(drop, index=df.index), net_total


def drop_rules(df: pd.DataFrame, month: str, dup_drop: pd.Series) -> dict[str, pd.Series]:
    """Rules of plan B.1, in application order. Each value is a boolean mask of rows to KEEP.

    ``dup_drop`` comes from ``duplicate_actions`` on the original amounts.
    """
    duration_min = (df.tpep_dropoff_datetime - df.tpep_pickup_datetime).dt.total_seconds() / 60
    mph = (df.trip_distance / (duration_min / 60)).where(duration_min > 0)
    per_mile = df.fare_amount / df.trip_distance
    year, mon = map(int, month.split('-'))
    pickup = df.tpep_pickup_datetime
    touches_jfk = df.pulocationid.eq(JFK) | df.dolocationid.eq(JFK)

    return {
        '1. Duplicates and cancelled charges': ~dup_drop,
        f'2. Pickup outside {month}': (pickup.dt.year == year) & (pickup.dt.month == mon),
        '3a. fare_amount < $2.50': df.fare_amount >= 2.5,
        '3b. fare_amount > $500': df.fare_amount <= 500,
        '4. trip_distance > 100 mi': df.trip_distance <= 100,
        '5. trip_distance = 0': df.trip_distance > 0,
        '6. passenger_count > 6': ~(df.passenger_count > 6),
        '7a. Duration < 1 min or > 3 h': duration_min.between(1, 180),
        '7b. Speed > 80 mph': ~(mph > 80),
        '8. Unknown zone (264/265)': ~(df.pulocationid.isin(UNKNOWN_ZONES) | df.dolocationid.isin(UNKNOWN_ZONES)),
        '9a. vendorid not 1 or 2': df.vendorid.isin(VALID_VENDORS),
        '9b. RatecodeID 99 or 6': ~df.ratecodeid.isin(DROPPED_RATECODES),
        '9c. RatecodeID 2 (JFK) with neither end at JFK': ~(df.ratecodeid.eq(2) & ~touches_jfk),
        '10. Standard fare < $2 or > $30 per mile (>= 0.3 mi)':
            ~(df.ratecodeid.eq(1) & df.trip_distance.ge(0.3) & ~per_mile.between(2, 30)),
    }


def clean(df: pd.DataFrame, month: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply the EDA cleaning plan to one month of raw trips (lowercase columns, as from ``load_raw``).

    Returns ``(clean_df, report)``. ``report`` has one row per rule with the rows it removed (counted
    sequentially, like the EDA funnel) and one row per imputation with the rows it filled.
    """
    n0 = len(df)
    df = df.copy()
    dup_drop, net_total = duplicate_actions(df)  # on the original amounts, before the net adjustment
    df['total_amount'] = net_total.fillna(df.total_amount)  # partial refunds keep the net amount

    report, keep = [], pd.Series(True, index=df.index)

    def add(step, kind, rows):
        report.append({'step': step, 'type': kind, 'rows': int(rows),
                       '% of original': rows / n0 * 100 if n0 else 0.0})

    for name, condition in drop_rules(df, month, dup_drop).items():
        condition = condition.fillna(False).astype(bool)
        add(name, 'drop', (keep & ~condition).sum())
        keep &= condition
    out = df[keep].copy()

    # ---- B.2 imputation of the payment_type = 0 block ----
    missing_pc = out.passenger_count.isna() | out.passenger_count.eq(0)
    out['passenger_count_imputed'] = missing_pc
    out['passenger_count'] = out.passenger_count.where(~missing_pc, 1).astype('Int8')
    add('passenger_count null or 0 -> 1', 'impute', missing_pc.sum())

    missing_rc = out.ratecodeid.isna()
    is_jfk = (out.pulocationid.eq(JFK) | out.dolocationid.eq(JFK)) & out.fare_amount.eq(52)
    out['ratecodeid'] = np.where(missing_rc, np.where(is_jfk, 2, 1), out.ratecodeid)
    out['ratecodeid'] = out.ratecodeid.astype('Int8')
    add('ratecodeid null -> 2 (JFK and $52)', 'impute', (missing_rc & is_jfk).sum())
    add('ratecodeid null -> 1 (rest)', 'impute', (missing_rc & ~is_jfk).sum())

    # Rule 10 again, for rows whose rate was just imputed as standard
    per_mile = out.fare_amount / out.trip_distance
    inconsistent = missing_rc & out.ratecodeid.eq(1) & out.trip_distance.ge(0.3) & ~per_mile.between(2, 30)
    add('11. Imputed standard rate inconsistent with distance', 'drop', inconsistent.sum())
    out = out[~inconsistent].copy()

    missing_cs = out.congestion_surcharge.isna()
    counts = out[~missing_cs].groupby(['pulocationid', 'dolocationid', 'congestion_surcharge']).size()
    route_mode = counts.groupby(level=[0, 1]).idxmax().map(lambda t: t[2])
    keys = pd.MultiIndex.from_frame(out.loc[missing_cs, ['pulocationid', 'dolocationid']])
    out.loc[missing_cs, 'congestion_surcharge'] = route_mode.reindex(keys).fillna(2.5).to_numpy()
    add('congestion_surcharge null -> route mode (fallback $2.50)', 'impute', missing_cs.sum())

    missing_af = out.airport_fee.isna()
    out.loc[missing_af, 'airport_fee'] = np.where(out.loc[missing_af, 'pulocationid'].isin(AIRPORT_FEE_PICKUPS), 1.25, 0.0)
    add('airport_fee null -> $1.25 if pickup at LGA/JFK, else $0', 'impute', missing_af.sum())

    missing_sf = out.store_and_fwd_flag.isna()
    out['store_and_fwd_flag'] = out.store_and_fwd_flag.fillna('N')
    add('store_and_fwd_flag null -> "N"', 'impute', missing_sf.sum())

    report = pd.DataFrame(report).set_index('step')
    removed = report.loc[report.type == 'drop', 'rows'].sum()
    log.info('%s: %s rows -> %s clean (%s removed, %.2f%%)', month, f'{n0:,}', f'{len(out):,}',
             f'{removed:,}', removed / n0 * 100 if n0 else 0)
    return out.reset_index(drop=True), report


def clean_file(path: str | Path, out_dir: str | Path = 'data/processed', month: str | None = None) -> Path:
    """Clean one raw monthly file and write ``<name>_clean.parquet`` and ``<name>_clean_report.csv``."""
    path, out_dir = Path(path), Path(out_dir)
    month = month or month_from_path(path)
    clean_df, report = clean(load_raw(path), month)
    for step, r in report.iterrows():
        log.info('  %-6s %-58s %10s  (%.3f%%)', r.type, step, f'{r.rows:,}', r['% of original'])
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f'{path.stem}_clean.parquet'
    clean_df.to_parquet(out, index=False)
    report.to_csv(out_dir / f'{path.stem}_clean_report.csv')
    log.info('Written %s', out)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description='Clean NYC TLC yellow taxi monthly parquet files.')
    parser.add_argument('files', nargs='+', help='raw parquet files, e.g. data/raw/yellow_tripdata_2022-05.parquet')
    parser.add_argument('--out-dir', default='data/processed', help='output folder (default: data/processed)')
    parser.add_argument('--month', help='YYYY-MM to keep; inferred from the file name by default')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    for f in args.files:
        clean_file(f, args.out_dir, args.month)


if __name__ == '__main__':
    main()
