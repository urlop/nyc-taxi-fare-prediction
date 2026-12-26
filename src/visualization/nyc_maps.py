"""NYC taxi zone choropleths and fare/duration visualizations (task V3)."""

from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SHAPEFILE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip"
DEFAULT_SHAPEFILE = ROOT / "data/raw/taxi_zones.zip"
DEFAULT_LOOKUP = ROOT / "data/raw/taxi_zone_lookup.csv"

# Consistent visual palette aligned with the project presentation deck.
NAVY = "#1F4E79"
BLUE = "#2E75B6"
TEAL = "#2A9D8F"
AMBER = "#E07A2F"
GRAY_MISSING = "#E5E7EB"
BOROUGH_COLORS = {
    "Manhattan": NAVY,
    "Queens": AMBER,
    "Brooklyn": TEAL,
    "Bronx": "#6C757D",
    "Staten Island": "#94A3B8",
    "EWR": "#B91C1C",
}
# Same colors as the route map of the web demo (app/map), so both demos look alike.
PICKUP_GOLD = "#f2ba12"
DROPOFF_TEAL = "#128978"
INK = "#132d2a"
MODEL_BLUE = "#2a78d6"
REFERENCE_ORANGE = "#eb6834"
RAW_TRIPS_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2022-05.parquet"
RAW_TRIPS = ROOT / "data/raw/yellow_tripdata_2022-05.parquet"
RAW_COLUMNS = [
    "tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID", "DOLocationID",
    "RatecodeID", "fare_amount", "total_amount",
]
KEY_LANDMARKS = [
    (132, "JFK\n(132)", (18000, -14000)),
    (138, "LGA\n(138)", (18000, 14000)),
    (230, "Times Sq /\nMidtown (230)", (-44000, 10000)),
]


def load_zone_geometries(
    zip_path: str | Path | None = None,
    lookup_path: str | Path | None = None,
) -> gpd.GeoDataFrame:
    """Load dissolved TLC taxi zone polygons (EPSG:2263) merged with lookup metadata."""
    archive = Path(zip_path) if zip_path is not None else DEFAULT_SHAPEFILE
    lookup_file = Path(lookup_path) if lookup_path is not None else DEFAULT_LOOKUP

    if not archive.exists():
        archive.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(SHAPEFILE_URL, timeout=60) as response:
            content = response.read()
        tmp = archive.with_suffix(".zip.part")
        tmp.write_bytes(content)
        tmp.replace(archive)

    with ZipFile(archive) as zipped:
        shapes = [name for name in zipped.namelist() if name.endswith(".shp")]
    if len(shapes) != 1:
        raise ValueError("Expected exactly one shapefile in the TLC archive")

    zones = gpd.read_file(f"zip://{archive.as_posix()}!{shapes[0]}")
    zones = zones[["LocationID", "geometry"]].dissolve(by="LocationID").reset_index()
    zones = zones.to_crs(epsg=2263).rename(columns={"LocationID": "locationid"})
    zones["locationid"] = zones["locationid"].astype(int)

    lookup = pd.read_csv(lookup_file).rename(columns={"LocationID": "locationid"})
    lookup["locationid"] = lookup["locationid"].astype(int)
    zones = zones.merge(lookup[["locationid", "Borough", "Zone", "service_zone"]], on="locationid", how="left")
    return zones.sort_values("locationid").reset_index(drop=True)


def prepare_trip_metrics(
    df: pd.DataFrame,
    month: str | None = "2022-05",
    standard_rate_only: bool = False,
) -> pd.DataFrame:
    """Clean and enrich raw TLC trips for zone-level fare and duration visualizations."""
    raw = df.rename(columns={c: c.lower() for c in df.columns}, copy=False)

    pickup = pd.to_datetime(raw["tpep_pickup_datetime"], errors="coerce")
    dropoff = pd.to_datetime(raw["tpep_dropoff_datetime"], errors="coerce")
    duration_min = (dropoff - pickup).dt.total_seconds() / 60.0

    mask = (
        pickup.notna()
        & dropoff.notna()
        & raw["pulocationid"].between(1, 263)
        & raw["dolocationid"].between(1, 263)
        & raw["fare_amount"].gt(0)
        & raw["fare_amount"].le(500)
        & duration_min.gt(0)
        & duration_min.le(180)
        & raw["total_amount"].gt(0)
    )
    if month is not None:
        year_str, mon_str = month.split("-", 1)
        mask &= pickup.dt.year.eq(int(year_str)) & pickup.dt.month.eq(int(mon_str))
    if standard_rate_only:
        mask &= raw["ratecodeid"].eq(1)

    trips = raw.loc[mask].copy()
    filtered_pickup = pickup.loc[mask]
    trips["tpep_pickup_datetime"] = filtered_pickup
    trips["tpep_dropoff_datetime"] = dropoff.loc[mask]
    trips["duration_min"] = duration_min.loc[mask]
    trips["pickup_hour"] = filtered_pickup.dt.hour.astype(int)
    trips["is_weekend"] = filtered_pickup.dt.dayofweek >= 5
    return trips


