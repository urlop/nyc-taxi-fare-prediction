import json

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.tree import DecisionTreeRegressor

from src.demo.cases import CASES, cases
from src.demo.estimator import DemoEstimator, missing_files, time_inputs
from src.demo.route_reference import build_route_reference
from src.models.baseline_data import FEATURES


def make_estimator(tmp_path, with_models=True):
    zones = pd.DataFrame({"Borough": ["Manhattan", "Queens", "Manhattan", "Unknown", "Queens"],
                          "Zone": ["Midtown", "JFK Airport", "Corona", "NV", "Corona"]},
                         index=pd.Index([1, 2, 3, 264, 4], name="LocationID"))
    centroids = pd.DataFrame({"latitude": [40.75, 40.64, 40.74, 40.0, 40.74], "longitude": [-73.98, -73.78, -73.85, -74.0, -73.86]},
                             index=pd.Index([1, 2, 3, 264, 4], name="locationid"))
    pairs = pd.MultiIndex.from_product([[1, 2, 3], [1, 2, 3]], names=["pulocationid", "dolocationid"])
    distances = pd.DataFrame({"haversine_km": np.arange(9, dtype=float)}, index=pairs)
    reference = pd.DataFrame({"pulocationid": [2, 1, 1], "dolocationid": [1, 2, 3], "ref_fare": [52.0, 30.0, np.nan],
                              "ref_fare_low": [52.0, 25.0, np.nan], "ref_fare_high": [52.0, 35.0, np.nan],
                              "ref_basis": ["flat fare", "median fare", "median fare"], "ref_trips": [100, 40, 0],
                              "ref_duration": [50.0, 30.0, 12.0]})
    if with_models:   # a tree that depends on the hour and the weekday only, saved as the tuned tree
        rng = np.random.default_rng(0)
        X = pd.DataFrame({c: rng.random(200) for c in FEATURES})
        X["hour"], X["weekday"] = rng.integers(0, 24, 200), rng.integers(0, 7, 200)
        for target in ["fare_amount", "duration_min"]:
            model = DecisionTreeRegressor(max_depth=6, random_state=0).fit(X, X.hour + 10 * X.weekday)
            path = tmp_path / f"models/tree/tree_tuned_{target}.joblib"
            path.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(model, path)
        meta = {f"tree_tuned_{t}": {"test_metrics": {"mae": m, "rmse": 2 * m}} for t, m in [("fare_amount", 1.5), ("duration_min", 3.5)]}
        (tmp_path / "models/tree/metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    return DemoEstimator(zones, centroids, distances, reference, root=tmp_path)


def trip(origin, destination, when):
    return pd.DataFrame({"origin": [origin], "destination": [destination], "when": [when]})


def test_time_inputs_gives_hour_and_weekday_with_monday_as_zero():
    hour, weekday = time_inputs(["2022-05-26 17:30", "2022-05-30 00:05", "2022-05-29 23:59"])   # Thu, Mon, Sun
    assert hour.tolist() == [17, 0, 23] and weekday.tolist() == [3, 0, 6]
    assert [a.tolist() for a in time_inputs("2022-05-26 17:30")] == [[17], [3]]
    assert [a.tolist() for a in time_inputs(pd.Timestamp("2022-05-30 08:00"))] == [[8], [0]]


def test_two_dates_with_the_same_weekday_and_hour_give_the_same_inputs_and_estimate(tmp_path):
    est = make_estimator(tmp_path)
    a, b = trip("Midtown", "JFK Airport", "2022-05-26 17:30"), trip("Midtown", "JFK Airport", "2022-06-09 17:30")   # both Thursday
    assert est.build_inputs(a).equals(est.build_inputs(b))
    assert est.estimate("tree_tuned", a).equals(est.estimate("tree_tuned", b))


def test_changing_the_weekday_changes_the_model_input_and_the_estimate(tmp_path):
    est = make_estimator(tmp_path)
    thursday, friday = trip("Midtown", "JFK Airport", "2022-05-26 17:30"), trip("Midtown", "JFK Airport", "2022-05-27 17:30")
    assert est.build_inputs(thursday).weekday.iloc[0] == 3 and est.build_inputs(friday).weekday.iloc[0] == 4
    assert est.estimate("tree_tuned", thursday).fare.iloc[0] != est.estimate("tree_tuned", friday).fare.iloc[0]


def test_model_inputs_have_the_nine_features_and_no_date(tmp_path):
    est = make_estimator(tmp_path)
    X = est.build_inputs(trip("midtown", "JFK Airport", "2022-05-26 17:30"))   # zone names ignore case
    assert list(X.columns) == FEATURES and not any("date" in c or "time" in c for c in X.columns)
    assert X.iloc[0].to_dict() == {"hour": 17, "weekday": 3, "pulocationid": 1, "dolocationid": 2,
                                   "pickup_latitude": 40.75, "pickup_longitude": -73.98,
                                   "dropoff_latitude": 40.64, "dropoff_longitude": -73.78, "haversine_km": 1.0}


def test_zone_names_skip_unknown_and_duplicated_names_and_ambiguous_names_raise(tmp_path):
    est = make_estimator(tmp_path)
    assert est.zone_names() == ["JFK Airport", "Midtown"]   # Corona is in two zones, NV is unknown
    assert est.zone_id(2) == 2 and est.zone_id("JFK airport") == 2
    with pytest.raises(ValueError, match="Corona"):
        est.zone_id("Corona")
    with pytest.raises(ValueError, match="Nowhere"):
        est.zone_id("Nowhere")


def test_available_models_lists_only_the_models_with_both_files(tmp_path):
    assert make_estimator(tmp_path).available_models() == ["tree_tuned"]
    assert make_estimator(tmp_path / "empty", with_models=False).available_models() == []
    (tmp_path / "models/tree/tree_tuned_duration_min.joblib").unlink()
    assert make_estimator(tmp_path, with_models=False).available_models() == []


def test_typical_error_comes_from_the_metadata_of_the_model(tmp_path):
    est = make_estimator(tmp_path)
    assert est.typical_error("tree_tuned", "fare_amount") == 1.5 and est.typical_error("tree_tuned", "duration_min") == 3.5
    assert est.typical_error("lightgbm", "fare_amount") is None   # no metrics file


def test_reference_of_a_route(tmp_path):
    est = make_estimator(tmp_path)
    assert est.reference("JFK Airport", "Midtown") == {"ref_fare": 52.0, "ref_fare_low": 52.0, "ref_fare_high": 52.0,
                                                       "ref_basis": "flat fare", "ref_trips": 100, "ref_duration": 50.0}
    assert np.isnan(est.reference("Midtown", 3)["ref_fare"])   # route with trips but no usable fare
    assert est.reference("Midtown", "Midtown") is None   # no real trips on the route


def test_missing_files_are_reported(tmp_path):
    assert len(missing_files(tmp_path)) == 4
    with pytest.raises(FileNotFoundError, match="Missing files"):
        DemoEstimator.from_files(tmp_path)


def test_build_route_reference_uses_flat_fares_on_flat_routes_and_standard_fares_elsewhere():
    trips = pd.DataFrame({
        "pulocationid": [1, 1, 1, 2, 2, 2, 2, 3],
        "dolocationid": [2, 2, 2, 1, 1, 1, 1, 3],
        "ratecodeid":   [2, 2, 1, 1, 1, 1, 3, 3],
        "fare_amount":  [52.0, 52.0, 30.0, 10.0, 12.0, 14.0, 99.0, 70.0],
        "duration_min": [50.0, 54.0, 40.0, 5.0, 7.0, 9.0, 60.0, 80.0]})
    table = build_route_reference(trips).set_index(["pulocationid", "dolocationid"])
    flat, standard, only_other = table.loc[(1, 2)], table.loc[(2, 1)], table.loc[(3, 3)]
    assert (flat.ref_basis, flat.ref_fare, flat.ref_trips, flat.ref_duration) == ("flat fare", 52.0, 2, 50.0)
    assert (standard.ref_basis, standard.ref_fare, standard.ref_fare_low, standard.ref_fare_high, standard.ref_trips) == ("median fare", 12.0, 11.0, 13.0, 3)
    assert standard.ref_duration == 8.0   # the median of 5, 7, 9 and 60: the duration counts every trip of the route
    assert np.isnan(only_other.ref_fare) and only_other.ref_trips == 0


def test_demo_cases_cover_the_eight_cases_of_the_docs():
    assert list(CASES.index) == list(range(1, 9)) and list(cases([1, 2, 5, 7, 8]).index) == [1, 2, 5, 7, 8]
    assert pd.to_datetime(CASES.when).between("2022-05-25", "2022-06-01", inclusive="left").all()   # the test week
