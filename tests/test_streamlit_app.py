import datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.demo.cases import CASES
from src.demo.estimator import DemoEstimator, missing_files

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app" / "streamlit_app.py")
pytestmark = pytest.mark.skipif(bool(missing_files(ROOT)), reason="the zone tables are not built (data/ is not in Git)")


def run_app():
    return AppTest.from_file(APP, default_timeout=120).run()


def metric(at, label):
    return next(m for m in at.metric if m.label == label)


def submit(at):
    next(b for b in at.button if b.label == "Estimate trip").click()
    return at.run()


def test_app_starts_with_the_default_case_and_shows_fare_and_duration():
    at = run_app()
    assert not at.exception
    assert metric(at, "Estimated fare").value.startswith("$") and metric(at, "Estimated duration").value.endswith("min")
    assert at.header[0].value == "Penn Station/Madison Sq West to Upper East Side South"
    assert "Thursday (weekday 3), hour 17" in at.info[0].value


def test_loading_a_case_fills_the_trip_and_a_flat_fare_route_shows_the_flat_fare():
    at = run_app()
    at.sidebar.selectbox(key="case").select(1).run()   # JFK to Midtown Center
    assert not at.exception
    assert at.selectbox(key="origin").value == "JFK Airport" and at.selectbox(key="destination").value == "Midtown Center"
    assert metric(at, "Flat fare").value == "$52.00"
    assert not any(m.label == "Estimated fare" for m in at.metric)


def test_two_dates_with_the_same_weekday_and_hour_give_the_same_estimate():
    at = run_app()
    first = (metric(at, "Estimated fare").value, metric(at, "Estimated duration").value)
    at.date_input(key="day").set_value(datetime.date(2022, 6, 9))   # May 26 and June 9, 2022 are both Thursdays
    at = submit(at)
    assert not at.exception and "Thursday (weekday 3), hour 17" in at.info[0].value
    assert (metric(at, "Estimated fare").value, metric(at, "Estimated duration").value) == first
    at.date_input(key="day").set_value(datetime.date(2022, 6, 10))   # a Friday
    at = submit(at)
    assert "Friday (weekday 4), hour 17" in at.info[0].value


def test_every_demo_case_runs_and_uses_zone_names_that_exist():
    est = DemoEstimator.from_files(ROOT)
    assert set(CASES.origin) | set(CASES.destination) <= set(est.zone_names())
    at = run_app()
    for number in CASES.index:
        at.sidebar.selectbox(key="case").select(number).run()
        assert not at.exception, number
        assert at.header[0].value == f"{CASES.origin[number]} to {CASES.destination[number]}"


def test_the_model_selector_only_lists_models_with_files():
    at = run_app()
    options = at.sidebar.selectbox[0].options
    assert "Decision tree, tuned" in options and len(options) == len(set(options))
    for name in options:   # every listed model can estimate the default trip
        at.sidebar.selectbox[0].select(name).run()
        assert not at.exception, name