def aggregate_zone_metrics(
    trips: pd.DataFrame,
    group_col: str = "pulocationid",
    min_trips: int = 30,
) -> pd.DataFrame:
    """Aggregate trip count, fare, and duration statistics per taxi zone."""
    stats = (
        trips.groupby(group_col, as_index=False)
        .agg(
            trip_count=("fare_amount", "size"),
            mean_fare=("fare_amount", "mean"),
            median_fare=("fare_amount", "median"),
            mean_duration_min=("duration_min", "mean"),
            median_duration_min=("duration_min", "median"),
        )
        .rename(columns={group_col: "locationid"})
    )
    stats["locationid"] = stats["locationid"].astype(int)
    stats["meets_min_trips"] = stats["trip_count"] >= min_trips
    return stats.sort_values("trip_count", ascending=False).reset_index(drop=True)


def _add_landmark_callouts(ax, merged: gpd.GeoDataFrame, fontsize: int = 8) -> None:
    """Annotate major airports and Midtown on an NYC zone map in EPSG:2263."""
    centroids = merged.set_index("locationid").geometry.centroid
    for loc_id, label, (dx, dy) in KEY_LANDMARKS:
        if loc_id not in centroids.index:
            continue
        pt = centroids.loc[loc_id]
        ax.annotate(
            label,
            xy=(pt.x, pt.y),
            xytext=(pt.x + dx, pt.y + dy),
            fontsize=fontsize,
            fontweight="bold",
            color="#111827",
            ha="center",
            va="center",
            bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": NAVY, "alpha": 0.9, "lw": 0.8},
            arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 0.9, "shrinkA": 2, "shrinkB": 2},
        )


def _prepare_map_gdf(
    zones_gdf: gpd.GeoDataFrame,
    zone_stats: pd.DataFrame,
    min_trips: int,
) -> gpd.GeoDataFrame:
    merged = zones_gdf.merge(zone_stats, on="locationid", how="left")
    merged["display_ok"] = merged["trip_count"].fillna(0) >= min_trips
    return merged


