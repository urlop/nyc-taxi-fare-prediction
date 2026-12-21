"""Run inside the demo container with OSRM online."""
import unittest

from src.demo.addresses import search
from src.demo.map_routes import predict, preview


class IslandTests(unittest.TestCase):
    def test_dock_transfers(self):
        city = dict(lat=40.758, lon=-73.98513)
        when = "2026-05-01T14:00"
        for name, zone, dock_zone in [("Liberty Island", 103, 12), ("Ellis Island", 104, 12),
                                      ("Governors Island", 105, 88)]:
            island = search(name)[0]
            self.assertEqual(preview([island, None])["zones"][0]["id"], zone)
            for i in (0, 1):
                with self.subTest(island=name, endpoint=i):
                    points = [city]
                    points.insert(i, island)
                    offer = predict(points, when)
                    self.assertIsNone(offer["geometry"])
                    self.assertNotIn("v2", offer)
                    self.assertNotIn("v3", offer)
                    points[i] = offer["zones"][i]["dock"]
                    trip = predict(points, when)
                    self.assertEqual(trip["zones"][i]["id"], dock_zone)
                    self.assertTrue(trip["geometry"]["coordinates"])
                    self.assertGreater(trip["km"], 0)
                    for model in ("v2", "v3"):
                        fare, minutes = trip[model]
                        self.assertGreater(fare, 0)
                        self.assertGreater(minutes, 0)
                    print(name, "from dock" if i == 0 else "to dock", trip["km"], "km")


if __name__ == "__main__":
    unittest.main()
