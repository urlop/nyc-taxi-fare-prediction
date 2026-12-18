"""Tests for src/data/clean.py with small synthetic trips."""

import numpy as np
import pandas as pd
import pytest

from src.data.clean import clean, duplicate_actions, month_from_path

MONTH = '2022-05'


def trip(**overrides):
    """A valid standard-rate trip: 2 mi, 12 min, $10 fare, Manhattan → Manhattan."""
    row = dict(vendorid=2, tpep_pickup_datetime=pd.Timestamp('2022-05-10 08:00:00'),
               tpep_dropoff_datetime=pd.Timestamp('2022-05-10 08:12:00'), passenger_count=1.0,
               trip_distance=2.0, ratecodeid=1.0, store_and_fwd_flag='N', pulocationid=237,
               dolocationid=161, payment_type=1, fare_amount=10.0, extra=0.0, mta_tax=0.5,
               tip_amount=2.0, tolls_amount=0.0, improvement_surcharge=0.3, total_amount=15.3,
               congestion_surcharge=2.5, airport_fee=0.0)
    row.update(overrides)
    return row


def frame(*rows):
    return pd.DataFrame(list(rows))


def minutes(n):
    return pd.Timestamp('2022-05-10 08:00:00') + pd.Timedelta(minutes=n)


def test_month_from_path():
    assert month_from_path('data/raw/yellow_tripdata_2022-05.parquet') == '2022-05'
    with pytest.raises(ValueError):
        month_from_path('trips.parquet')


def test_valid_trip_is_kept_unchanged():
    out, report = clean(frame(trip()), MONTH)
    assert len(out) == 1
    assert report.loc[report.type == 'drop', 'rows'].sum() == 0


@pytest.mark.parametrize('bad, step', [
    (dict(tpep_pickup_datetime=pd.Timestamp('2003-01-01 00:06:06'),
          tpep_dropoff_datetime=pd.Timestamp('2003-01-01 00:20:00')), '2. Pickup outside 2022-05'),
    (dict(fare_amount=2.0), '3a. fare_amount < $2.50'),
    (dict(fare_amount=600.0, trip_distance=50.0, tpep_dropoff_datetime=minutes(90)), '3b. fare_amount > $500'),
    (dict(trip_distance=150.0, tpep_dropoff_datetime=minutes(170), fare_amount=400.0), '4. trip_distance > 100 mi'),
    (dict(trip_distance=0.0), '5. trip_distance = 0'),
    (dict(passenger_count=8.0), '6. passenger_count > 6'),
    (dict(tpep_dropoff_datetime=minutes(0.5)), '7a. Duration < 1 min or > 3 h'),
    (dict(tpep_dropoff_datetime=minutes(200)), '7a. Duration < 1 min or > 3 h'),
    (dict(trip_distance=20.0, tpep_dropoff_datetime=minutes(10), fare_amount=55.0), '7b. Speed > 80 mph'),
    (dict(pulocationid=264), '8. Unknown zone (264/265)'),
    (dict(vendorid=6), '9a. vendorid not 1 or 2'),
    (dict(ratecodeid=99.0), '9b. RatecodeID 99 or 6'),
    (dict(ratecodeid=2.0, fare_amount=52.0), '9c. RatecodeID 2 (JFK) with neither end at JFK'),
    (dict(fare_amount=100.0), '10. Standard fare < $2 or > $30 per mile (>= 0.3 mi)'),
])
def test_each_rule_drops_its_row(bad, step):
    # dolocationid 170 gives the bad row its own trip key, so rule 1 does not see a duplicate
    out, report = clean(frame(trip(), trip(**{'dolocationid': 170, **bad})), MONTH)
    assert len(out) == 1
    assert report.loc[step, 'rows'] == 1


def test_jfk_flat_fare_touching_jfk_is_kept():
    out, _ = clean(frame(trip(ratecodeid=2.0, fare_amount=52.0, dolocationid=132, trip_distance=17.0,
                              tpep_dropoff_datetime=minutes(45))), MONTH)
    assert len(out) == 1


def test_charge_reversal_pairs_and_duplicates():
    charge = trip(payment_type=2, total_amount=15.3)
    full_reversal = trip(payment_type=4, total_amount=-15.3)
    partial_charge = trip(pulocationid=100, total_amount=20.0)
    partial_reversal = trip(pulocationid=100, payment_type=4, total_amount=-5.0, fare_amount=-5.0)
    orphan = trip(pulocationid=101, total_amount=-8.0, fare_amount=-8.0)
    dup_a, dup_b = trip(pulocationid=102), trip(pulocationid=102)
    df = frame(charge, full_reversal, partial_charge, partial_reversal, orphan, dup_a, dup_b)

    drop, net_total = duplicate_actions(df)
    assert drop.tolist() == [True, True, False, True, True, False, True]
    assert net_total.iloc[2] == pytest.approx(15.0)
    assert net_total.drop(2).isna().all()

    out, report = clean(df, MONTH)
    assert report.loc['1. Duplicates and cancelled charges', 'rows'] == 5
    assert sorted(out.pulocationid) == [100, 102]
    assert out.loc[out.pulocationid == 100, 'total_amount'].item() == pytest.approx(15.0)


def test_partial_refund_that_halves_the_charge_is_not_treated_as_cancelled():
    # $10 charge, -$5 refund → net $5. Re-checking pairs after the net adjustment would see 5 - 5 = 0.
    df = frame(trip(total_amount=10.0), trip(payment_type=4, total_amount=-5.0, fare_amount=-5.0))
    out, _ = clean(df, MONTH)
    assert len(out) == 1
    assert out.total_amount.item() == pytest.approx(5.0)


def test_imputation_of_payment_type_0_block():
    nulls = dict(payment_type=0, passenger_count=np.nan, ratecodeid=np.nan, store_and_fwd_flag=None,
                 congestion_surcharge=np.nan, airport_fee=np.nan)
    jfk = trip(**nulls, pulocationid=132, dolocationid=161, fare_amount=52.0, trip_distance=17.0,
               tpep_dropoff_datetime=minutes(45))
    standard = trip(**nulls, vendorid=1)  # same route as trip(), different trip key
    inconsistent = trip(**nulls, fare_amount=100.0, dolocationid=163)  # imputed as standard, $50/mi → dropped
    df = frame(trip(), trip(congestion_surcharge=0.0, pulocationid=50, dolocationid=50), jfk, standard, inconsistent)

    out, report = clean(df, MONTH)
    assert report.loc['11. Imputed standard rate inconsistent with distance', 'rows'] == 1
    assert len(out) == 4
    assert out[['passenger_count', 'ratecodeid', 'store_and_fwd_flag', 'congestion_surcharge', 'airport_fee']].notna().all().all()
    imputed = out[out.payment_type == 0].set_index('pulocationid')
    assert imputed.loc[132, 'ratecodeid'] == 2 and imputed.loc[237, 'ratecodeid'] == 1
    assert imputed.loc[132, 'airport_fee'] == 1.25 and imputed.loc[237, 'airport_fee'] == 0.0
    assert imputed.loc[237, 'congestion_surcharge'] == 2.5      # mode of route 237 → 161
    assert imputed.passenger_count.eq(1).all() and imputed.passenger_count_imputed.all()
    assert str(out.passenger_count.dtype) == 'Int8' and str(out.ratecodeid.dtype) == 'Int8'
