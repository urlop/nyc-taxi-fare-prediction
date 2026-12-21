"""Local route explorer plus the original Streamlit demo."""
import runpy
import shutil
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components

from src.demo.addresses import ISLANDS, search
from src.demo.map_routes import predict, preview, resources

APP = Path(__file__).parent
if st.query_params.get("view") == "classic":
    runpy.run_path(str(APP / "streamlit_app.py"), run_name="__main__")
    st.stop()

st.set_page_config(page_title="NYC Taxi · Rutas", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>header,footer,#MainMenu,.stAppDeployButton{display:none!important}
.stMainBlockContainer{padding:0!important;max-width:none!important}
.stApp {background:#f6f7f8} iframe{display:block}</style>""", unsafe_allow_html=True)


@st.cache_resource
def assets():
    directory = Path("/tmp/nyc-map")
    shutil.copytree("/leaflet", directory, dirs_exist_ok=True)
    shutil.copytree(APP / "map", directory, dirs_exist_ok=True)
    zones, estimator = resources()
    geo = zones[["geometry"]].copy()
    geo["zone"] = estimator.zones.Zone
    for zone, (name, _, _) in ISLANDS.items():
        geo.loc[zone, "zone"] = name
    geo.geometry = geo.geometry.simplify(0.000045)
    (directory / "zones.json").write_text(geo.to_json())
    return str(directory)


ui = components.declare_component("nyc_route", path=assets())
event = ui(reply=st.session_state.get("reply"), key="route_map", default=None)
if event and event["id"] != st.session_state.get("reply", {}).get("id"):
    reply = {"id": event["id"], "type": event["type"]}
    try:
        if event["type"] == "search":
            reply["i"] = event["i"]
            reply["places"] = search(event["query"])
        elif event["type"] == "preview":
            reply["trip"] = preview(event["points"])
        elif event["type"] == "estimate":
            reply["trip"] = predict(event["points"], event["when"])
    except requests.RequestException:
        reply["error"] = "No se pudo calcular la ruta. Inténtalo de nuevo."
    except ValueError as exc:
        reply["error"] = str(exc)
    st.session_state.reply = reply
    st.rerun()
