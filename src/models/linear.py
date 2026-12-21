"""Linear regression baseline for the May 2022 fare and duration (with the two reference baselines)."""

import json

import joblib
import numpy as np
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from src.models.baseline_data import (BASE_FEATURES, INPUT_SETS, ROOT, TARGETS, ZONES, errors, load_data,
                                      select_rows)

OUTPUT = ROOT / "models" / "linear"
VERSION = "v1"
FINAL_INPUTS = "9 inputs"  # the model saved for predict.py and the demo notebook: the same features as the boosting models


def linear_model(features):
    """One-hot encode the labels (hour, weekday, zones); the geographic inputs are real numbers and pass through."""
    onehot = [f for f in features if f in BASE_FEATURES]
    encode = ColumnTransformer([("onehot", OneHotEncoder(handle_unknown="ignore"), onehot)], remainder="passthrough")
    return make_pipeline(encode, LinearRegression())


def naive_median(train, test, target):
    """Always predict the median training value."""
    return np.full(len(test), train[target].median())


def route_median(train, test, target):
    """Predict the median training value of each pickup and drop-off pair (unseen routes get the overall median)."""
    by_route = train.groupby(ZONES)[target].median().rename("route_median")
    pred = test[ZONES].join(by_route, on=ZONES).route_median
    return pred.fillna(train[target].median()).to_numpy()


def describe(key, target, features, model, fit, holdout, test_metrics):
    """Version, training period, features, hyperparameters and test metrics of a saved model (NFR-28)."""
    period = lambda rows: [str(rows.tpep_pickup_datetime.min()), str(rows.tpep_pickup_datetime.max())]
    return dict(version=VERSION, file=f"{key}.joblib", target=target, features=features,
                encoding="one-hot: hour, weekday, pulocationid, dolocationid; the geographic inputs pass through",
                hyperparameters=model[-1].get_params(), sklearn_version=sklearn.__version__,
                train_period=period(fit), train_rows=len(fit), test_period=period(holdout), test_rows=len(holdout),
                test_metrics=test_metrics)


def main():
    train, test = load_data()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results, metadata = {}, {}
    for target in TARGETS:
        fit, holdout = select_rows(train, target), select_rows(test, target)
        y = holdout[target]
        results[f"naive_median_{target}"] = dict(train_rows=len(fit), test_rows=len(holdout),
                                                 test=errors(y, naive_median(fit, holdout, target)))
        results[f"route_median_{target}"] = dict(train_rows=len(fit), test_rows=len(holdout),
                                                 test=errors(y, route_median(fit, holdout, target)))
        for label, features in INPUT_SETS.items():
            key = f"linear_{label.split()[0]}_inputs_{target}"
            model = linear_model(features).fit(fit[features], fit[target])
            pred = model.predict(holdout[features])
            joblib.dump(model, OUTPUT / f"{key}.joblib")
            results[key] = dict(train_rows=len(fit), test_rows=len(holdout), test=errors(y, pred),
                                negative_predictions=int((pred < 0).sum()))
            print(key, results[key]["test"], flush=True)
            if label == FINAL_INPUTS:
                metadata[key] = describe(key, target, features, model, fit, holdout, results[key]["test"])
    (OUTPUT / "metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (OUTPUT / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
