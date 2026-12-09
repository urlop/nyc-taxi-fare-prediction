import numpy as np
import pytest

pytest.importorskip("geopandas", reason="Install requirements-geo.txt for geographic tests")

from src.data.zone_distances import haversine_km


def test_one_degree_at_equator():
    # Independent known scale: one degree of longitude at the equator ~111.195 km.
    assert haversine_km(0, 0, 0, 1) == pytest.approx(111.195, abs=0.001)


def test_identical_and_antipodal_points():
    assert haversine_km(40.7, -74, 40.7, -74) == 0
    assert haversine_km(0, 0, 0, 180) == pytest.approx(20015.114, abs=0.001)


def test_pairwise_broadcasting():
    lat = np.array([0, 0])
    lon = np.array([0, 1])
    result = haversine_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
    np.testing.assert_allclose(result, [[0, 111.195], [111.195, 0]], atol=0.001)
