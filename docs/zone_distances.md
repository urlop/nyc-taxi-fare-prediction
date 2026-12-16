# Taxi zone distances

Follow the [Python 3.10 setup](../README.md#setup), activate `.venv` and run
these commands from the repository root.

```bash
python -m src.data.zone_distances
python -m pytest -q
```

The script downloads the [TLC shapefile](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip)
to `data/raw/taxi_zones.zip` if missing. Git ignores both CSVs in `data/processed/`.

| File | Rows | Columns |
|---|---:|---|
| `zone_centroids.csv` | 263 | `locationid`, `latitude`, `longitude` |
| `zone_distances.csv` | 69,169 | `pulocationid`, `dolocationid`, `haversine_km` |

## Method

The script groups polygons by `LocationID`, computes centroids in EPSG:2263
and converts them to WGS84 (EPSG:4326). It calculates haversine distances
using a mean Earth radius of 6,371.0088 km.

Distances represent straight-line estimates between zone centers. Road distances
vary, and TLC records `trip_distance` in miles. Same-zone pairs have zero distance.
IDs 264 and 265 lack geometry. Keep those missing distances distinct from zero
when joining trips in D5.

## Validation

On Python 3.10.22, all four tests passed. The reloaded CSV contained every
ordered pair of IDs 1–263 exactly once. Distances were finite, nonnegative
and symmetric, with a zero diagonal.

| Zone pair | Distance (km) | Expected range (km) |
|---|---:|---:|
| JFK – Times Square (132–230) | 20.858 | 15–30 |
| LaGuardia – Times Square (138–230) | 9.451 | 7–15 |
| Newark – Times Square (1–230) | 17.691 | 15–30 |
| JFK – LaGuardia (132–138) | 15.955 | 12–22 |
| Times Square – Midtown Center (230–161) | 0.582 | 0.2–2 |

Source ZIP SHA256
`f6d711917bb4340f8f644d5366c51665489eb2d426dd1a4a55677721ae5adf17`.
