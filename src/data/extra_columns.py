"""Load the v2 train and validation splits with the time inputs and the duration target added.

The datasets returned here already include the logic for cleaning the data (``src.data.clean``, applied by
``src.data.split``) and the zone distances (``src.features.geographic``: zone centroid coordinates and
``haversine_km``), because the v2 files are built with both. Only ``hour``, ``weekday`` and ``duration_min``
are added on top.
"""

from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data" / "processed" / "v2"


class get_data_with_extra_columns:
    """Read ``train.parquet`` and ``test.parquet`` of ``data/processed/v2`` and add ``hour``, ``weekday`` and ``duration_min``.

    The extra columns are the ones of section 1.2 of ``notebooks/linear_and_tree_baseline_geographic.ipynb``:

    * ``hour``: pickup hour (0 to 23);
    * ``weekday``: pickup day of the week (Monday = 0);
    * ``duration_min``: drop-off time minus pickup time, in minutes.

    The second split (May 25 to 31) is the held-out data, returned here as the validation dataset. Every
    original column is kept and no row is dropped (the splits are already cleaned).
    """

    def __init__(self, data_dir=DATA):
        self.data_dir = Path(data_dir)

    @staticmethod
    def add_extra_columns(df):
        """Return a copy of ``df`` with ``hour``, ``weekday`` and ``duration_min`` added."""
        pickup = df.tpep_pickup_datetime
        return df.assign(hour=pickup.dt.hour, 
                         weekday=pickup.dt.dayofweek,
                         duration_min=(df.tpep_dropoff_datetime - pickup).dt.total_seconds() / 60)

    def load_split(self, name):
        path = self.data_dir / f"{name}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: build it with src.data.split and src.features.geographic")
        return self.add_extra_columns(pd.read_parquet(path))

    def get_train_validation(self):
        """Return ``(train, validation)``, after checking that they do not overlap in time."""
        train, validation = self.load_split("train"), self.load_split("test")
        if train.tpep_pickup_datetime.max() >= validation.tpep_pickup_datetime.min():
            raise ValueError("Train and validation pickup dates overlap")
        return train, validation
