"""Evaluate saved models on the complete October–December holdout."""
import json
import sys

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

from src.models.history import DATA, OUTPUT, ROOT, ROUTE_FEATURES, TARGETS, ZONES


def measures(y, prediction):
    error = prediction - y
    mse = np.mean(error**2)
    mae = np.abs(error).mean()
    return dict(n=len(y), mae=mae, rmse=np.sqrt(mse), r2=1-mse/y.var(),
                wape=mae/np.abs(y).mean(), bias=error.mean(),
                p90=np.quantile(np.abs(error), .9))


def evaluate(variant, target):
    key = f"{variant}_{target}"
    historical = variant == "may22"
    if historical:
        model = joblib.load(ROOT / f"models/boosting/v3_measured/lightgbm_{target}.joblib")
    else:
        model = lgb.Booster(model_file=str(OUTPUT / f"{key}.txt"))
    parts = []
    files = sorted((DATA / "test").glob("*.parquet"))
    assert [p.stem for p in files] == ["2024-10", "2024-11", "2024-12"]
    for path in files:
        df = pd.read_parquet(path)
        assert df.pickup.min() >= pd.Timestamp("2024-10-01")
        if target == "fare_amount":
            df = df.loc[df.ratecodeid == 1].copy()
        if historical:
            for z in ZONES:
                df[z] = pd.Categorical(df[z], categories=range(1,264))
            pred = model.predict(df[ROUTE_FEATURES], num_threads=5)
        else:
            pred = model.predict(df[model.feature_name()].to_numpy(dtype=np.float32), num_threads=5)
        if variant == "calendar":
            result = df[["pickup", *ZONES, "distance_km", "is_holiday", target]].copy()
            result["test_row"] = df.index
            result["estimate"] = pred
            result.to_parquet(OUTPUT / f"{target}_{path.name}", index=False)
        parts.append(pd.DataFrame(dict(y=df[target].to_numpy(dtype=float), pred=pred,
                                       holiday=df.is_holiday.to_numpy(), month=df.pickup.dt.month.to_numpy(),
                                       same=(df[ZONES[0]] == df[ZONES[1]]).to_numpy(),
                                       date=(df.pickup.dt.month*100+df.pickup.dt.day).to_numpy())))
        print(key, path.stem, flush=True)
    all_rows = pd.concat(parts, ignore_index=True)
    def stats(d):
        return measures(d.y.to_numpy(), d.pred.to_numpy())
    metrics = {"test": stats(all_rows)}
    if not historical:
        metrics["train"] = json.loads((OUTPUT / f"{key}.json").read_text())
    for col in ["month", "holiday", "same"]:
        for label, rows in all_rows.groupby(col):
            metrics[f"{col}_{label}"] = stats(rows)
    for day, rows in all_rows[all_rows.holiday == 1].groupby("date"):
        metrics[f"date_{day}"] = stats(rows)
    (OUTPUT / f"{key}_scores.json").write_text(json.dumps(metrics, indent=2))
    print(key, metrics["test"], flush=True)


if __name__ == "__main__":
    for variant in sys.argv[1:] or ["calendar", "base"]:
        for target in TARGETS:
            evaluate(variant, target)
