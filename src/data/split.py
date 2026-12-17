"""Partición temporal de los viajes de mayo de 2022."""

from pathlib import Path

import pandas as pd

from src.data.clean import clean, load_raw


def main():
    data = Path(__file__).resolve().parents[2] / "data"
    trips = load_raw(data / "raw/yellow_tripdata_2022-05.parquet")
    output = data / "processed"
    output.mkdir(exist_ok=True)
    pickup = trips["tpep_pickup_datetime"]
    periods = [("train", "2022-05-01", "2022-05-25"), ("test", "2022-05-25", "2022-06-01")]

    for name, start, end in periods:
        rows = pickup.between(start, end, inclusive="left")
        subset, _ = clean(trips.loc[rows], "2022-05")
        if subset.empty:
            raise ValueError(f"Partición vacía: {name}")
        subset.to_parquet(output / f"{name}.parquet", index=False)
        dates = subset["tpep_pickup_datetime"]
        print(name, len(subset), dates.min(), dates.max())


if __name__ == "__main__":
    main()
