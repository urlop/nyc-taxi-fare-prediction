from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.demo.estimator import ROOT, missing_files

pytestmark = pytest.mark.skipif(bool(missing_files(ROOT)), reason="The zone tables are not built")


def app():
    at = AppTest.from_file(str(Path(ROOT) / "app/demo_v2.py"), default_timeout=90).run()
    assert not at.exception
    return at


def test_starts_on_a_custom_trip_for_today():
    at = app()
    assert at.session_state["case"] == 0
    assert at.date_input[0].value == pd.Timestamp.now(tz="America/New_York").date()


def test_cases_load_their_date_and_custom_trip_returns_to_today():
    at = app()
    at.sidebar.selectbox[0].set_value(5).run()
    assert at.metric[0].label == "Estimated fare" and at.metric[0].value == "$14.92"
    assert str(at.date_input[0].value) == "2022-05-26"
    at.sidebar.selectbox[0].set_value(0).run()
    assert at.date_input[0].value == pd.Timestamp.now(tz="America/New_York").date()
    at.sidebar.selectbox[0].set_value(1).run()
    assert at.metric[0].label == "Flat fare" and at.metric[0].value == "$52.00"


def test_map_click_sets_the_pickup_zone():
    at = app()
    at.session_state["clicked"] = 230
    at.run()
    assert not at.exception
    assert at.session_state["origin"] == 230 and at.session_state["case"] == 0
