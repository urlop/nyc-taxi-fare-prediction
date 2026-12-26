"""Estimate the fare and duration of a trip with the saved models and compare it with real trips.

Shared by the demo notebook (``notebooks/demo_v1.ipynb``) and the Streamlit app (``app/streamlit_app.py``).

A trip is a pickup zone, a drop-off zone and a pickup time. The models never receive the date: ``time_inputs``
turns the time into ``hour`` and ``weekday`` (Monday = 0), the only two time inputs of the models.
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.models.baseline_data import FEATURES, ZONES

ROOT = Path(__file__).resolve().parents[2]
ZONE_LOOKUP = Path("data/raw/taxi_zone_lookup.csv")
ZONE_CENTROIDS = Path("data/processed/zone_centroids.csv")
ZONE_DISTANCES = Path("data/processed/zone_distances.csv")
ROUTE_REFERENCE = Path("app/route_reference.parquet")  # built by ``python -m src.demo.route_reference``
TARGETS = ["fare_amount", "duration_min"]
DEFAULT_MODEL = "tree_tuned"
UNKNOWN_ZONES = [264, 265]
FINAL_MODEL = "lightgbm"  # chosen in docs/model_comparison.md
JFK_ZONE = 132
FLAT_FARE = 52.0  # JFK <-> Manhattan, May 2022 (FR-09)

# name: (description, model file pattern of each target, file with the test metrics of the model)
MODELS = {
    "tree_tuned": ("Decision tree, tuned", "models/tree/tree_tuned_{target}.joblib", "models/tree/metadata.json"),
    "tree_9_inputs": ("Decision tree, depth 10", "models/tree/tree_9_inputs_{target}.joblib", "models/tree/metadata.json"),
    "linear_9_inputs": ("Linear regression", "models/linear/linear_9_inputs_{target}.joblib", "models/linear/metadata.json"),
    "lightgbm": ("LightGBM", "models/boosting/v2/lightgbm_{target}.joblib", "models/boosting/v2/metrics.json"),
    "xgboost": ("XGBoost", "models/boosting/v2/xgboost_{target}.joblib", "models/boosting/v2/metrics.json"),
}
BOOSTING = {"lightgbm", "xgboost"}  # they read the zone IDs as categories 1 to 263 and their metadata is a metrics.json
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def time_inputs(when):
    """``hour`` (0 to 23) and ``weekday`` (Monday = 0) of the pickup times; the date itself is dropped.

    The same ``dt.hour`` and ``dt.dayofweek`` as the training data (``get_data_with_extra_columns``).
    ``when`` can be one time (text or timestamp) or several (list or Series). Returns two arrays.
    """
    times = pd.DatetimeIndex(pd.to_datetime(pd.Series(when).reset_index(drop=True)))
    return times.hour.to_numpy(), times.dayofweek.to_numpy()


def missing_files(root=ROOT):
    """Files the demo needs that do not exist (they are not all tracked by Git)."""
    return [str(p) for p in (ZONE_LOOKUP, ZONE_CENTROIDS, ZONE_DISTANCES, ROUTE_REFERENCE) if not (Path(root) / p).exists()]


class DemoEstimator:
    """Zone lookups, the saved models and the reference of real trips."""

    def __init__(self, zones, centroids, distances, reference, root=ROOT):
        self.zones, self.centroids, self.distances, self.root = zones, centroids, distances, Path(root)
        self.reference_table = reference.set_index(ZONES)
        self._models, self._metadata = {}, {}

    @classmethod
    def from_files(cls, root=ROOT):
        root = Path(root)
        missing = missing_files(root)
        if missing:
            raise FileNotFoundError(f"Missing files: {missing}. See the Demo section of the README for how to build them.")
        return cls(zones=pd.read_csv(root / ZONE_LOOKUP, index_col="LocationID"),
                   centroids=pd.read_csv(root / ZONE_CENTROIDS, index_col="locationid"),
                   distances=pd.read_csv(root / ZONE_DISTANCES, index_col=ZONES),
                   reference=pd.read_parquet(root / ROUTE_REFERENCE), root=root)

    # zones
    def zone_names(self):
        """Names of the zones that can be chosen: unique names, without the unknown zones."""
        zones = self.zones.drop(index=UNKNOWN_ZONES, errors="ignore")
        return sorted(zones.Zone[~zones.Zone.duplicated(keep=False)])

    def zone_id(self, zone):
        """ID of a zone given by its name (or already by its ID)."""
        if isinstance(zone, (int, np.integer)):
            return int(zone)
        match = self.zones.index[self.zones.Zone.str.lower() == zone.lower()]
        if len(match) != 1:
            raise ValueError(f"{zone!r} matches {len(match)} zones; check the name in data/raw/taxi_zone_lookup.csv or use the zone ID")
        return int(match[0])

    def flat_fare(self, origin, destination):
        """The flat fare ($) of a trip between JFK and Manhattan, in either direction; ``None`` for any other trip."""
        ids = (self.zone_id(origin), self.zone_id(destination))
        if JFK_ZONE in ids and any(self.zones.loc[i, "Borough"] == "Manhattan" for i in ids):
            return FLAT_FARE
        return None

    # inputs and estimates
    def build_inputs(self, trips):
        """The nine model inputs of trips with the columns ``origin``, ``destination`` and ``when``."""
        pu = trips.origin.map(self.zone_id).to_numpy()
        do = trips.destination.map(self.zone_id).to_numpy()
        hour, weekday = time_inputs(trips.when)
        centroid = lambda zone, column: self.centroids[column].loc[zone].to_numpy()
        return pd.DataFrame({
            "hour": hour, "weekday": weekday, "pulocationid": pu, "dolocationid": do,
            "pickup_latitude": centroid(pu, "latitude"), "pickup_longitude": centroid(pu, "longitude"),
            "dropoff_latitude": centroid(do, "latitude"), "dropoff_longitude": centroid(do, "longitude"),
            "haversine_km": self.distances.haversine_km.loc[list(zip(pu, do))].to_numpy(),
        }, index=trips.index)[FEATURES]

    def model_files(self, name):
        pattern = MODELS[name][1]
        return {t: self.root / pattern.format(target=t) for t in TARGETS}

    def available_models(self):
        """Names of the models whose two files (fare and duration) exist."""
        return [m for m in MODELS if all(p.exists() for p in self.model_files(m).values())]

    def load_model(self, name):
        if name not in self._models:
            self._models[name] = {t: joblib.load(p) for t, p in self.model_files(name).items()}
        return self._models[name]

    def estimate(self, name, trips):
        """Estimated fare ($) and duration (min) of each trip with the model ``name``."""
        X = self.build_inputs(trips)
        if name in BOOSTING:
            for zone in ZONES:
                X[zone] = pd.Categorical(X[zone], categories=range(1, 264))
        models = self.load_model(name)
        return pd.DataFrame({"fare": models["fare_amount"].predict(X), "duration": models["duration_min"].predict(X)},
                            index=trips.index).astype(float)

    def typical_error(self, name, target):
        """Test MAE of a model (its typical error), from the metadata saved with it; ``None`` if it is not there."""
        path = self.root / MODELS[name][2]
        if not path.exists():
            return None
        if path not in self._metadata:
            self._metadata[path] = json.loads(path.read_text(encoding="utf-8"))
        entry = self._metadata[path].get(f"{name}_{target}")
        if entry is None:
            return None
        return float((entry["test"] if name in BOOSTING else entry["test_metrics"])["mae"])

    # real trips
    def reference(self, origin, destination):
        """What real trips on the route cost and lasted (see ``src.demo.route_reference``); ``None`` if there are none."""
        key = (self.zone_id(origin), self.zone_id(destination))
        if key not in self.reference_table.index:
            return None
        row = self.reference_table.loc[key]
        fare_known = pd.notna(row.ref_fare)
        return {"ref_fare": float(row.ref_fare) if fare_known else np.nan,
                "ref_fare_low": float(row.ref_fare_low) if fare_known else np.nan,
                "ref_fare_high": float(row.ref_fare_high) if fare_known else np.nan,
                "ref_basis": row.ref_basis, "ref_trips": int(row.ref_trips), "ref_duration": float(row.ref_duration)}
