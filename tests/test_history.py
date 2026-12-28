import json
from pathlib import Path

import pandas as pd
import pytest

from src.features.calendar_ny import CALENDAR

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/history"
GALLERY = json.loads((ROOT / "app/map/gallery.json").read_text(encoding="utf-8"))
CASES = GALLERY["cases"]


def test_city_stats():
    assert GALLERY["period"] == "2023–2024"
    assert sum(b["count"] for b in GALLERY["boroughs"].values()) == GALLERY["total"] == 74_021_843
    assert len(GALLERY["zones"]) == 253
    assert all(z["trip_count"] >= 30 for z in GALLERY["zones"].values())
    assert GALLERY["zones"]["132"]["median_fare"] == 70
    assert [len(group) for group in GALLERY["hours"]] == [24, 24]


def test_ny_calendar():
    assert CALENDAR["2024-11-28"] == "Thanksgiving Day"
    assert CALENDAR["2026-07-03"].endswith("(observed)")
    assert CALENDAR["2026-12-25"] == "Christmas Day"
    assert "2024-11-21" not in CALENDAR


def test_gallery_selection():
    assert len(CASES) == 20
    assert len({case["pickup"][:7] + "-" + str(case["test_row"]) for case in CASES}) == 20
    for i, case in enumerate(CASES):
        assert case["split"] == "test"
        assert "2024-10-01" <= case["pickup"] < "2025-01-01"
        assert case["holiday"] == CALENDAR.get(case["pickup"][:10])
        assert case["km"] <= 3 if i < 10 else case["km"] >= 15
    for group in (CASES[:10], CASES[10:]):
        assert len({tuple(c["ids"]) for c in group}) == 10
        for kind in ("best", "typical"):
            selected = [c for c in group if c["kind"] == kind]
            assert len(selected) == 5
            assert sum(bool(c["holiday"]) for c in selected) == 1


@pytest.mark.skipif(not (DATA / "summary.csv").exists(), reason="Requires local history splits")
def test_all_months_and_holiday_flags():
    import duckdb

    db = duckdb.connect(config={"threads": 4})
    for split, start, end in [("train", "2023-01-01", "2024-09-30"), ("test", "2024-10-01", "2024-12-31")]:
        daily = db.sql(f"""
            SELECT pickup::DATE AS day, min(is_holiday), max(is_holiday), max(arrival)
            FROM '{DATA.as_posix()}/{split}/*.parquet' GROUP BY 1 ORDER BY 1
        """).fetchall()
        assert [r[0] for r in daily] == list(pd.date_range(start, end).date)
        assert all(lo == hi == int(day.isoformat() in CALENDAR) for day, lo, hi, _ in daily)
        if split == "train":
            assert max(r[3] for r in daily) < pd.Timestamp("2024-10-01")


@pytest.mark.skipif(not (DATA / "test").exists(), reason="Requires local history splits and models")
def test_gallery_matches_test_rows_and_models():
    import lightgbm as lgb

    for month in {case["pickup"][:7] for case in CASES}:
        cases = [c for c in CASES if c["pickup"].startswith(month)]
        df = pd.read_parquet(DATA / "test" / f"{month}.parquet").loc[[c["test_row"] for c in cases]]
        assert df.ratecodeid.eq(1).all()
        assert [p.isoformat() for p in df.pickup] == [c["pickup"] for c in cases]
        assert df[["pulocationid", "dolocationid"]].values.tolist() == [c["ids"] for c in cases]
        assert df.distance_km.round(2).tolist() == [c["km"] for c in cases]
        assert df.is_holiday.tolist() == [int(bool(c["holiday"])) for c in cases]
        for target, field in (("fare_amount", "fare"), ("duration_min", "minutes")):
            model = lgb.Booster(model_file=str(ROOT / f"app/runtime/calendar_{target}.txt"))
            predicted = model.predict(df[model.feature_name()].to_numpy(dtype="float32"), num_threads=2)
            assert df[target].tolist() == [c[field][0] for c in cases]
            assert predicted == pytest.approx([c[field][1] for c in cases])
