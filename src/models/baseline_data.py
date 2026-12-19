"""Data shared by the linear regression and decision tree baselines (May 2022).

Same trips, split and inputs as ``src/models/boosting.py``: the ``data/processed/v2`` train and test files
(cleaned by ``src.data.clean`` and with the zone coordinates of ``src.features.geographic``), fare on
standard-rate trips only and duration on every cleaned trip.
"""

from pathlib import Path

import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "v2"
ZONES = ["pulocationid", "dolocationid"]
GEO_FEATURES = ["pickup_latitude", "pickup_longitude", "dropoff_latitude", "dropoff_longitude", "haversine_km"]
BASE_FEATURES = ["hour", "weekday", *ZONES]  # the four inputs of the first baselines
FEATURES = [*BASE_FEATURES, *GEO_FEATURES]  # the nine inputs of the boosting models
INPUT_SETS = {"4 inputs": BASE_FEATURES, "9 inputs": FEATURES}
TARGETS = ["fare_amount", "duration_min"]
CUTOFF = pd.Timestamp("2022-05-20")  # fit window ends here, validation window starts here
SEED = 42


def load_split(name):
    """Read one v2 split and add ``hour``, ``weekday`` (Monday = 0) and ``duration_min``."""
    path = DATA / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: build it with src.data.split and src.features.geographic")
    columns = [*ZONES, *GEO_FEATURES, "tpep_pickup_datetime", "tpep_dropoff_datetime", "ratecodeid", "fare_amount"]
    df = pd.read_parquet(path, columns=columns)
    pickup = df.tpep_pickup_datetime
    df["hour"] = pickup.dt.hour
    df["weekday"] = pickup.dt.dayofweek
    df["duration_min"] = (df.tpep_dropoff_datetime - pickup).dt.total_seconds() / 60
    return df


def load_data():
    """Return the train and test splits, after checking that they do not overlap in time."""
    train, test = load_split("train"), load_split("test")
    if train.tpep_pickup_datetime.max() >= test.tpep_pickup_datetime.min():
        raise ValueError("Train and test pickup dates overlap")
    return train, test


def select_rows(df, target):
    """Fare uses standard-rate trips (``RatecodeID = 1``); duration uses every cleaned trip."""
    return df[df.ratecodeid == 1] if target == "fare_amount" else df


def fit_validation_windows(fit):
    """Split the training trips into a fit window (ended before May 20) and a validation window (picked up from May 20)."""
    fit_window = fit[fit.tpep_dropoff_datetime < CUTOFF]
    validation = fit[fit.tpep_pickup_datetime >= CUTOFF]
    return fit_window, validation


def errors(y_true, y_pred):
    return dict(mae=mean_absolute_error(y_true, y_pred), rmse=root_mean_squared_error(y_true, y_pred))
