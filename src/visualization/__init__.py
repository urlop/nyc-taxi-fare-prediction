"""Spatial and aggregate visualizations for NYC Yellow Taxi zones (task V3)."""

from src.visualization.nyc_maps import (
    aggregate_zone_metrics,
    load_raw_trips,
    load_zone_geometries,
    plot_borough_fare_duration,
    plot_hourly_fare_duration,
    plot_model_vs_reference,
    plot_nyc_choropleth_pair,
    plot_single_fare_map,
    plot_top_zones_ranking,
    plot_trip_map,
    prepare_trip_metrics,
)

__all__ = [
    "aggregate_zone_metrics",
    "load_raw_trips",
    "load_zone_geometries",
    "plot_borough_fare_duration",
    "plot_hourly_fare_duration",
    "plot_model_vs_reference",
    "plot_nyc_choropleth_pair",
    "plot_single_fare_map",
    "plot_top_zones_ranking",
    "plot_trip_map",
    "prepare_trip_metrics",
]
