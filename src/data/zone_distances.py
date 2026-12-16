"""Build and validate TLC zone-centroid distances; no trip records are used."""

from pathlib import Path
import hashlib
from urllib.request import urlopen
from zipfile import ZipFile

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip"
EARTH_RADIUS_KM = 6371.0088
# Broad geographic sanity bounds, not road distances or exact reference values.
CHECK_PAIRS = [
    (132, 230, "JFK - Times Sq/Theatre District", 15, 30),
    (138, 230, "LaGuardia - Times Sq/Theatre District", 7, 15),
    (1, 230, "Newark - Times Sq/Theatre District", 15, 30),
    (132, 138, "JFK - LaGuardia", 12, 22),
    (230, 161, "Times Sq/Theatre District - Midtown Center", 0.2, 2),
]


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km; arguments are degrees, scalar or arrays."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def validate_table(table):
    """Check the reloaded artifact, including coverage and five known pairs."""
    ids = set(range(1, 264))
    if (list(table.columns) != ["pulocationid", "dolocationid", "haversine_km"]
            or table.isna().any().any()
            or len(table) != 263 ** 2
            or table.duplicated(["pulocationid", "dolocationid"]).any()
            or set(table.pulocationid) != ids or set(table.dolocationid) != ids):
        raise ValueError("Expected all 263 x 263 unique zone pairs without missing values")
    matrix = table.pivot(index="pulocationid", columns="dolocationid", values="haversine_km")
    values = matrix.to_numpy()
    if (not np.isfinite(values).all() or (values < 0).any()
            or not np.allclose(values, values.T)
            or not np.allclose(np.diag(values), 0)):
        raise ValueError("Distances must be finite, nonnegative, symmetric, with zero diagonal")
    for origin, destination, name, lower, upper in CHECK_PAIRS:
        distance = matrix.loc[origin, destination]
        if not lower <= distance <= upper:
            raise ValueError(f"Unexpected distance for {name}: {distance:.3f} km")
        print(f"{origin} -> {destination}: {name}: {distance:.3f} km [{lower}, {upper}]")


def main():
    archive = ROOT / "data/raw/taxi_zones.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        with urlopen(SOURCE, timeout=60) as response:
            content = response.read()
        temporary = archive.with_suffix(".zip.part")
        temporary.write_bytes(content)
        temporary.replace(archive)
    with ZipFile(archive) as zipped:
        shapes = [name for name in zipped.namelist() if name.endswith(".shp")]
    if len(shapes) != 1:
        raise ValueError("Expected exactly one shapefile in the TLC archive")
    zones = gpd.read_file(f"zip://{archive.as_posix()}!{shapes[0]}")
    if (zones.crs is None or zones.LocationID.isna().any()
            or zones.geometry.isna().any() or zones.geometry.is_empty.any()
            or not zones.geometry.is_valid.all()):
        raise ValueError("Missing CRS or missing/invalid zone geometry")
    # Merge multipart records by the trip's LocationID, never by OBJECTID.
    zones = zones[["LocationID", "geometry"]].dissolve(by="LocationID").sort_index()
    if set(zones.index) != set(range(1, 264)):
        raise ValueError("Expected geometry for LocationID 1 through 263")
    centroids = zones.to_crs(epsg=2263).centroid.to_crs(epsg=4326)
    lat, lon = centroids.y.to_numpy(), centroids.x.to_numpy()
    if not (np.isfinite(lat).all() and np.isfinite(lon).all()
            and ((lat > 40) & (lat < 42)).all()
            and ((lon > -75) & (lon < -73)).all()):
        raise ValueError("Centroids fall outside the NYC area")
    distances = haversine_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
    ids = zones.index.to_numpy()
    table = pd.DataFrame({
        "pulocationid": np.repeat(ids, len(ids)),
        "dolocationid": np.tile(ids, len(ids)),
        "haversine_km": distances.ravel(),
    })
    output = ROOT / "data/processed"
    output.mkdir(parents=True, exist_ok=True)
    table.to_csv(output / "zone_distances.csv", index=False, float_format="%.6f")
    pd.DataFrame({"locationid": ids, "latitude": lat, "longitude": lon}).to_csv(
        output / "zone_centroids.csv", index=False, float_format="%.8f")
    validate_table(pd.read_csv(output / "zone_distances.csv"))
    print(f"Validated {len(ids)} zones / {len(table):,} pairs; no missing values")
    print(f"Source SHA256: {hashlib.sha256(archive.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
