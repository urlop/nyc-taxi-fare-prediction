"""Tune and train the May 2022 fare and duration models."""

import argparse
import json
from itertools import product
from pathlib import Path

import joblib
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from xgboost import XGBRegressor

from src.features.geographic import GEO_FEATURES

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "models" / "boosting" / "v2"
ZONES = ["pulocationid", "dolocationid"]
FEATURES = ["hour", "weekday", *ZONES, *GEO_FEATURES]
ROUTE_FEATURES = ["hour", "weekday", *ZONES, "distance_km"]
SEED = 42


def load_split(name, measured=False):
    columns = [*ZONES, "tpep_pickup_datetime", "tpep_dropoff_datetime", "ratecodeid", "fare_amount"]
    df = pd.read_parquet(ROOT / "data/processed/v2" / f"{name}.parquet",
                         columns=columns + (["trip_distance"] if measured else GEO_FEATURES))
    if measured:
        df["distance_km"] = df.pop("trip_distance") * 1.609344
    pickup = df.tpep_pickup_datetime
    df["hour"] = pickup.dt.hour
    df["weekday"] = pickup.dt.dayofweek
    df["duration_min"] = (df.tpep_dropoff_datetime - pickup).dt.total_seconds() / 60
    for zone in ZONES:
        df[zone] = pd.Categorical(df[zone], categories=range(1, 264))
    return df


def make_model(name, params):
    options = dict(**params, learning_rate=0.1, random_state=SEED, n_jobs=6)
    if name == "xgboost":
        return XGBRegressor(**options, tree_method="hist", enable_categorical=True)
    return LGBMRegressor(**options, verbosity=-1)


def scores(model, rows, target, features=FEATURES):
    pred = model.predict(rows[features])
    mae = mean_absolute_error(rows[target], pred)
    return dict(mae=mae, wape=mae / float(rows[target].astype(float).abs().mean()),
                rmse=root_mean_squared_error(rows[target], pred))


def tune(name, target, sample, validation, features=FEATURES):
    size = "max_depth" if name == "xgboost" else "num_leaves"
    sizes = [6, 9] if name == "xgboost" else [31, 63]
    trials = []
    for value, trees in product(sizes, [100, 200]):
        params = {size: value, "n_estimators": trees}
        model = make_model(name, params).fit(sample[features], sample[target])
        trials.append(dict(params=params, **scores(model, validation, target, features)))
    return sorted(trials, key=lambda row: row["mae"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measured", action="store_true", help="Run the post-trip distance experiment")
    measured = parser.parse_args().measured
    features = ROUTE_FEATURES if measured else FEATURES
    output = OUTPUT.parent / "v3_measured" if measured else OUTPUT
    train, test = load_split("train", measured), load_split("test", measured)
    if train.tpep_pickup_datetime.max() >= test.tpep_pickup_datetime.min():
        raise ValueError("Train and test pickup dates overlap")
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    for target in ["fare_amount", "duration_min"]:
        fit, holdout = train, test
        if target == "fare_amount":
            fit = train[train.ratecodeid == 1]
            holdout = test[test.ratecodeid == 1]
        cutoff = pd.Timestamp("2022-05-20")
        sample = fit[fit.tpep_dropoff_datetime < cutoff].sample(120_000, random_state=SEED)
        validation = fit[fit.tpep_pickup_datetime >= cutoff].sample(40_000, random_state=SEED)
        for name in ["xgboost", "lightgbm"]:
            key = f"{name}_{target}"
            trials = tune(name, target, sample, validation, features)
            best = trials[0]["params"]
            print(key, best, flush=True)
            model = make_model(name, best).fit(fit[features], fit[target])
            joblib.dump(model, output / f"{key}.joblib")
            metrics = scores(model, holdout, target, features)
            results[key] = dict(train_rows=len(fit), test_rows=len(holdout),
                                validation=trials, test=metrics)
            print(key, metrics, flush=True)
    (output / "metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