def plot_nyc_choropleth_pair(
    zones_gdf: gpd.GeoDataFrame,
    zone_stats: pd.DataFrame,
    stat: str = "mean",
    min_trips: int = 30,
):
    """Plot side-by-side NYC choropleths for fare (USD) and duration (min) by zone."""
    if stat not in {"mean", "median"}:
        raise ValueError("stat must be 'mean' or 'median'")

    merged = _prepare_map_gdf(zones_gdf, zone_stats, min_trips=min_trips)
    fare_col = f"{stat}_fare"
    dur_col = f"{stat}_duration_min"
    stat_label = "Average" if stat == "mean" else "Median"

    fig, axes = plt.subplots(1, 2, figsize=(14, 6.8), dpi=130)
    fig.patch.set_facecolor("white")

    panels = [
        (axes[0], fare_col, "YlGnBu", f"{stat_label} Fare by Pickup Zone (USD)", "USD ($)"),
        (axes[1], dur_col, "OrRd", f"{stat_label} Duration by Pickup Zone (min)", "Minutes"),
    ]
    for ax, col, cmap, title, cbar_label in panels:
        valid = merged.loc[merged["display_ok"] & merged[col].notna()]
        merged.plot(ax=ax, color=GRAY_MISSING, edgecolor="#CBD5E1", linewidth=0.3)
        if not valid.empty:
            vmin = float(valid[col].quantile(0.02))
            vmax = float(valid[col].quantile(0.98))
            if vmin == vmax:
                vmin, vmax = max(0.0, vmin - 1.0), vmax + 1.0
            valid.plot(
                column=col,
                ax=ax,
                cmap=cmap,
                vmin=vmin,
                vmax=vmax,
                edgecolor="#64748B",
                linewidth=0.25,
                legend=True,
                legend_kwds={"label": cbar_label, "shrink": 0.65, "pad": 0.02},
            )
        _add_landmark_callouts(ax, merged, fontsize=7.5)
        ax.set_title(title, fontsize=12, fontweight="bold", color=NAVY, pad=10)
        ax.set_axis_off()

    fig.suptitle(
        f"NYC Yellow Taxi — {stat_label} Fare and Duration by Pickup Zone (zones with >= {min_trips} trips)",
        fontsize=14,
        fontweight="bold",
        color="#111827",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    return fig, axes


def plot_single_fare_map(
    zones_gdf: gpd.GeoDataFrame,
    zone_stats: pd.DataFrame,
    stat: str = "mean",
    min_trips: int = 30,
    title: str | None = None,
):
    """Plot a single high-readability NYC choropleth for fare (USD) by pickup zone."""
    if stat not in {"mean", "median"}:
        raise ValueError("stat must be 'mean' or 'median'")

    merged = _prepare_map_gdf(zones_gdf, zone_stats, min_trips=min_trips)
    col = f"{stat}_fare"
    stat_label = "Average" if stat == "mean" else "Median"

    fig, ax = plt.subplots(1, 1, figsize=(6.2, 5.6), dpi=200)
    fig.patch.set_facecolor("white")

    valid = merged.loc[merged["display_ok"] & merged[col].notna()]
    merged.plot(ax=ax, color=GRAY_MISSING, edgecolor="#CBD5E1", linewidth=0.35)
    if not valid.empty:
        vmin = float(valid[col].quantile(0.02))
        vmax = float(valid[col].quantile(0.98))
        if vmin == vmax:
            vmin, vmax = max(0.0, vmin - 1.0), vmax + 1.0
        valid.plot(
            column=col,
            ax=ax,
            cmap="YlGnBu",
            vmin=vmin,
            vmax=vmax,
            edgecolor="#475569",
            linewidth=0.25,
            legend=True,
            legend_kwds={"label": f"{stat_label} Fare (USD)", "shrink": 0.68, "pad": 0.015},
        )
    _add_landmark_callouts(ax, merged, fontsize=8.5)
    ax.set_title(
        title or f"{stat_label} Pickup-Zone Fare (May 2022)",
        fontsize=12.5,
        fontweight="bold",
        color=NAVY,
        pad=8,
    )
    ax.set_axis_off()
    fig.text(
        0.46,
        0.015,
        f"Gray: < {min_trips} trips or no data  ·  Color scale clipped to 2nd–98th percentile",
        fontsize=7.5,
        color="#64748B",
        ha="center",
        va="bottom",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    return fig, ax


def plot_borough_fare_duration(trips: pd.DataFrame, lookup_df: pd.DataFrame):
    """Plot average and median fare & duration by pickup borough with trip shares."""
    lookup = lookup_df.rename(columns={"LocationID": "pulocationid"})[["pulocationid", "Borough"]]
    merged = trips.merge(lookup, on="pulocationid", how="left")
    merged = merged.loc[merged["Borough"].notna() & (merged["Borough"] != "Unknown")]

    summary = (
        merged.groupby("Borough", as_index=False)
        .agg(
            trip_count=("fare_amount", "size"),
            mean_fare=("fare_amount", "mean"),
            median_fare=("fare_amount", "median"),
            mean_duration=("duration_min", "mean"),
            median_duration=("duration_min", "median"),
        )
        .sort_values("mean_fare", ascending=True)
    )
    total_trips = max(summary["trip_count"].sum(), 1)
    summary["share_pct"] = 100.0 * summary["trip_count"] / total_trips

    y = np.arange(len(summary))
    height = 0.36
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), dpi=130, sharey=True)
    fig.patch.set_facecolor("white")

    if summary.empty:
        for ax, title in zip(axes, ("Fare by Pickup Borough", "Duration by Pickup Borough")):
            ax.set_title(title, fontsize=12, fontweight="bold", color=NAVY)
            ax.text(0.5, 0.5, "No valid borough trips", transform=ax.transAxes, ha="center", va="center", color="#64748B")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
        fig.suptitle("Fare and Duration by Pickup Borough", fontsize=13.5, fontweight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.93])
        return fig, axes

    # Fare panel
    axes[0].barh(y + height / 2, summary["mean_fare"], height, color=NAVY, label="Mean")
    axes[0].barh(y - height / 2, summary["median_fare"], height, color=BLUE, alpha=0.85, label="Median")
    axes[0].set_xlabel("Fare (USD)")
    axes[0].set_title("Fare by Pickup Borough", fontsize=12, fontweight="bold", color=NAVY)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([f"{b} ({s:.1f}%)" for b, s in zip(summary["Borough"], summary["share_pct"])])
    axes[0].grid(axis="x", linestyle="--", alpha=0.35)
    axes[0].legend(frameon=False, loc="lower right")

    # Duration panel
    axes[1].barh(y + height / 2, summary["mean_duration"], height, color=AMBER, label="Mean")
    axes[1].barh(y - height / 2, summary["median_duration"], height, color="#F4A261", alpha=0.9, label="Median")
    axes[1].set_xlabel("Duration (minutes)")
    axes[1].set_title("Duration by Pickup Borough", fontsize=12, fontweight="bold", color=NAVY)
    axes[1].grid(axis="x", linestyle="--", alpha=0.35)
    axes[1].legend(frameon=False, loc="lower right")

    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle("Fare and Duration by Pickup Borough (share of valid trips in parentheses)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    return fig, axes


def plot_top_zones_ranking(
    zone_stats: pd.DataFrame,
    lookup_df: pd.DataFrame,
    top_n: int = 12,
):
    """Plot top pickup zones by trip volume and by average fare (qualified zones only)."""
    lookup = lookup_df.rename(columns={"LocationID": "locationid"})[["locationid", "Borough", "Zone"]]
    merged = zone_stats.merge(lookup, on="locationid", how="left")
    merged["label"] = merged["Zone"].fillna("Unknown") + " (" + merged["locationid"].astype(str) + ")"

    by_vol = merged.sort_values("trip_count", ascending=False).head(top_n).iloc[::-1]
    qualified = merged.loc[merged["meets_min_trips"]]
    if qualified.empty:
        qualified = merged
    by_fare = qualified.sort_values("mean_fare", ascending=False).head(top_n).iloc[::-1]

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.8), dpi=130)
    fig.patch.set_facecolor("white")

    colors_vol = [BOROUGH_COLORS.get(b, "#64748B") for b in by_vol["Borough"]]
    axes[0].barh(by_vol["label"], by_vol["trip_count"] / 1000.0, color=colors_vol)
    axes[0].set_xlabel("Trips (thousands)")
    axes[0].set_title(f"Top {top_n} Pickup Zones by Volume", fontsize=12, fontweight="bold", color=NAVY)
    axes[0].grid(axis="x", linestyle="--", alpha=0.35)

    colors_fare = [BOROUGH_COLORS.get(b, "#64748B") for b in by_fare["Borough"]]
    axes[1].barh(by_fare["label"], by_fare["mean_fare"], color=colors_fare)
    axes[1].set_xlabel("Average Fare (USD)")
    axes[1].set_title(f"Top {top_n} Pickup Zones by Average Fare", fontsize=12, fontweight="bold", color=NAVY)
    axes[1].grid(axis="x", linestyle="--", alpha=0.35)

    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="y", labelsize=8.5)

    present_boroughs = sorted(set(by_vol["Borough"].dropna()) | set(by_fare["Borough"].dropna()))
    handles = [plt.Rectangle((0, 0), 1, 1, color=BOROUGH_COLORS.get(b, "#64748B")) for b in present_boroughs]
    fig.legend(handles, present_boroughs, loc="lower center", ncol=len(present_boroughs), frameon=False, fontsize=9)
    fig.suptitle("Highest-Volume and Highest-Fare Pickup Zones", fontsize=13.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.05, 1, 0.94])
    return fig, axes


