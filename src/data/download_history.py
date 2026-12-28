"""Download and check the 24 TLC monthly yellow taxi files."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlretrieve
import time

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
MONTHS = [f"{y}-{m:02d}" for y in (2023, 2024) for m in range(1, 13)]


def download(month):
    path = ROOT / f"data/raw/yellow_tripdata_{month}.parquet"
    part = path.with_suffix(".part")
    for attempt in range(3):
        try:
            if not path.exists():
                urlretrieve(f"https://d37ci6vzurychx.cloudfront.net/trip-data/{path.name}", part)
                pq.read_metadata(part)
                part.replace(path)
            print(month, pq.read_metadata(path).num_rows, flush=True)
            return
        except Exception as exc:
            print(month, exc, flush=True)
            if attempt == 2:
                raise
            time.sleep(3)


if __name__ == "__main__":
    (ROOT / "data/raw").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, MONTHS))
