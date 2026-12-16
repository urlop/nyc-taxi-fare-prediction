# M3 · XGBoost and LightGBM

With Python 3.10 and `requirements.txt` installed, generate the
[May 2022 splits](data_card.md) if needed. Run from the repository root.

```bash
python -m src.models.boosting
```

The script saves four Joblib models and `metrics.json` in `models/boosting/`.
Git ignores this directory. The JSON includes every validation trial and the
final test scores. Inputs match the baseline: pickup hour, weekday (Monday = 0),
pickup zone and destination zone. Both zone IDs use categories 1–263.

## Tuning

For each target, sample 120,000 trips completed before May 20 and 40,000
validation trips picked up May 20–24 (seed 42). Select the lowest validation
MAE per model. Try 100 and 200 trees at learning rate 0.1, with XGBoost
depths 6 and 9 or LightGBM leaf limits 31 and 63.

Refit on May 1–24 and evaluate on May 25–31 by pickup time.
Fare uses standard trips only (2,600,799 train, 672,371 test).
Duration uses all cleaned trips (2,715,746 train, 705,311 test).

| Target | Model | Selected settings | Validation MAE | Test MAE | Test RMSE |
|---|---|---|---:|---:|---:|
| Fare (USD) | XGBoost | 200 trees, depth 6 | 2.1221 | 1.9908 | 2.9461 |
| Fare (USD) | LightGBM | 200 trees, 63 leaves | 2.1518 | 1.9802 | 2.9470 |
| Duration (min) | XGBoost | 200 trees, depth 6 | 3.9063 | 3.9004 | 5.8052 |
| Duration (min) | LightGBM | 200 trees, 63 leaves | 3.8868 | 3.8536 | 5.7641 |
