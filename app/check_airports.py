"""Run inside the demo container with OSRM online."""
import unittest
from unittest.mock import patch

import requests

from src.demo.addresses import AIRPORTS, search, terminals
from src.demo.map_routes import error_rates, predict

TIMES_SQUARE = dict(lat=40.758, lon=-73.98513)
BROOKLYN = dict(lat=40.67426, lon=-73.97016)
WHEN = "2026-05-01T14:00"


class AirportTests(unittest.TestCase):
    def test_round_trips(self):
        for zone, (code, _, _) in AIRPORTS.items():
            stops = terminals(zone)
            self.assertEqual(search(code)[:len(stops)], stops)
            for stop in stops:
                for city in (TIMES_SQUARE, BROOKLYN):
                    for i in (0, 1):
                        with self.subTest(stop=stop["label"], city=city, airport_index=i):
                            points = [city]
                            points.insert(i, stop)
                            trip = predict(points, WHEN)
                            self.assertEqual(trip["zones"][i]["id"], zone)
                            self.assertTrue(trip["geometry"]["coordinates"])
                            self.assertGreater(trip["km"], 0)
                            self.assertGreater(trip["fare"], 0)
                            self.assertGreater(trip["minutes"], 0)
                            self.assertAlmostEqual(trip["minutes_margin"] / trip["minutes"], error_rates()["duration_min"])
                            if zone == 132 and city == TIMES_SQUARE:
                                self.assertEqual(trip["fare"], 70)
                                self.assertIsNone(trip["fare_margin"])
                            else:
                                self.assertAlmostEqual(trip["fare_margin"] / trip["fare"], error_rates()["fare_amount"])

    @patch("src.demo.map_routes.road", side_effect=requests.Timeout)
    def test_offline(self, _):
        trip = predict([BROOKLYN, terminals(1)[0]], WHEN)
        self.assertNotIn("fare", trip)
        self.assertNotIn("minutes", trip)
        self.assertIn("OSRM", trip["warning"])
        self.assertTrue(trip["zones"][1]["terminals"])


if __name__ == "__main__":
    unittest.main()
