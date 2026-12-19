import matplotlib

matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import pytest
from shapely.geometry import box

from src.visualization.nyc_maps import (
    aggregate_zone_metrics,
    plot_borough_fare_duration,
    plot_hourly_fare_duration,
    plot_nyc_choropleth_pair,
    plot_single_fare_map,
    plot_top_zones_ranking,
    prepare_trip_metrics,
)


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
    trips = prepare_trip_metrics(raw, month="2022-05", standard_rate_only=False)
    assert len(trips) == 4
    assert list(trips["duration_min"]) == pytest.approx([10.0, 20.0, 30.0, 50.0])
    assert list(trips["is_weekend"]) == [False, False, True, True]

    std_trips = prepare_trip_metrics(raw, month="2022-05", standard_rate_only=True)
    assert len(std_trips) == 3
    assert (std_trips["ratecodeid"] == 1).all()


def test_aggregate_zone_metrics():
    trips = prepare_trip_metrics(_synthetic_trips(), month="2022-05")
    stats = aggregate_zone_metrics(trips, group_col="pulocationid", min_trips=2)
    assert set(stats["locationid"]) == {132, 161}

    midtown = stats.loc[stats["locationid"] == 161].iloc[0]
    assert midtown["trip_count"] == 2
    assert midtown["mean_fare"] == pytest.approx(13.0)
    assert midtown["median_duration_min"] == pytest.approx(15.0)
    assert bool(midtown["meets_min_trips"]) is True


def test_plotting_functions_return_figures():
    trips = prepare_trip_metrics(_synthetic_trips(), month="2022-05")
    stats = aggregate_zone_metrics(trips, group_col="pulocationid", min_trips=1)
    zones, lookup = _synthetic_zones_and_lookup()

    fig1, _ = plot_nyc_choropleth_pair(zones, stats, stat="mean", min_trips=1)
    fig2, _ = plot_single_fare_map(zones, stats, stat="median", min_trips=1)
    fig3, _ = plot_borough_fare_duration(trips, lookup)
    fig4, _ = plot_top_zones_ranking(stats, lookup, top_n=4)
    fig5, _ = plot_hourly_fare_duration(trips)

    for fig in (fig1, fig2, fig3, fig4, fig5):
        assert fig is not None
        assert len(fig.axes) >= 1
        plt.close(fig)
