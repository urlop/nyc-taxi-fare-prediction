# M3 · XGBoost and LightGBM

## V3 distance experiment

Run `python -m src.models.boosting --measured` on the V2 splits. Models and
`metrics.json` go to `models/boosting/v3_measured/`. The default command still runs V2.
V3 keeps hour, weekday and both zone IDs, replacing all geographic features
with metered miles converted to km. Tuning and testing use the observed distance.
These scores measure a post-trip scenario. They cannot establish pre-trip accuracy.

| Model | Target | Test MAE | Test RMSE | Same-zone MAE |
|---|---|---:|---:|---:|
| LightGBM | USD | 1.2611 | 1.8824 | 0.8793 |
| XGBoost | USD | 1.2755 | 1.9196 | 0.8886 |
| LightGBM | Minutes | 3.2737 | 5.1205 | 1.9138 |
| XGBoost | Minutes | 3.3050 | 5.1670 | 1.9377 |

For a standard-rate example, use the TLC shapefile from `python -m src.data.zone_distances`
and an OSRM driving server with NYC coverage. Enter longitude before latitude
and use NYC local time. The script finds the TLC polygons and converts the first
route's length from meters to km. JFK and Newark are excluded from this example.

```bash
python -m src.models.route_estimate --origin -73.98513 40.7580 --destination -73.98455 40.7611 --pickup 2022-05-26T17:00 --server http://localhost:5000
```

To validate this substitution, compare V2 and V3 on the same trips with requested
endpoints, pre-trip route estimates and recorded outcomes. The May files lack
exact endpoints. Scaling test distances by 1.2 raised LightGBM MAE to $2.46
and 4.46 minutes. This is a sensitivity check, not measured OSRM error.

## V2 training

With Python 3.10 and `requirements.txt` installed, generate the
[May 2022 splits with geographic inputs](data_card.md#v2--geographic-inputs)
or extract the shared ZIP into `data/processed/`. Run from the repository root.

```bash
python -m src.models.boosting
```

The script saves four Joblib models and `metrics.json` in `models/boosting/v2/`.
Git ignores this directory. The JSON includes every validation trial and the
final test scores. V2 adds four centroid coordinates and haversine distance
to pickup hour, weekday (Monday = 0), pickup zone and destination zone.
Both zone IDs use categories 1–263.

## Tuning

For each target, sample 120,000 trips completed before May 20 and 40,000
validation trips picked up May 20–24 (seed 42). Select the lowest validation
MAE per model. Try 100 and 200 trees at learning rate 0.1, with XGBoost
depths 6 and 9 or LightGBM leaf limits 31 and 63.

Refit on May 1–24 and evaluate on May 25–31 by pickup time.
Fare uses standard trips only (2,600,799 train, 672,371 test).
Duration uses all cleaned trips (2,715,746 train, 705,311 test).

## V2 results

| Target | Model | Selected settings | Validation MAE | Test MAE | Test RMSE |
|---|---|---|---:|---:|---:|
| Fare (USD) | XGBoost | 200 trees, depth 6 | 2.0479 | 1.9469 | 2.8892 |
| Fare (USD) | LightGBM | 200 trees, 63 leaves | 2.0136 | 1.9399 | 2.8795 |
| Duration (min) | XGBoost | 200 trees, depth 6 | 3.8057 | 3.8493 | 5.7680 |
| Duration (min) | LightGBM | 200 trees, 63 leaves | 3.7446 | 3.8210 | 5.7348 |

## Original four inputs (commit 735bdd3)

Both versions use the same test week. A later month would provide an independent check.

| Target | Model | Selected settings | Validation MAE | Test MAE | Test RMSE |
|---|---|---|---:|---:|---:|
| Fare (USD) | XGBoost | 200 trees, depth 6 | 2.1221 | 1.9908 | 2.9461 |
| Fare (USD) | LightGBM | 200 trees, 63 leaves | 2.1518 | 1.9802 | 2.9470 |
| Duration (min) | XGBoost | 200 trees, depth 6 | 3.9063 | 3.9004 | 5.8052 |
| Duration (min) | LightGBM | 200 trees, 63 leaves | 3.8868 | 3.8536 | 5.7641 |
