"""Demo v2 on localhost: the final model, the eight test cases and a clickable map of taxi zones.

The web version of ``notebooks/demo_v2.ipynb``. Run from the repository root: ``streamlit run app/demo_v2.py``
"""

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # so that `src` can be imported when Streamlit runs this file

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
import streamlit.components.v1 as components  # noqa: E402

from src.demo.cases import CASES  # noqa: E402
from src.demo.comparison import compare_trips  # noqa: E402
from src.demo.estimator import FINAL_MODEL, MODELS, DemoEstimator, missing_files  # noqa: E402
from src.visualization import (aggregate_zone_metrics, load_raw_trips, load_zone_geometries,  # noqa: E402
                               plot_model_vs_reference, plot_nyc_choropleth_pair, prepare_trip_metrics)

DEFAULT_CASE = 5
st.set_page_config(page_title="NYC Taxi · Demo v2", page_icon="🚕", layout="wide")
st.title("🚕 NYC taxi fare and duration · demo v2")
st.caption(f"Final model: {MODELS[FINAL_MODEL][0]} (V2), next to what real trips cost and lasted in May 2022.")

missing = missing_files(ROOT)
if missing:
    st.error("Missing files: " + ", ".join(f"`{m}`" for m in missing) +
             ". Build the zone tables with `python -m src.data.zone_distances`.")
    st.stop()


@st.cache_resource
def resources():
    """Estimator, zone polygons and the folder the map component is served from."""
    est = DemoEstimator.from_files(ROOT)
    zones = load_zone_geometries(ROOT / "data/raw/taxi_zones.zip", ROOT / "data/raw/taxi_zone_lookup.csv")
    folder = Path(tempfile.gettempdir()) / "nyc-map-v2"
    folder.mkdir(exist_ok=True)
    shutil.copy(ROOT / "app/map_v2/index.html", folder / "index.html")
    geo = zones.set_index("locationid")[["geometry", "Zone"]].rename(columns={"Zone": "zone"})
    geo.geometry = geo.geometry.simplify(15)  # feet
    (folder / "zones.json").write_text(geo.to_crs(4326).to_json(), encoding="utf-8")
    return est, zones, str(folder)


est, zones, folder = resources()
zone_map = components.declare_component("nyc_zone_map_v2", path=folder)
ids = sorted(int(i) for i in est.centroids.index)


def zone_label(zone):
    return f"{est.zones.loc[zone, 'Zone']} · {est.zones.loc[zone, 'Borough']} ({zone})"


def today():
    """Today in New York, the time zone of the pickups."""
    return pd.Timestamp.now(tz="America/New_York").date()


def use_case():
    number = st.session_state.case
    if not number:
        st.session_state.day = today()
    else:
        row = CASES.loc[number]
        when = pd.Timestamp(row.when)
        st.session_state.update(origin=est.zone_id(row.origin), destination=est.zone_id(row.destination),
                                day=when.date(), clock=when.time(), next_end="A (pickup)")


def custom_trip():
    st.session_state.case = 0


state = st.session_state
if "origin" not in state:   # start on a custom trip for today, with the route and time of the default case
    state.case = DEFAULT_CASE
    use_case()
    state.case = 0
    use_case()
if "clicked" in state:  # a map click is applied before the widgets are created
    end = "origin" if state.next_end.startswith("A") else "destination"
    state[end] = state.pop("clicked")
    state.next_end = "B (drop-off)" if end == "origin" else "A (pickup)"
    state.case = 0

st.sidebar.header("Test cases")
st.sidebar.selectbox("Load a case", [0, *CASES.index], key="case", on_change=use_case,
                     format_func=lambda n: "Custom trip" if n == 0 else f"{n}. {CASES.category[n]}")
st.sidebar.caption("The eight cases of `docs/demo_cases.md`.")

left, right = st.columns([2, 3], gap="large")
with left:
    st.selectbox("A · Pickup zone", ids, key="origin", format_func=zone_label, on_change=custom_trip)
    st.selectbox("B · Drop-off zone", ids, key="destination", format_func=zone_label, on_change=custom_trip)
    a, b = st.columns(2)
    a.date_input("Pickup date", key="day", on_change=custom_trip)
    b.time_input("Pickup time", key="clock", step=900, on_change=custom_trip)

    frame = pd.DataFrame([{"origin": state.origin, "destination": state.destination,
                           "when": pd.Timestamp.combine(state.day, state.clock)}])
    row = compare_trips(est, frame).iloc[0]
    has_fare, has_duration = pd.notna(row.ref_fare), pd.notna(row.ref_duration)
    flat = row.fare_source != "model"
    st.metric("Flat fare" if flat else "Estimated fare", f"${row.fare:.2f}",
             f"{row.fare_diff:+.2f} $ vs reference" if has_fare else None, delta_color="off")
    st.metric("Estimated duration", f"{row.duration:.0f} min",
             f"{row.duration_diff:+.1f} min vs reference" if has_duration else None, delta_color="off")
    if flat:
        st.info(f"JFK and Manhattan have a flat fare. The model alone says \\${row.model_fare:.2f}.")
    else:
        st.caption(f"Likely fare \\${row.fare_low:.2f} to \\${row.fare_high:.2f}.")
    st.caption(f"Likely duration {row.duration_low:.0f} to {row.duration_high:.0f} min.")
    if has_fare:
        st.write(f"**Reference:** \\${row.ref_fare:.2f} and {row.ref_duration:.0f} min, from {row.ref_trips:,} real trips.")
    else:
        st.warning("No comparable real trips on this route, so there is no reference fare.")

with right:
    point = lambda zone: [float(est.centroids.latitude[zone]), float(est.centroids.longitude[zone])]
    click = zone_map(origin=state.origin, destination=state.destination, a=point(state.origin),
                     b=point(state.destination), next=state.next_end, key="map", default=None)
    if click and click["id"] != state.get("last_click"):
        state.last_click = click["id"]
        if click["zone"] in ids:
            state.clicked = click["zone"]
            st.rerun()

st.divider()
cases_tab, city_tab = st.tabs(["The eight test cases", "New York City by zone"])
with cases_tab:
    result = compare_trips(est, CASES)
    table = pd.DataFrame({
        "Category": CASES.category, "Trip": CASES.origin + " -> " + CASES.destination,
        "Fare ($)": result.fare, "Reference ($)": result.ref_fare, "Duration (min)": result.duration,
        "Reference (min)": result.ref_duration, "Fare source": result.fare_source}).round(2)
    st.dataframe(table, width="stretch")
    for args in (("fare", "ref_fare", "USD", "Fare by test case"),
                 ("duration", "ref_duration", "Minutes", "Duration by test case")):
        fig, _ = plot_model_vs_reference(result, *args)
        st.pyplot(fig)
        plt.close(fig)


@st.cache_data(show_spinner="Reading the May 2022 trips...")
def zone_stats():
    trips = prepare_trip_metrics(load_raw_trips(ROOT / "data/raw/yellow_tripdata_2022-05.parquet"), month="2022-05")
    return aggregate_zone_metrics(trips, group_col="pulocationid", min_trips=30)


with city_tab:
    st.write("Median fare and duration of the real trips of May 2022 by pickup zone.")
    if st.toggle("Draw the maps (reads 3.5 million trips)"):
        fig, _ = plot_nyc_choropleth_pair(zones, zone_stats(), stat="median", min_trips=30)
        st.pyplot(fig)
        plt.close(fig)
