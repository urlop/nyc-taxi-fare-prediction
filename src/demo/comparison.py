"""Estimates of a model next to the reference of real trips, one row per trip."""

import numpy as np
import pandas as pd

from src.demo.estimator import FINAL_MODEL


def compare_trips(est, trips, model=FINAL_MODEL):
    """Fare and duration of trips with the columns ``origin``, ``destination`` and ``when``.

    ``fare`` is what the rider is shown: the flat fare between JFK and Manhattan, the model estimate otherwise.
    ``model_fare`` is always the model estimate. The ranges are the estimate plus or minus the test MAE of the
    model (the flat fare has no range). ``fare_diff`` and ``duration_diff`` are estimate minus reference; the
    reference columns are empty for routes without real trips.
    """
    estimates = est.estimate(model, trips)
    fare_mae = est.typical_error(model, "fare_amount")
    duration_mae = est.typical_error(model, "duration_min")
    fare_mae, duration_mae = (np.nan if v is None else v for v in (fare_mae, duration_mae))
    rows = []
    for index, trip in trips.iterrows():
        model_fare, duration = estimates.fare[index], estimates.duration[index]
        flat = est.flat_fare(trip.origin, trip.destination)
        fare = model_fare if flat is None else flat
        margin = fare_mae if flat is None else 0.0
        ref = est.reference(trip.origin, trip.destination) or {}
        ref_fare, ref_duration = ref.get("ref_fare", np.nan), ref.get("ref_duration", np.nan)
        rows.append({
            "origin_id": est.zone_id(trip.origin), "destination_id": est.zone_id(trip.destination),
            "fare": fare, "fare_source": "model" if flat is None else "flat fare rule",
            "fare_low": max(fare - margin, 0), "fare_high": fare + margin, "model_fare": model_fare,
            "ref_fare": ref_fare, "ref_fare_low": ref.get("ref_fare_low", np.nan),
            "ref_fare_high": ref.get("ref_fare_high", np.nan), "ref_trips": ref.get("ref_trips", 0),
            "fare_diff": fare - ref_fare, "fare_diff_pct": (fare / ref_fare - 1) * 100,
            "duration": duration, "duration_low": max(duration - duration_mae, 0),
            "duration_high": duration + duration_mae, "ref_duration": ref_duration,
            "duration_diff": duration - ref_duration, "duration_diff_pct": (duration / ref_duration - 1) * 100,
        })
    return pd.DataFrame(rows, index=trips.index)
