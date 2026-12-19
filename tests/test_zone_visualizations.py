import json
from pathlib import Path
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import pytest
from shapely.geometry import box

from src.visualization.nyc_maps import (
    aggregate_zone_metrics,
    load_zone_geometries,
    plot_borough_fare_duration,
    plot_hourly_fare_duration,
    plot_nyc_choropleth_pair,
    plot_single_fare_map,
    plot_top_zones_ranking,
    prepare_trip_metrics,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _synthetic_trips() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "tpep_pickup_datetime": [
                "2022-05-10 08:15:00",  # valid weekday
                "2022-05-10 17:30:00",  # valid weekday rush
                "2022-05-14 22:00:00",  # valid weekend
                "2022-05-14 14:00:00",  # valid weekend, JFK rate 2
                "2022-04-30 23:55:00",  # dropped: wrong month
                "2022-05-12 10:00:00",  # dropped: zone 264
                "2022-05-12 10:00:00",  # dropped: negative fare
                "2022-05-12 10:00:00",  # dropped: duration > 180 min
            ],
            "tpep_dropoff_datetime": [
                "2022-05-10 08:25:00",
                "2022-05-10 17:50:00",
                "2022-05-14 22:30:00",
                "2022-05-14 14:50:00",
                "2022-05-01 00:05:00",
                "2022-05-12 10:15:00",
                "2022-05-12 10:10:00",
                "2022-05-12 14:00:00",
            ],
            "PULocationID": [161, 161, 132, 132, 161, 264, 161, 161],
            "DOLocationID": [230, 237, 161, 161, 230, 161, 230, 230],
            "RatecodeID": [1, 1, 1, 2, 1, 1, 1, 1],
            "fare_amount": [10.0, 16.0, 30.0, 52.0, 10.0, 10.0, -5.0, 20.0],
            "total_amount": [14.0, 20.0, 35.0, 60.0, 14.0, 14.0, -5.0, 25.0],
        }
    )


def _synthetic_zones_and_lookup():
    zones = gpd.GeoDataFrame(
        {
            "locationid": [132, 138, 161, 230],
            "Borough": ["Queens", "Queens", "Manhattan", "Manhattan"],
            "Zone": ["JFK Airport", "LaGuardia Airport", "Midtown Center", "Times Sq/Theatre District"],
            "service_zone": ["Airports", "Airports", "Yellow Zone", "Yellow Zone"],
            "geometry": [
                box(1030000, 175000, 1045000, 185000),
                box(1020000, 215000, 1030000, 225000),
                box(985000, 210000, 995000, 220000),
                box(980000, 210000, 985000, 220000),
            ],
        },
        crs="EPSG:2263",
    )
    lookup = pd.DataFrame(
        {
            "LocationID": [132, 138, 161, 230],
            "Borough": ["Queens", "Queens", "Manhattan", "Manhattan"],
            "Zone": ["JFK Airport", "LaGuardia Airport", "Midtown Center", "Times Sq/Theatre District"],
            "service_zone": ["Airports", "Airports", "Yellow Zone", "Yellow Zone"],
        }
    )
    return zones, lookup


def test_prepare_trip_metrics_filters_and_standard_rate():
    raw = _synthetic_trips()
    orig_columns = list(raw.columns)
    trips = prepare_trip_metrics(raw, month="2022-05", standard_rate_only=False)

    # Caller's DataFrame must not be mutated.
    assert list(raw.columns) == orig_columns
    assert "duration_min" not in raw.columns

    assert len(trips) == 4
    assert list(trips["duration_min"]) == pytest.approx([10.0, 20.0, 30.0, 50.0])
    assert list(trips["pickup_hour"]) == [8, 17, 22, 14]
    assert list(trips["is_weekend"]) == [False, False, True, True]

    std_trips = prepare_trip_metrics(raw, month="2022-05", standard_rate_only=True)
    assert len(std_trips) == 3
    assert (std_trips["ratecodeid"] == 1).all()


def test_prepare_trip_metrics_boundary_and_edge_cases():
    df = pd.DataFrame(
        {
            "tpep_pickup_datetime": [
                "2022-05-01 00:00:00",  # keep: exact upper fare=500 & duration=180
                "2022-05-01 00:00:00",  # drop: fare=0
                "2022-05-01 00:00:00",  # drop: fare=500.01
                "2022-05-01 00:00:00",  # drop: duration=0
                "2022-05-01 00:00:00",  # drop: duration=180.01
                "2022-05-01 00:00:00",  # drop: total_amount=0
                "2022-05-01 00:00:00",  # drop: pulocationid=0
                "2022-05-01 00:00:00",  # drop: dolocationid=265
                "not-a-timestamp",      # drop: invalid pickup
                "2022-06-01 12:00:00",  # kept only when month=None
            ],
            "tpep_dropoff_datetime": [
                "2022-05-01 03:00:00",
                "2022-05-01 00:10:00",
                "2022-05-01 00:10:00",
                "2022-05-01 00:00:00",
                "2022-05-01 03:00:01",
                "2022-05-01 00:10:00",
                "2022-05-01 00:10:00",
                "2022-05-01 00:10:00",
                "2022-05-01 00:10:00",
                "2022-06-01 12:15:00",
            ],
            "PULocationID": [1, 10, 10, 10, 10, 10, 0, 10, 10, 10],
            "DOLocationID": [263, 20, 20, 20, 20, 20, 20, 265, 20, 20],
            "RatecodeID": [1] * 10,
            "fare_amount": [500.0, 0.0, 500.01, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 12.0],
            "total_amount": [505.0, 5.0, 505.0, 15.0, 15.0, 0.0, 15.0, 15.0, 15.0, 15.0],
        }
    )

    may_only = prepare_trip_metrics(df, month="2022-05")
    assert len(may_only) == 1
    assert may_only["fare_amount"].iloc[0] == pytest.approx(500.0)
    assert may_only["duration_min"].iloc[0] == pytest.approx(180.0)

    all_months = prepare_trip_metrics(df, month=None)
    assert len(all_months) == 2


