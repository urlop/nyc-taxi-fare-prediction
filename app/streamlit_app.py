"""Streamlit demo: estimated fare and duration of an NYC yellow taxi trip, next to what real trips cost.

Run from the repository root: ``streamlit run app/streamlit_app.py``
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # so that `src` can be imported when Streamlit runs this file

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.demo.cases import CASES  # noqa: E402
from src.demo.estimator import DEFAULT_MODEL, MODELS, WEEKDAYS, DemoEstimator, missing_files, time_inputs  # noqa: E402


def usd(amount):
    """Dollars for markdown text: Streamlit reads two bare $ signs in a line as a math formula, so the sign is escaped."""
    return f"\\${amount:.2f}"


FEW_TRIPS = 30  # fewer real trips than this on a route make the reference weak
DEFAULT_CASE = 5
CASE_LABELS = {n: f"{n}. {row.category}: {row.origin} to {row.destination}" for n, row in CASES.iterrows()}

st.set_page_config(page_title="NYC taxi fare and duration", page_icon="🚕", layout="wide")
st.title("🚕 NYC yellow taxi: estimated fare and duration")
st.caption("Estimates from models trained on May 2022 trips, next to what real trips on the same route cost and lasted.")

missing = missing_files(ROOT)
if missing:
    st.error("Some files the demo needs are missing: " + ", ".join(f"`{m}`" for m in missing) +
             ". The zone tables come from `python -m src.data.zone_distances` and the reference table from "
             "`python -m src.demo.route_reference` (see the Demo section of the README).")
    st.stop()


@st.cache_resource
def get_estimator():
    return DemoEstimator.from_files(ROOT)


est = get_estimator()
available = est.available_models()
if not available:
    st.error("No model files found in `models/`. Run `python -m src.models.linear` and `python -m src.models.tree`.")
    st.stop()


def use_case():
    """Fill the trip with one of the demo cases and estimate it."""
    number = st.session_state.case
    if number:
        row = CASES.loc[number]
        when = pd.Timestamp(row.when)
        st.session_state.update(origin=row.origin, destination=row.destination, day=when.date(), clock=when.time(),
                                trip=dict(origin=row.origin, destination=row.destination, when=when))


def submit_trip():
    """Estimate the trip typed in the form (it is no longer one of the demo cases)."""
    state = st.session_state
    state.trip = dict(origin=state.origin, destination=state.destination, when=pd.Timestamp.combine(state.day, state.clock))
    state.case = 0


if "trip" not in st.session_state:   # the first trip shown is the default case
    st.session_state.case = DEFAULT_CASE
    use_case()

# sidebar: model and demo cases
st.sidebar.header("Model")
model = st.sidebar.selectbox("Model used for the estimate", available, format_func=lambda m: MODELS[m][0],
                             index=available.index(DEFAULT_MODEL) if DEFAULT_MODEL in available else 0)
st.sidebar.header("Demo cases")
st.sidebar.selectbox("Load a case", [0, *CASES.index], key="case", on_change=use_case,
                     format_func=lambda n: "Custom trip" if n == 0 else CASE_LABELS[n])
st.sidebar.caption("The cases are listed in `docs/demo_cases.md`.")

# the trip
names = est.zone_names()
with st.form("trip_form"):
    left, right = st.columns(2)
    left.selectbox("Pickup zone", names, key="origin")
    right.selectbox("Drop-off zone", names, key="destination")
    left, right = st.columns(2)
    left.date_input("Pickup date", key="day")
    right.time_input("Pickup time", key="clock", step=900)
    st.form_submit_button("Estimate trip", type="primary", on_click=submit_trip)

trip = st.session_state.trip
frame = pd.DataFrame({"origin": [trip["origin"]], "destination": [trip["destination"]], "when": [trip["when"]]})
hour, weekday = time_inputs(frame.when)
st.info(f"**Model input:** {WEEKDAYS[weekday[0]]} (weekday {weekday[0]}), hour {hour[0]}. The model only uses the weekday "
        "and the hour, not the date, and it does not know about holidays: Memorial Day (Monday, May 30) is a normal Monday.")

estimates = {m: est.estimate(m, frame).iloc[0] for m in available}
chosen = estimates[model]
ref = est.reference(trip["origin"], trip["destination"])
has_fare_ref = ref is not None and pd.notna(ref["ref_fare"])
flat = has_fare_ref and ref["ref_basis"] == "flat fare"

st.header(f"{trip['origin']} to {trip['destination']}")
if trip["origin"] == trip["destination"]:
    st.warning("Pickup and drop-off are in the same zone: the distance between zone centroids is 0, so the model cannot tell a "
               "short trip from a long one and the estimate is less reliable.")

fare_col, duration_col = st.columns(2)
with fare_col:
    st.subheader("Fare")
    if flat:
        st.metric("Flat fare", f"${ref['ref_fare']:.2f}")
        st.info("This route has a **flat fare** (rate code 2), so the app shows the flat fare, not a model estimate. "
                f"For comparison, the model says {usd(chosen.fare)}; it was trained on standard-rate trips only.")
    else:
        delta = f"{chosen.fare - ref['ref_fare']:+.2f} $ vs the reference" if has_fare_ref else None
        st.metric("Estimated fare", f"${chosen.fare:.2f}", delta, delta_color="off")
        error = est.typical_error(model, "fare_amount")
        if error is not None:
            st.caption(f"Typical error of this model: about {usd(error)}, so roughly {usd(max(chosen.fare - error, 0))} "
                       f"to {usd(chosen.fare + error)}.")
with duration_col:
    st.subheader("Duration")
    delta = f"{chosen.duration - ref['ref_duration']:+.1f} min vs the reference" if ref is not None else None
    st.metric("Estimated duration", f"{chosen.duration:.0f} min", delta, delta_color="off")
    error = est.typical_error(model, "duration_min")
    if error is not None:
        st.caption(f"Typical error of this model: about {error:.1f} min, so roughly {max(chosen.duration - error, 0):.0f} "
                   f"to {chosen.duration + error:.0f} min.")

st.subheader("Reference: real trips on this route")
if ref is None:
    st.warning("There are no real trips on this route in May 2022, so there is no reference.")
else:
    fare_text = (f"{ref['ref_basis']} {usd(ref['ref_fare'])} (middle half of the trips: {usd(ref['ref_fare_low'])} to "
                 f"{usd(ref['ref_fare_high'])}), from {ref['ref_trips']:,} trips" if has_fare_ref else "no standard-rate trips")
    st.write(f"**Fare:** {fare_text}. **Duration:** median {ref['ref_duration']:.0f} min.")
    if has_fare_ref and ref["ref_trips"] < FEW_TRIPS:
        st.warning(f"Only {ref['ref_trips']} real trips behind this reference: take it with care.")
    st.caption("The reference is the median of the real trips of May 2022 on the same route at any hour. The model also sees "
               "the hour and the weekday, so a rush-hour trip can be above it and a night trip below it.")

st.subheader("All the models on this trip")
table = pd.DataFrame({"Fare ($)": {MODELS[m][0]: estimates[m].fare for m in available},
                      "Duration (min)": {MODELS[m][0]: estimates[m].duration for m in available}})
if ref is not None:
    table.loc["Reference (real trips)"] = [ref["ref_fare"], ref["ref_duration"]]
st.dataframe(table.round({"Fare ($)": 2, "Duration (min)": 1}), width="stretch")

with st.expander("How to read this"):
    st.markdown("""
- The models only know the pickup and drop-off **zone**, the **weekday**, the **hour** and the distance between the zone centroids. Traffic, weather, events and the real route are not inputs.
- The **typical error** is the mean absolute error of the model on the test week (May 25 to 31, 2022), not a guarantee for one trip.
- Flat fares (JFK to and from Manhattan) and other rate codes are outside the fare model.
- The estimates are for May 2022 prices and traffic.
""")
