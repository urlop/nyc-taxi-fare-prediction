"""Shared map lookups and predictions for the local Streamlit demo."""
from functools import lru_cache
from zipfile import ZipFile

import geopandas as gpd
import joblib
import pandas as pd
import requests
from shapely.geometry import Point

from src.demo.addresses import ISLANDS, terminals
from src.demo.estimator import DemoEstimator, ROOT
from src.models.boosting import ROUTE_FEATURES, ZONES


BATTERY = dict(label="The Battery · State Street", lat=40.702911, lon=-74.014333)
MARITIME = dict(label="Battery Maritime Building · 10 South Street", lat=40.701336, lon=-74.011823)


@lru_cache
def resources():
    archive = ROOT / "data/raw/taxi_zones.zip"
    with ZipFile(archive) as z:
        shp = next(f for f in z.namelist() if f.endswith(".shp"))
    zones = gpd.read_file(f"zip://{archive}!{shp}").to_crs(4326).set_index("LocationID")
    return zones, DemoEstimator.from_files()


def locate(point):
    zones, est = resources()
    coord = Point(point["lon"], point["lat"])
    ids = zones.index[zones.covers(coord)]
    if not len(ids):
        raise ValueError("Selecciona un punto dentro de las zonas de taxi de Nueva York.")
    i = int(ids[0])
    if i in ISLANDS:
        return dict(id=i, name=ISLANDS[i][0], dock=MARITIME if i == 105 else BATTERY)
    return {"id": i, "name": est.zones.loc[i, "Zone"], "borough": est.zones.loc[i, "Borough"],
            "terminals": terminals(i)}


class NoRoute(ValueError):
    pass


@lru_cache(maxsize=128)
def road(coords):
    res = requests.get("http://osrm:5000/route/v1/driving/" + coords,
                       params={"overview": "full", "geometries": "geojson", "radiuses": "350;350"},
                       timeout=7)
    if res.status_code == 400:
        raise NoRoute("No hay ruta vial cercana. Mueve los puntos hacia una calle.")
    res.raise_for_status()
    route = res.json()["routes"][0]
    if not 0 < route["distance"] <= 160934:
        raise ValueError("Elige dos puntos distintos con una ruta de hasta 161 km.")
    return route


@lru_cache
def v3(target):
    return joblib.load(ROOT / "models/boosting/v3_measured" / f"lightgbm_{target}.joblib")


def preview(points):
    zones = [locate(p) if p else None for p in points]
    if not all(zones) or any("dock" in z for z in zones):
        return dict(zones=zones, geometry=None, km=None, needs_selection=True)
    coords = ";".join(f"{float(p['lon'])},{float(p['lat'])}" for p in points)
    try:
        route = road(coords)
    except requests.RequestException:
        return dict(zones=zones, geometry=None, km=None, warning="OSRM no está disponible.")
    except NoRoute as exc:
        return dict(zones=zones, geometry=None, km=None, warning=str(exc))
    return dict(zones=zones, geometry=route["geometry"], km=route["distance"] / 1000)


def predict(points, when):
    trip = preview(points)
    if trip.get("needs_selection"):
        return trip
    zones = trip["zones"]
    a, b = [z["id"] for z in zones]
    _, est = resources()
    time = pd.Timestamp(when)
    frame = pd.DataFrame([{"origin": a, "destination": b, "when": time}])
    baseline = est.estimate("lightgbm", frame).iloc[0]
    flat_fare = est.flat_fare(a, b)
    flat = flat_fare is not None
    estimate = None
    if trip["km"] is not None:
        row = pd.DataFrame([[time.hour, time.weekday(), a, b, trip["km"]]], columns=ROUTE_FEATURES)
        for col in ZONES:
            row[col] = pd.Categorical(row[col], categories=range(1, 264))
        fare = flat_fare if flat else float(v3("fare_amount").predict(row)[0])
        estimate = [fare, float(v3("duration_min").predict(row)[0])]
    ref = est.reference(a, b)
    return dict(**trip, flat=flat,
                direct=float(est.distances.loc[(a, b), "haversine_km"]),
                v2=[flat_fare if flat else float(baseline.fare), float(baseline.duration)],
                v3=estimate,
                reference=round(ref["ref_fare"], 2) if ref and pd.notna(ref["ref_fare"]) else None)
