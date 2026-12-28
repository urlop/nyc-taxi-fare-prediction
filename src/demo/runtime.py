"""Export the fitted LightGBM models and their matching demo assets."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V3_DIR = ROOT / "app/runtime"
ZONES = ["pulocationid", "dolocationid"]
FEATURES = ["hour", "weekday", *ZONES, "distance_km", "is_holiday"]


if __name__ == "__main__":
    import lightgbm as lgb

    source = ROOT / "models/boosting/history"
    V3_DIR.mkdir(exist_ok=True)
    for target in ("fare_amount", "duration_min"):
        model = source / f"calendar_{target}.txt"
        if lgb.Booster(model_file=str(model)).feature_name() != FEATURES:
            raise ValueError(f"Unexpected input columns in {model}")
        shutil.copyfile(model, V3_DIR / model.name)
        shutil.copy(source / f"calendar_{target}_scores.json", V3_DIR)
    shutil.copy(ROOT / "data/raw/taxi_zones.zip", V3_DIR)
    shutil.copy(ROOT / "data/processed/history/reference.parquet", V3_DIR)
