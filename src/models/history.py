"""Train matched V3 models on the full chronological training split."""
import gc
import json
import time

import lightgbm as lgb
import numpy as np
import pyarrow.parquet as pq

from src.data.history import DATA
from src.demo.runtime import FEATURES
from src.models.boosting import ROOT, ROUTE_FEATURES, ZONES

OUTPUT = ROOT / "models/boosting/history"
assert FEATURES == ROUTE_FEATURES + ["is_holiday"]
TARGETS = ["fare_amount", "duration_min"]


def training_data(target, features):
    files = sorted((DATA / "train").glob("*.parquet"))
    assert len(files) == 21
    n = sum(pq.read_metadata(path).num_rows for path in files)
    x = np.empty((n, len(features)), dtype=np.float32, order="F")
    y = np.empty(n, dtype=np.float32)
    i = 0
    for path in files:
        df = pq.read_table(path, columns=features + [target, "ratecodeid"]).to_pandas()
        if target == "fare_amount":
            df = df[df.ratecodeid == 1]
        end = i + len(df)
        for j, col in enumerate(features):
            x[i:end, j] = df[col]
        y[i:end] = df[target]
        i = end
    return x[:i], y[:i]


def fit(target, calendar):
    features = FEATURES if calendar else ROUTE_FEATURES
    key = ("calendar_" if calendar else "base_") + target
    start = time.monotonic()
    x, y = training_data(target, features)
    print(key, len(y), flush=True)
    params = dict(objective="regression", metric=["l1","rmse"], num_leaves=63, learning_rate=.1,
                  num_threads=8, seed=42, force_col_wise=True, verbosity=-1)
    dataset = lgb.Dataset(x, label=y, feature_name=features, categorical_feature=ZONES)
    model = lgb.Booster(params, train_set=dataset)
    del x
    for i in range(200):
        model.update()
        if (i+1) % 20 == 0:
            print(key, i+1, round(time.monotonic()-start), flush=True)
    errors = {k:v for _,k,v,_ in model.eval_train()}
    metrics = dict(n=len(y), mae=errors["l1"], rmse=errors["rmse"],
                   r2=1-errors["rmse"]**2/y.var(dtype=float), wape=errors["l1"]/y.mean(dtype=float))
    model.save_model(str(OUTPUT / f"{key}.txt"))
    (OUTPUT / f"{key}.json").write_text(json.dumps(metrics, indent=2))
    print(key, metrics, flush=True)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for calendar in (True, False):
        for target in TARGETS:
            fit(target, calendar)
            gc.collect()
