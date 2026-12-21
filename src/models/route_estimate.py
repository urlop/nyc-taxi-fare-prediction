"""Estimate a standard-rate trip from two NYC points and an OSRM driving route."""

import argparse
import json
from datetime import datetime
from math import isfinite
from urllib.request import urlopen
from zipfile import ZipFile

import geopandas as gpd
import joblib
import pandas as pd
from shapely.geometry import Point

from src.models.boosting import ROOT, OUTPUT, ROUTE_FEATURES, ZONES


def estimate(origin, destination, pickup, server, model="lightgbm"):
    archive = ROOT / "data/raw/taxi_zones.zip"
    with ZipFile(archive) as files:
        shape = next(f for f in files.namelist() if f.endswith(".shp"))
    zones = gpd.read_file(f"zip://{archive.as_posix()}!{shape}").to_crs(4326)
    ids = []
    for point in (origin, destination):
        match = zones.loc[zones.contains(Point(*point))]
        if len(match) != 1:
            raise ValueError("Choose a point inside a single TLC zone")
        ids.append(int(match.LocationID.iloc[0]))
    if any(i in (1, 132) for i in ids):
        raise ValueError("This standard-rate example excludes Newark and JFK")

    coords = ";".join(f"{lon},{lat}" for lon, lat in (origin, destination))
    url = f"{server.rstrip('/')}/route/v1/driving/{coords}?overview=false"
    with urlopen(url, timeout=15) as response:
        route = json.load(response)
    if route.get("code") != "Ok" or not route.get("routes"):
        raise ValueError("OSRM could not route these points")
    km = float(route["routes"][0]["distance"]) / 1000
    if not isfinite(km) or not 0 < km <= 160.9344:
        raise ValueError("Route length outside training range")
    row = pd.DataFrame([[pickup.hour, pickup.weekday(), *ids, km]], columns=ROUTE_FEATURES)
    for zone in ZONES:
        row[zone] = pd.Categorical(row[zone], categories=range(1, 264))
    result = {"zones": ids, "osrm_km": km}
    for target in ("fare_amount", "duration_min"):
        path = OUTPUT.parent / "v3_measured" / f"{model}_{target}.joblib"
        result[target] = round(float(joblib.load(path).predict(row)[0]), 2)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", nargs=2, type=float, metavar=("LON", "LAT"), required=True)
    parser.add_argument("--destination", nargs=2, type=float, metavar=("LON", "LAT"), required=True)
    parser.add_argument("--pickup", type=datetime.fromisoformat, required=True, help="NYC local time")
    parser.add_argument("--server", default="http://localhost:5000")
    parser.add_argument("--model", choices=["lightgbm", "xgboost"], default="lightgbm")
    print(estimate(**vars(parser.parse_args())))