def plot_hourly_fare_duration(trips: pd.DataFrame):
    """Plot average fare and duration across pickup hours (0–23), weekday vs. weekend."""
    hourly = (
        trips.groupby(["is_weekend", "pickup_hour"], as_index=False)
        .agg(
            mean_fare=("fare_amount", "mean"),
            mean_duration=("duration_min", "mean"),
        )
    )

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.6), dpi=130)
    fig.patch.set_facecolor("white")

    styles = [
        (False, "Weekday (Mon–Fri)", NAVY, "-"),
        (True, "Weekend (Sat–Sun)", AMBER, "--"),
    ]
    for flag, label, color, ls in styles:
        sub = hourly.loc[hourly["is_weekend"] == flag].sort_values("pickup_hour")
        if sub.empty:
            continue
        axes[0].plot(sub["pickup_hour"], sub["mean_fare"], label=label, color=color, linestyle=ls, linewidth=2.2, marker="o", markersize=4)
        axes[1].plot(sub["pickup_hour"], sub["mean_duration"], label=label, color=color, linestyle=ls, linewidth=2.2, marker="o", markersize=4)

    for ax in axes:
        ax.axvspan(16, 19, color="#FFF2CC", alpha=0.65, zorder=0, label="PM rush (4–7 PM)")
        ax.set_xticks(range(0, 24, 2))
        ax.set_xlabel("Pickup Hour (local time)")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("Average Fare (USD)")
    axes[0].set_title("Average Fare by Hour of Day", fontsize=12, fontweight="bold", color=NAVY)
    axes[1].set_ylabel("Average Duration (minutes)")
    axes[1].set_title("Average Trip Duration by Hour of Day", fontsize=12, fontweight="bold", color=NAVY)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9.5)
    fig.suptitle("Hourly Fare and Duration Patterns: Weekday vs. Weekend", fontsize=13.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.06, 1, 0.93])
    return fig, axes


