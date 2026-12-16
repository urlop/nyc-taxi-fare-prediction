"""Add zone coordinates and centroid distances to the May splits."""

from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data/processed"
GEO_FEATURES = ["pickup_latitude", "pickup_longitude", "dropoff_latitude",
                "dropoff_longitude", "haversine_km"]


def add_geography(trips, centers, distances):
    for zone, prefix in [("pulocationid", "pickup"), ("dolocationid", "dropoff")]:
        trips = trips.join(centers.add_prefix(prefix + "_"), on=zone, validate="m:1")
    trips = trips.join(distances, on=["pulocationid", "dolocationid"], validate="m:1")
    if not np.isfinite(trips[GEO_FEATURES].to_numpy()).all():
        raise ValueError("Missing or invalid zone coordinates or distances")
    return trips


def main():
    centers = pd.read_csv(DATA / "zone_centroids.csv", index_col="locationid")
    distances = pd.read_csv(DATA / "zone_distances.csv", index_col=["pulocationid", "dolocationid"])
    output = DATA / "v2"
    output.mkdir(exist_ok=True)
    for name in ["train.parquet", "test.parquet"]:
        trips = add_geography(pd.read_parquet(DATA / name), centers, distances)
        trips.to_parquet(output / name, index=False)
        print(name, trips.shape)


if __name__ == "__main__":
    main()
