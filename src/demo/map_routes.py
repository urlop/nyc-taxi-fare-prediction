"""Shared map lookups and predictions for the local Streamlit demo."""
import json
from functools import lru_cache
from zipfile import ZipFile

import geopandas as gpd
import lightgbm as lgb
import numpy as np
import pandas as pd
import requests
from shapely.geometry import Point

from src.demo.addresses import ISLANDS, terminals
from src.features.calendar_ny import CALENDAR
from src.demo.runtime import ROOT, V3_DIR, FEATURES, ZONES



BATTERY = dict(label="The Battery · State Street", lat=40.702911, lon=-74.014333)
MARITIME = dict(label="Battery Maritime Building · 10 South Street", lat=40.701336, lon=-74.011823)


@lru_cache
def resources():
    archive = V3_DIR / "taxi_zones.zip"
    with ZipFile(archive) as z:
        shp = next(f for f in z.namelist() if f.endswith(".shp"))
    zones = gpd.read_file(f"zip://{archive}!{shp}").to_crs(4326).set_index("LocationID")
    return zones, pd.read_csv(ROOT / "data/raw/taxi_zone_lookup.csv", index_col="LocationID")


@lru_cache
def references():
    return pd.read_parquet(V3_DIR / "reference.parquet").set_index(ZONES).ref_fare


def locate(point):
    zones, lookup = resources()
    coord = Point(point["lon"], point["lat"])
    ids = zones.index[zones.covers(coord)]
    if not len(ids):
        raise ValueError("Pick a point within a New York taxi zone.")
    i = int(ids[0])
    if i in ISLANDS:
        return dict(id=i, name=ISLANDS[i][0], dock=MARITIME if i == 105 else BATTERY)
    return {"id": i, "name": lookup.loc[i, "Zone"], "borough": lookup.loc[i, "Borough"],
            "terminals": terminals(i)}


class NoRoute(ValueError):
    pass


@lru_cache(maxsize=128)
def road(coords):
    res = requests.get("http://osrm:5000/route/v1/driving/" + coords,
                       params={"overview": "full", "geometries": "geojson", "radiuses": "350;350"},
                       timeout=7)
    if res.status_code == 400:
        raise NoRoute("No nearby route found. Move the markers closer to a road.")
    res.raise_for_status()
    route = res.json()["routes"][0]
    if not 0 < route["distance"] <= 160934:
        raise ValueError("Choose two distinct points within 161 km by road.")
    return route


@lru_cache
def v3(target):
    model = lgb.Booster(model_file=str(V3_DIR / f"calendar_{target}.txt"))
    if model.feature_name() != FEATURES:
        raise ValueError("The model does not match the V3 calendar features.")
    return model


@lru_cache
def error_rates():
    try:
        return {key: json.loads((V3_DIR / f"calendar_{key}_scores.json").read_text())["test"]["wape"]
                for key in ("fare_amount", "duration_min")}
    except (OSError, KeyError, ValueError, TypeError):
        return {}


def preview(points):
    zones = [locate(p) if p else None for p in points]
    if not all(zones) or any("dock" in z for z in zones):
        return dict(zones=zones, geometry=None, km=None, needs_selection=True)
    coords = ";".join(f"{float(p['lon'])},{float(p['lat'])}" for p in points)
    try:
        route = road(coords)
    except requests.RequestException:
        return dict(zones=zones, geometry=None, km=None, warning="OSRM is unavailable.")
    except NoRoute as exc:
        return dict(zones=zones, geometry=None, km=None, warning=str(exc))
    return dict(zones=zones, geometry=route["geometry"], km=route["distance"] / 1000)


def predict(points, when):
    trip = preview(points)
    if trip["km"] is None:
        return trip
    zones = trip["zones"]
    a, b = [z["id"] for z in zones]
    time = pd.Timestamp(when)
    if not 2000 <= time.year <= 2050:
        raise ValueError("The calendar covers 2000–2050.")
    flat = 132 in (a, b) and any(z["borough"] == "Manhattan" for z in zones)
    row = np.array([[time.hour, time.weekday(), a, b, trip["km"],
                     int(time.date().isoformat() in CALENDAR)]], dtype=np.float32)
    fare = 70 if flat else float(v3("fare_amount").predict(row)[0])
    minutes = float(v3("duration_min").predict(row)[0])
    rates = error_rates()
    ref = references().get((a, b))
    return dict(**trip, flat=flat,
                fare=fare, minutes=minutes,
                fare_margin=fare * rates["fare_amount"] if rates and not flat else None,
                minutes_margin=minutes * rates["duration_min"] if rates else None,
                reference=round(ref, 2) if pd.notna(ref) else None)
