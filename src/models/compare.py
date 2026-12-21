"""Score saved regressors on the same May 2022 trips."""
import joblib
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from src.models.boosting import FEATURES, ROOT, ROUTE_FEATURES, ZONES, load_split


def models():
    for path in ("linear/linear_9_inputs", "tree/tree_9_inputs", "tree/tree_tuned"):
        yield path, FEATURES, False
    for version, columns in [("", FEATURES[:4]), ("v2/", FEATURES), ("v3_measured/", ROUTE_FEATURES)]:
        for name in ("xgboost", "lightgbm"):
            yield f"boosting/{version}{name}", columns, True


def main():
    for split in ("train", "test"):
        df = load_split(split)
        df["distance_km"] = pd.read_parquet(
            ROOT / f"data/processed/v2/{split}.parquet", columns=["trip_distance"]
        )["trip_distance"] * 1.609344
        for target in ("fare_amount", "duration_min"):
            rows = df[df.ratecodeid == 1] if target == "fare_amount" else df
            y = rows[target]
            print(split, target, len(y), "MAE RMSE R2", flush=True)
            for path, columns, categorical in models():
                file = ROOT / f"models/{path}_{target}.joblib"
                if not file.exists():
                    print("Missing", file)
                    continue
                x = rows[columns].copy()
                if not categorical:
                    for zone in ZONES:
                        x[zone] = x[zone].astype(int)
                pred = joblib.load(file).predict(x)
                print(path, f"{mean_absolute_error(y, pred):.4f}",
                      f"{root_mean_squared_error(y, pred):.4f}", f"{r2_score(y, pred):.2%}", flush=True)


if __name__ == "__main__":
    main()
