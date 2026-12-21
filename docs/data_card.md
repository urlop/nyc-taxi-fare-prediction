# NYC yellow taxi trips · May 2022

Cleaning retained 3,421,057 of 3,588,295 trips. Both files have 20 columns.

| File | First pickup (NYC time) | Last pickup (NYC time) | Trips | Size |
|---|---|---|---:|---:|
| `train.parquet` | 2022-05-01 00:00:00 | 2022-05-24 23:59:59 | 2,715,746 | 53.72 MB |
| `test.parquet` | 2022-05-25 00:00:00 | 2022-05-31 23:59:59 | 705,311 | 14.07 MB |

The last week is reserved for testing on later trips. Pickup time determines
the split, so 855 trips that ended after the cutoff remain in training.

Each split is cleaned separately to keep test data out of training imputations.
Both files passed checks for missing values, duplicate trip keys and overlapping
pickup ranges. Post-trip fields are retained for labels and analysis only.

## Reproduce

Follow the [Python 3.10 setup](../README.md#setup). Save the
[May TLC file](https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2022-05.parquet)
in `data/raw/` and run `python -m src.data.split` from the repository root.
Git ignores both output files in `data/processed/`.

## V2 · Geographic inputs

With the original splits in place, run from the repository root:

```bash
python -m src.data.zone_distances
python -m src.features.geographic
```

Use `data/processed/v2/train.parquet` and `data/processed/v2/test.parquet`.
They preserve the original rows, order and 20 columns. The five new inputs are
`pickup_latitude`, `pickup_longitude`, `dropoff_latitude`, `dropoff_longitude`
(zone centroids in degrees), and `haversine_km` (straight-line distance in km).
Same-zone trips have zero centroid distance. See the [zone method](zone_distances.md).
