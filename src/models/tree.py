"""Decision tree baselines for the May 2022 fare and duration: a fixed depth-10 tree and a tuned tree."""

import json
from itertools import product

import joblib
import pandas as pd
import sklearn
from sklearn.tree import DecisionTreeRegressor

from src.models.baseline_data import (FEATURES, INPUT_SETS, ROOT, SEED, TARGETS, errors, fit_validation_windows,
                                      load_data, select_rows)

OUTPUT = ROOT / "models" / "tree"
MAX_DEPTH = 10  # the untuned reference
VERSION = "v1"
FINAL_INPUTS = "9 inputs"  # the base tree saved with metadata (the tuned tree is saved too): same features as the boosting models
DEPTHS = [10, 12, 14, 16, 20]
MIN_SAMPLES_LEAF = [1, 10, 50]
FIT_SAMPLE, VALIDATION_SAMPLE = 600_000, 150_000


def tree_model(**params):
    """Zone IDs go in as plain numbers, which worked better than one-hot encoding in the first baselines."""
    return DecisionTreeRegressor(random_state=SEED, **params)


def scores(model, rows, features, target):
    return errors(rows[target], model.predict(rows[features]))


def describe(key, target, features, model, fit, holdout, test_metrics):
    """Version, training period, features, hyperparameters and test metrics of a saved model (NFR-28)."""
    period = lambda rows: [str(rows.tpep_pickup_datetime.min()), str(rows.tpep_pickup_datetime.max())]
    return dict(version=VERSION, file=f"{key}.joblib", target=target, features=features,
                encoding="none: the zone IDs are plain numbers",
                hyperparameters=model.get_params(), sklearn_version=sklearn.__version__,
                train_period=period(fit), train_rows=len(fit), test_period=period(holdout), test_rows=len(holdout),
                test_metrics=test_metrics)


def tune(target, fit):
    """Grid search over depth and ``min_samples_leaf`` on the validation window (the test week is never used)."""
    fit_window, validation = fit_validation_windows(fit)
    sample = fit_window.sample(FIT_SAMPLE, random_state=SEED)
    validation = validation.sample(VALIDATION_SAMPLE, random_state=SEED)
    trials = []
    for depth, leaf in product(DEPTHS, MIN_SAMPLES_LEAF):
        params = {"max_depth": depth, "min_samples_leaf": leaf}
        model = tree_model(**params).fit(sample[FEATURES], sample[target])
        trials.append(dict(params=params, train=scores(model, sample, FEATURES, target),
                           validation=scores(model, validation, FEATURES, target)))
    return sorted(trials, key=lambda row: row["validation"]["mae"])


def main():
    train, test = load_data()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results, metadata = {}, {}
    for target in TARGETS:
        fit, holdout = select_rows(train, target), select_rows(test, target)
        rows = dict(train_rows=len(fit), test_rows=len(holdout))

        for label, features in INPUT_SETS.items():  # untuned depth-10 tree, with and without geography
            key = f"tree_{label.split()[0]}_inputs_{target}"
            model = tree_model(max_depth=MAX_DEPTH).fit(fit[features], fit[target])
            joblib.dump(model, OUTPUT / f"{key}.joblib")
            results[key] = dict(rows, leaves=int(model.get_n_leaves()), train=scores(model, fit, features, target),
                                test=scores(model, holdout, features, target))
            print(key, results[key]["test"], flush=True)
            if label == FINAL_INPUTS:
                metadata[key] = describe(key, target, features, model, fit, holdout, results[key]["test"])

        key = f"tree_tuned_{target}"  # tuned tree, refitted on all training trips
        trials = tune(target, fit)
        best = trials[0]["params"]
        model = tree_model(**best).fit(fit[FEATURES], fit[target])
        joblib.dump(model, OUTPUT / f"{key}.joblib")
        results[key] = dict(rows, params=best, leaves=int(model.get_n_leaves()), validation=trials,
                            train=scores(model, fit, FEATURES, target), test=scores(model, holdout, FEATURES, target))
        print(key, best, results[key]["test"], flush=True)
        metadata[key] = describe(key, target, FEATURES, model, fit, holdout, results[key]["test"])
        metadata[key]["tuned_on"] = "validation window: fit on trips that ended before May 20, validate on pickups May 20 to 24"
    (OUTPUT / "metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (OUTPUT / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
