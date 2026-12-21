"""Build the table of real trips per route used as the reference price of the demo (``app/route_reference.parquet``).

One row per pickup and drop-off pair of May 2022 (train and test weeks together):

* ``ref_fare``, ``ref_fare_low``, ``ref_fare_high``: median and 25th and 75th percentile of the fare. If most of the
  trips of the route are flat fare trips (``RatecodeID = 2``, JFK and Manhattan) the flat fare trips are used and
  ``ref_basis`` is ``flat fare``; otherwise the standard-rate trips (``RatecodeID = 1``) and ``median fare``.
  Routes with neither have no fare.
* ``ref_trips``: number of trips behind the fare.
* ``ref_duration``: median duration of all the trips of the route.

Run from the repository root: ``python -m src.demo.route_reference``
"""

import numpy as np
import pandas as pd

from src.data.extra_columns import get_data_with_extra_columns
from src.demo.estimator import ROOT, ROUTE_REFERENCE
from src.models.baseline_data import ZONES

COLUMNS = [*ZONES, "ratecodeid", "fare_amount", "duration_min"]


def build_route_reference(trips):
    """Reference table of trips with the columns ``pulocationid``, ``dolocationid``, ``ratecodeid``, ``fare_amount``
    and ``duration_min``."""
    by_route = trips.groupby(ZONES)
    table = pd.DataFrame({"ref_duration": by_route.duration_min.median(),
                          "is_flat": by_route.ratecodeid.apply(lambda codes: (codes == 2).sum() > len(codes) / 2)})
    trips = trips.join(table.is_flat, on=ZONES)
    used = trips[trips.ratecodeid == np.where(trips.is_flat, 2, 1)]  # flat fare trips on flat routes, standard otherwise
    fares = used.groupby(ZONES).fare_amount
    table = table.join(pd.DataFrame({"ref_fare": fares.median(), "ref_fare_low": fares.quantile(0.25),
                                     "ref_fare_high": fares.quantile(0.75), "ref_trips": fares.size()}))
    table["ref_trips"] = table.ref_trips.fillna(0).astype("int32")
    table["ref_basis"] = np.where(table.is_flat, "flat fare", "median fare")
    columns = ["ref_fare", "ref_fare_low", "ref_fare_high", "ref_duration"]
    table[columns] = table[columns].astype("float32").round(2)
    return table.drop(columns="is_flat").reset_index()


def main():
    train, validation = get_data_with_extra_columns().get_train_validation()
    table = build_route_reference(pd.concat([train[COLUMNS], validation[COLUMNS]], ignore_index=True))
    path = ROOT / ROUTE_REFERENCE
    path.parent.mkdir(exist_ok=True)
    table.to_parquet(path, index=False)
    print(f"{path}: {len(table):,} routes, {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
