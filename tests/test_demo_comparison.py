import matplotlib

matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import box

from src.demo.comparison import compare_trips
from src.visualization import plot_model_vs_reference, plot_trip_map
from tests.test_demo_estimator import make_estimator


def trips(*pairs):
    return pd.DataFrame([{"origin": a, "destination": b, "when": "2022-05-26 17:30"} for a, b in pairs])


def test_flat_fare_applies_between_jfk_and_manhattan_in_both_directions(tmp_path):
    est = make_estimator(tmp_path, with_models=False)
    est.zones = pd.DataFrame({"Borough": ["Manhattan", "Queens", "Queens"],
                              "Zone": ["Midtown", "JFK Airport", "Corona"]}, index=[1, 132, 3])
    assert est.flat_fare(132, 1) == 52.0
    assert est.flat_fare("Midtown", "JFK Airport") == 52.0
    assert est.flat_fare(132, 3) is None
    assert est.flat_fare(1, 3) is None
    assert est.flat_fare(132, 132) is None


def test_compare_trips_shows_the_model_estimate_next_to_the_reference(tmp_path):
    est = make_estimator(tmp_path)
    data = trips(("Midtown", "JFK Airport"), (3, 3))   # the second route has no real trips
    table = compare_trips(est, data, model="tree_tuned")
    model = est.estimate("tree_tuned", data)
    assert np.allclose(table.fare, model.fare) and (table.fare_source == "model").all()
    assert np.isclose(table.fare_diff[0], model.fare[0] - 30.0)
    assert np.isclose(table.fare_high[0], model.fare[0] + 1.5)
    assert np.isnan(table.ref_fare[1]) and table.ref_trips[1] == 0


def test_compare_trips_shows_the_flat_fare_without_a_range(tmp_path):
    est = make_estimator(tmp_path)
    est.flat_fare = lambda origin, destination: 52.0
    row = compare_trips(est, trips((2, 1)), model="tree_tuned").iloc[0]
    assert row.fare == row.fare_low == row.fare_high == 52.0
    assert row.fare_source == "flat fare rule" and row.fare_diff == 0


def test_trip_map_and_bars_draw_one_panel_and_one_group_per_trip():
    zones = gpd.GeoDataFrame({"locationid": [1, 2]}, geometry=[box(0, 0, 1000, 1000), box(5000, 0, 6000, 1000)],
                             crs=2263)
    table = pd.DataFrame({"origin_id": [1, 1], "destination_id": [2, 1], "fare": [10.0, 5.0],
                          "ref_fare": [11.0, np.nan]}, index=[1, 2])
    fig, axes = plot_trip_map(zones, table, titles=["a", "b"])
    assert [ax.get_title() for ax in axes.flat] == ["a", "b"]
    plt.close(fig)
    fig, ax = plot_model_vs_reference(table, "fare", "ref_fare", "USD", "Fare")
    assert len(ax.patches) == 4
    plt.close(fig)
