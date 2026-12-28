"""Pre-trip inference for fare and duration predictions."""

from __future__ import annotations

from datetime import datetime
import json
from numbers import Integral
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "prediction.json"

KNOWN_FEATURES = {
    "pulocationid",
    "dolocationid",
    "hour",
    "weekday",
    "pickup_latitude",
    "pickup_longitude",
    "dropoff_latitude",
    "dropoff_longitude",
    "haversine_km",
    "same_zone",
    "is_weekend",
    "hour_sin",
    "hour_cos",
}


def _resolve_path(config_path: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else config_path.parent / path


def load_config(config_path: str | Path = DEFAULT_CONFIG) -> dict[str, Any]:
    """Load and validate prediction configuration."""
    path = Path(config_path).resolve()
    with path.open(encoding="utf-8") as stream:
        config = json.load(stream)

    if not isinstance(config, dict):
        raise ValueError("Prediction config must be a JSON object")
    if not isinstance(config.get("feature_order"), list):
        raise ValueError("feature_order must be a list")
    if not config["feature_order"]:
        raise ValueError("feature_order cannot be empty")
    if len(set(config["feature_order"])) != len(config["feature_order"]):
        raise ValueError("feature_order cannot contain duplicates")
    unknown = set(config["feature_order"]) - KNOWN_FEATURES
    if unknown:
        raise ValueError(f"Unknown features: {sorted(unknown)}")

    preprocessing = config.get("preprocessing")
    if not isinstance(preprocessing, dict):
        raise ValueError("preprocessing must be an object")
    for key in ("zone_centroids", "zone_distances"):
        if not isinstance(preprocessing.get(key), str):
            raise ValueError(f"preprocessing.{key} must be a path")

    models = config.get("models")
    single_model = config.get("model")
    if models is not None and single_model is not None:
        raise ValueError("Use either models or model, not both")
    if models is None and single_model is None:
        raise ValueError("Config must contain models or model")
    if models is not None:
        if not isinstance(models, dict) or not models:
            raise ValueError("models must be a non-empty object")
        for target, model_config in models.items():
            _validate_model_config(target, model_config)
    else:
        _validate_model_config("model", single_model)
        targets = single_model.get("targets")
        if not isinstance(targets, list) or not targets:
            raise ValueError("model.targets must be a non-empty list")

    return config


def _validate_model_config(name: str, config: Any) -> None:
    if not isinstance(config, dict):
        raise ValueError(f"{name} must be an object")
    if config.get("type") not in {"sklearn", "tensorflow"}:
        raise ValueError(f"{name}.type must be sklearn or tensorflow")
    if not isinstance(config.get("path"), str):
        raise ValueError(f"{name}.path must be a path")


class ModelAdapter:
    """Load and call sklearn or TensorFlow models through one interface."""

    def __init__(self, model: Any, model_type: str, targets: list[str]):
        self.model = model
        self.model_type = model_type
        self.targets = targets

    @classmethod
    def load(cls, config: dict[str, Any], config_path: Path,
             targets: list[str]) -> "ModelAdapter":
        model_type = config["type"]
        path = _resolve_path(config_path, config["path"])
        if model_type == "sklearn":
            model = joblib.load(path)
        else:
            import tensorflow as tf

            model = tf.keras.models.load_model(path)
        return cls(model, model_type, targets)

    def predict(self, features: pd.DataFrame) -> dict[str, float]:
        if self.model_type == "sklearn" and isinstance(self.model, dict):
            values = []
            for target in self.targets:
                if target not in self.model:
                    raise ValueError(f"Model artifact is missing target {target}")
                values.append(float(np.asarray(self.model[target].predict(features)).reshape(-1)[0]))
            return dict(zip(self.targets, values))

        if self.model_type == "tensorflow":
            output = self.model.predict(features, verbose=0)
        else:
            output = self.model.predict(features)
        if isinstance(output, dict):
            values = []
            for target in self.targets:
                if target not in output:
                    raise ValueError(f"Model output is missing target {target}")
                values.append(float(np.asarray(output[target]).reshape(-1)[0]))
            return dict(zip(self.targets, values))

        array = np.asarray(output)
        if array.ndim == 1:
            array = array.reshape(-1, 1)
        if array.ndim != 2 or array.shape[0] != 1 or array.shape[1] != len(self.targets):
            raise ValueError(
                f"Expected one row and {len(self.targets)} outputs; got {array.shape}"
            )
        return {
            target: float(value)
            for target, value in zip(self.targets, array[0])
        }


class PredictionService:
    """Build pre-trip features and return fare and duration predictions."""

    def __init__(self, config: dict[str, Any], config_path: Path):
        self.feature_order = config["feature_order"]
        preprocessing = config["preprocessing"]
        centroids_path = _resolve_path(config_path, preprocessing["zone_centroids"])
        distances_path = _resolve_path(config_path, preprocessing["zone_distances"])
        self.centroids = self._load_centroids(centroids_path)
        self.distances = self._load_distances(distances_path)

        if config.get("models") is not None:
            self.adapters = {
                target: ModelAdapter.load(model_config, config_path, [target])
                for target, model_config in config["models"].items()
            }
            self.targets = list(config["models"])
        else:
            model_config = config["model"]
            self.targets = model_config["targets"]
            self.adapters = {
                "single": ModelAdapter.load(model_config, config_path, self.targets)
            }

    @staticmethod
    def _load_centroids(path: Path) -> pd.DataFrame:
        table = pd.read_csv(path)
        required = {"locationid", "latitude", "longitude"}
        if not required.issubset(table.columns):
            raise ValueError("Zone centroid file is missing required columns")
        return table.set_index("locationid")[["latitude", "longitude"]]

    @staticmethod
    def _load_distances(path: Path) -> pd.DataFrame:
        table = pd.read_csv(path)
        required = {"pulocationid", "dolocationid", "haversine_km"}
        if not required.issubset(table.columns):
            raise ValueError("Zone distance file is missing required columns")
        return table.set_index(["pulocationid", "dolocationid"])[["haversine_km"]]

    @classmethod
    def from_config(cls, config_path: str | Path = DEFAULT_CONFIG) -> "PredictionService":
        path = Path(config_path).resolve()
        return cls(load_config(path), path)

    def predict(self, origin: int, destination: int,
                pickup_time: datetime | str | pd.Timestamp) -> dict[str, float]:
        origin = self._validate_zone(origin, "origin")
        destination = self._validate_zone(destination, "destination")
        pickup = self._parse_time(pickup_time)
        features = self._prepare_features(origin, destination, pickup)

        if len(self.adapters) == 1 and "single" in self.adapters:
            return self.adapters["single"].predict(features)

        predictions = {}
        for target, adapter in self.adapters.items():
            predictions.update(adapter.predict(features))
        return predictions

    @staticmethod
    def _validate_zone(value: int, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise ValueError(f"{name} must be an integer zone ID")
        zone = int(value)
        if not 1 <= zone <= 263:
            raise ValueError(f"{name} must be between 1 and 263")
        return zone

    @staticmethod
    def _parse_time(value: datetime | str | pd.Timestamp) -> pd.Timestamp:
        if not isinstance(value, (datetime, str, pd.Timestamp)):
            raise ValueError("pickup_time must be a datetime or ISO-formatted string")
        try:
            pickup = pd.Timestamp(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("pickup_time is not a valid datetime") from exc
        if pd.isna(pickup):
            raise ValueError("pickup_time cannot be NaT")
        return pickup

    def _prepare_features(self, origin: int, destination: int,
                          pickup: pd.Timestamp) -> pd.DataFrame:
        try:
            pickup_centroid = self.centroids.loc[origin]
            dropoff_centroid = self.centroids.loc[destination]
            distance = self.distances.loc[(origin, destination), "haversine_km"]
        except KeyError as exc:
            raise ValueError("Unknown zone pair or missing zone geography") from exc

        weekday = pickup.dayofweek
        hour = pickup.hour
        row = {
            "pulocationid": origin,
            "dolocationid": destination,
            "hour": hour,
            "weekday": weekday,
            "pickup_latitude": float(pickup_centroid["latitude"]),
            "pickup_longitude": float(pickup_centroid["longitude"]),
            "dropoff_latitude": float(dropoff_centroid["latitude"]),
            "dropoff_longitude": float(dropoff_centroid["longitude"]),
            "haversine_km": float(distance),
            "same_zone": origin == destination,
            "is_weekend": weekday >= 5,
            "hour_sin": np.sin(2 * np.pi * hour / 24),
            "hour_cos": np.cos(2 * np.pi * hour / 24),
        }
        return pd.DataFrame([{key: row[key] for key in self.feature_order}])


def predict(origin: int, destination: int,
            pickup_time: datetime | str | pd.Timestamp,
            config_path: str | Path = DEFAULT_CONFIG) -> dict[str, float]:
    """Return fare and duration predictions from a configured model."""
    return PredictionService.from_config(config_path).predict(
        origin, destination, pickup_time
    )
