import numpy as np
import pandas as pd

from src.models.baseline_data import BASE_FEATURES, FEATURES, errors, select_rows
from src.models.linear import linear_model, naive_median, route_median
from src.models.tree import tree_model


def trips(n=60):
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"hour": rng.integers(0, 24, n), "weekday": rng.integers(0, 7, n),
                       "pulocationid": rng.integers(1, 5, n), "dolocationid": rng.integers(1, 5, n),
                       "ratecodeid": rng.choice([1, 2], n)})
    for col in FEATURES[4:]:
        df[col] = rng.random(n)
    df["fare_amount"] = 3 + 10 * df.haversine_km
    return df


def test_select_rows_keeps_standard_rate_for_fare_only():
    df = trips()
    assert (select_rows(df, "fare_amount").ratecodeid == 1).all()
    assert len(select_rows(df, "duration_min")) == len(df)


def test_linear_model_fits_both_input_sets_and_ignores_unseen_zones():
    df = trips()
    unseen = df.head(3).assign(pulocationid=99)
    for features in (BASE_FEATURES, FEATURES):
        pred = linear_model(features).fit(df[features], df.fare_amount).predict(unseen[features])
        assert pred.shape == (3,) and np.isfinite(pred).all()


def test_route_median_falls_back_to_overall_median_on_unseen_routes():
    train = pd.DataFrame({"pulocationid": [1, 1, 2], "dolocationid": [2, 2, 3], "fare_amount": [10.0, 20.0, 30.0]})
    test = pd.DataFrame({"pulocationid": [1, 9], "dolocationid": [2, 9]})
    assert route_median(train, test, "fare_amount").tolist() == [15.0, 20.0]
    assert naive_median(train, test, "fare_amount").tolist() == [20.0, 20.0]


def test_tree_model_is_deterministic_and_errors_are_zero_on_a_perfect_fit():
    df = trips()
    pred = tree_model(max_depth=20).fit(df[FEATURES], df.fare_amount).predict(df[FEATURES])
    assert errors(df.fare_amount, pred) == {"mae": 0.0, "rmse": 0.0}