def test_aggregate_zone_metrics_stats_thresholds_and_dropoff():
    trips = prepare_trip_metrics(_synthetic_trips(), month="2022-05")
    pu_stats = aggregate_zone_metrics(trips, group_col="pulocationid", min_trips=2)
    assert set(pu_stats["locationid"]) == {132, 161}

    midtown = pu_stats.loc[pu_stats["locationid"] == 161].iloc[0]
    assert midtown["trip_count"] == 2
    assert midtown["mean_fare"] == pytest.approx(13.0)
    assert midtown["median_fare"] == pytest.approx(13.0)
    assert midtown["mean_duration_min"] == pytest.approx(15.0)
    assert midtown["median_duration_min"] == pytest.approx(15.0)
    assert bool(midtown["meets_min_trips"]) is True

    do_stats = aggregate_zone_metrics(trips, group_col="dolocationid", min_trips=2)
    assert do_stats.iloc[0]["locationid"] == 161
    assert do_stats.iloc[0]["trip_count"] == 2
    assert bool(do_stats.loc[do_stats["locationid"] == 230, "meets_min_trips"].iloc[0]) is False


def test_plot_invalid_stat_raises():
    trips = prepare_trip_metrics(_synthetic_trips(), month="2022-05")
    stats = aggregate_zone_metrics(trips, group_col="pulocationid", min_trips=1)
    zones, _ = _synthetic_zones_and_lookup()

    with pytest.raises(ValueError, match="stat must be"):
        plot_nyc_choropleth_pair(zones, stats, stat="p95")
    with pytest.raises(ValueError, match="stat must be"):
        plot_single_fare_map(zones, stats, stat="mode")


def test_plotting_functions_return_figures_and_handle_edge_cases():
    trips = prepare_trip_metrics(_synthetic_trips(), month="2022-05")
    stats = aggregate_zone_metrics(trips, group_col="pulocationid", min_trips=1)
    zones, lookup = _synthetic_zones_and_lookup()

    # Standard charts
    fig1, _ = plot_nyc_choropleth_pair(zones, stats, stat="mean", min_trips=1)
    fig2, _ = plot_single_fare_map(zones, stats, stat="median", min_trips=1)
    fig3, _ = plot_borough_fare_duration(trips, lookup)
    fig4, _ = plot_top_zones_ranking(stats, lookup, top_n=4)
    fig5, _ = plot_hourly_fare_duration(trips)

    # Constant-value map (vmin == vmax) & no qualified zones for top ranking
    single_zone_stats = stats.iloc[[0]].copy()
    single_zone_stats["meets_min_trips"] = False
    fig6, _ = plot_single_fare_map(zones, single_zone_stats, stat="mean", min_trips=1)
    fig7, _ = plot_top_zones_ranking(single_zone_stats, lookup, top_n=3)

    # Empty borough match (only Unknown borough) must not crash
    unknown_lookup = lookup.assign(Borough="Unknown")
    fig8, _ = plot_borough_fare_duration(trips, unknown_lookup)

    for fig in (fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8):
        assert fig is not None
        assert len(fig.axes) >= 1
        plt.close(fig)


def test_load_zone_geometries_from_local_zip(tmp_path):
    # Create a multipart shapefile (two polygons sharing LocationID=161) in EPSG:4326
    gdf = gpd.GeoDataFrame(
        {
            "LocationID": [161, 161, 132],
            "geometry": [
                box(-73.99, 40.75, -73.98, 40.76),
                box(-73.98, 40.75, -73.97, 40.76),
                box(-73.80, 40.63, -73.76, 40.66),
            ],
        },
        crs="EPSG:4326",
    )
    shp_dir = tmp_path / "shp"
    shp_dir.mkdir()
    gdf.to_file(shp_dir / "taxi_zones.shp")

    zip_path = tmp_path / "taxi_zones.zip"
    with ZipFile(zip_path, "w") as zf:
        for file_path in shp_dir.iterdir():
            zf.write(file_path, arcname=file_path.name)

    lookup_path = tmp_path / "lookup.csv"
    pd.DataFrame(
        {
            "LocationID": [132, 161],
            "Borough": ["Queens", "Manhattan"],
            "Zone": ["JFK Airport", "Midtown Center"],
            "service_zone": ["Airports", "Yellow Zone"],
        }
    ).to_csv(lookup_path, index=False)

    loaded = load_zone_geometries(zip_path=zip_path, lookup_path=lookup_path)
    assert len(loaded) == 2  # multipart 161 dissolved into one row
    assert loaded.crs.to_epsg() == 2263
    assert list(loaded["locationid"]) == [132, 161]
    assert loaded.loc[loaded["locationid"] == 161, "Zone"].iloc[0] == "Midtown Center"

    bad_zip = tmp_path / "empty.zip"
    with ZipFile(bad_zip, "w"):
        pass
    with pytest.raises(ValueError, match="exactly one shapefile"):
        load_zone_geometries(zip_path=bad_zip, lookup_path=lookup_path)


def test_v3_notebook_structure_and_cleared_outputs():
    nb_path = REPO_ROOT / "notebooks/03_lm_nyc_zone_maps.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 6
    all_source = "\n".join("".join(c["source"]) for c in code_cells)
    assert "from src.visualization import" in all_source
    assert "columns=REQUIRED_COLS" in all_source
    for cell in code_cells:
        assert cell.get("outputs") == []
        assert cell.get("execution_count") is None
