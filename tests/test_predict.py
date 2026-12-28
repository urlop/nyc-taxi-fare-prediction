import json
from types import ModuleType, SimpleNamespace
import sys

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LinearRegression

from src.models.predict import ModelAdapter, PredictionService, predict


def write_config(tmp_path, model_paths):
    centroids = tmp_path / "zone_centroids.csv"
    centroids.write_text(
        "locationid,latitude,longitude\n"
        "1,40.0,-74.0\n"
        "2,40.1,-73.9\n",
        encoding="utf-8",
    )
    distances = tmp_path / "zone_distances.csv"
    distances.write_text(
        "pulocationid,dolocationid,haversine_km\n"
        "1,2,14.0\n",
        encoding="utf-8",
    )
    config = {
        "feature_order": ["hour", "weekday", "pulocationid", "dolocationid",
                          "pickup_latitude", "pickup_longitude",
                          "dropoff_latitude", "dropoff_longitude",
                          "haversine_km"],
        "preprocessing": {
            "zone_centroids": "zone_centroids.csv",
            "zone_distances": "zone_distances.csv",
        },
        "models": {
            "fare_amount": {"type": "sklearn", "path": model_paths["fare_amount"]},
            "duration_min": {"type": "sklearn", "path": model_paths["duration_min"]},
        },
    }
    config_path = tmp_path / "prediction.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return config_path


def train_model(path, coefficients, intercept):
    feature_names = ["hour", "weekday", "pulocationid", "dolocationid",
                     "pickup_latitude", "pickup_longitude", "dropoff_latitude",
                     "dropoff_longitude", "haversine_km"]
    features = pd.DataFrame([
        [10, 0, 1, 2, 40.0, -74.0, 40.1, -73.9, 14.0],
        [11, 1, 1, 2, 40.0, -74.0, 40.1, -73.9, 14.0],
        [12, 2, 1, 2, 40.0, -74.0, 40.1, -73.9, 14.0],
    ], columns=feature_names)
    target = features.to_numpy() @ coefficients + intercept
    model = LinearRegression().fit(features, target)
    joblib.dump(model, path)


def test_sklearn_linear_models_return_fare_and_duration(tmp_path):
    fare_path = tmp_path / "fare.joblib"
    duration_path = tmp_path / "duration.joblib"
    train_model(fare_path, np.ones(9), 2)
    train_model(duration_path, np.ones(9), 5)
    config_path = write_config(
        tmp_path,
        {"fare_amount": fare_path.name, "duration_min": duration_path.name},
    )

    result = predict(1, 2, "2022-05-25T10:00:00", config_path)

    assert result["fare_amount"] == pytest.approx(2 + sum([
        10, 2, 1, 2, 40.0, -74.0, 40.1, -73.9, 14.0
    ]))
    assert result["duration_min"] == pytest.approx(5 + sum([
        10, 2, 1, 2, 40.0, -74.0, 40.1, -73.9, 14.0
    ]))


def test_invalid_zone_is_rejected(tmp_path):
    fare_path = tmp_path / "fare.joblib"
    duration_path = tmp_path / "duration.joblib"
    train_model(fare_path, np.ones(9), 2)
    train_model(duration_path, np.ones(9), 5)
    config_path = write_config(
        tmp_path,
        {"fare_amount": fare_path.name, "duration_min": duration_path.name},
    )
    service = PredictionService.from_config(config_path)

    with pytest.raises(ValueError, match="origin"):
        service.predict(0, 2, "2022-05-25T10:00:00")


def test_tensorflow_adapter_loads_and_predicts(monkeypatch, tmp_path):
    class FakeTensorFlowModel:
        def predict(self, features, verbose):
            assert verbose == 0
            return np.array([[12.5, 20.0]])

    loaded = {}

    def load_model(path):
        loaded["path"] = path
        return FakeTensorFlowModel()

    tensorflow = ModuleType("tensorflow")
    tensorflow.keras = SimpleNamespace(
        models=SimpleNamespace(load_model=load_model)
    )
    monkeypatch.setitem(sys.modules, "tensorflow", tensorflow)

    adapter = ModelAdapter.load(
        {"type": "tensorflow", "path": "model.keras"},
        tmp_path / "prediction.json",
        ["fare_amount", "duration_min"],
    )
    result = adapter.predict(pd.DataFrame([[1]], columns=["feature"]))

    assert loaded["path"] == tmp_path / "model.keras"
    assert result == {"fare_amount": 12.5, "duration_min": 20.0}