def load_raw_trips(path: str | Path = RAW_TRIPS) -> pd.DataFrame:
    """Read the May 2022 columns the zone charts need, downloading the TLC file if it is missing."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(RAW_TRIPS_URL, timeout=120) as response:
            content = response.read()
        tmp = path.with_suffix(".parquet.part")
        tmp.write_bytes(content)
        tmp.replace(path)
    return pd.read_parquet(path, columns=RAW_COLUMNS)


def plot_trip_map(zones_gdf: gpd.GeoDataFrame, trips: pd.DataFrame, titles=None, ncols: int = 4):
    """One map per trip: pickup zone (A), drop-off zone (B) and the straight line between their centroids.

    ``trips`` has the columns ``origin_id`` and ``destination_id``. Each panel zooms to its trip, so short
    and long trips are both readable.
    """
    zones = zones_gdf.set_index("locationid")
    titles = list(titles) if titles is not None else [f"Trip {i}" for i in trips.index]
    ncols = min(ncols, len(trips))
    nrows = int(np.ceil(len(trips) / ncols))
    size = 4.0 if ncols > 1 else 6.0
    fig, axes = plt.subplots(nrows, ncols, figsize=(size * ncols, size * nrows), dpi=110, squeeze=False)
    fig.patch.set_facecolor("white")

    for ax, (_, trip), title in zip(axes.flat, trips.iterrows(), titles):
        a, b = int(trip.origin_id), int(trip.destination_id)
        zones.plot(ax=ax, color="#f3f5f4", edgecolor="#c3cecb", linewidth=0.4)
        zones.loc[[b]].plot(ax=ax, color=DROPOFF_TEAL, alpha=0.45, edgecolor=DROPOFF_TEAL, linewidth=1.2)
        zones.loc[[a]].plot(ax=ax, color=PICKUP_GOLD, alpha=0.55, edgecolor="#00665e", linewidth=1.2)
        start, end = zones.geometry.loc[a].centroid, zones.geometry.loc[b].centroid
        ax.plot([start.x, end.x], [start.y, end.y], color=INK, linewidth=1.6, linestyle="--", zorder=3)
        for point, letter, face, ink, shift in ((start, "A", PICKUP_GOLD, INK, -9), (end, "B", INK, "white", 9)):
            # offset the two markers so that both stay visible on very short trips
            ax.annotate(letter, (point.x, point.y), xytext=(shift, 0), textcoords="offset points", ha="center",
                        va="center", color=ink, fontsize=9, fontweight="bold", zorder=4,
                        bbox={"boxstyle": "circle,pad=0.25", "facecolor": face, "edgecolor": "white", "lw": 1.5})

        minx, miny, maxx, maxy = zones.loc[[a, b]].total_bounds
        half = max(maxx - minx, maxy - miny, 16000) * 0.65  # EPSG:2263 is in feet
        cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
        ax.set_xlim(cx - half, cx + half)
        ax.set_ylim(cy - half, cy + half)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(title, fontsize=10, color=INK)

    for ax in axes.flat[len(trips):]:
        ax.set_axis_off()
    handles = [plt.Rectangle((0, 0), 1, 1, color=PICKUP_GOLD), plt.Rectangle((0, 0), 1, 1, color=DROPOFF_TEAL)]
    fig.legend(handles, ["A: pickup zone", "B: drop-off zone"], loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=[0, 0.45 / (size * nrows), 1, 1])
    return fig, axes


def plot_model_vs_reference(comparison: pd.DataFrame, column: str, ref_column: str, ylabel: str, title: str):
    """Grouped bars of an estimate and its reference for each trip of ``comparison``."""
    x = np.arange(len(comparison))
    width = 0.38
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=120)
    fig.patch.set_facecolor("white")
    for offset, col, color, label in (
        (-width / 2, column, MODEL_BLUE, "Estimate"),
        (width / 2, ref_column, REFERENCE_ORANGE, "Reference (real trips)"),
    ):
        bars = ax.bar(x + offset, comparison[col], width, color=color, label=label, edgecolor="white", linewidth=1)
        ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8, color="#374151")
    ax.set_xticks(x, [f"Case {i}" for i in comparison.index])
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, ncol=2)
    ax.margins(y=0.15)
    fig.tight_layout()
    return fig, ax
