"""The eight demo cases of ``docs/demo_cases.md``: pickup zone, drop-off zone and pickup time."""

import pandas as pd

# (number, category, pickup zone, drop-off zone, pickup time); the times are in the test week (May 25 to 31, 2022)
_CASES = [
    (1, "Airport (JFK, flat fare)", "JFK Airport", "Midtown Center", "2022-05-26 14:00"),
    (2, "Airport (LaGuardia)", "LaGuardia Airport", "Upper East Side South", "2022-05-31 20:00"),
    (3, "Manhattan to airport", "Times Sq/Theatre District", "LaGuardia Airport", "2022-05-25 06:30"),
    (4, "Manhattan", "Times Sq/Theatre District", "Union Sq", "2022-05-28 14:00"),
    (5, "Rush hour", "Penn Station/Madison Sq West", "Upper East Side South", "2022-05-26 17:30"),
    (6, "Same route, night", "Penn Station/Madison Sq West", "Upper East Side South", "2022-05-26 03:00"),
    (7, "Short trip", "Midtown Center", "Midtown East", "2022-05-25 12:00"),
    (8, "Long trip", "West Village", "Washington Heights South", "2022-05-27 10:00"),
]

CASES = pd.DataFrame(_CASES, columns=["case", "category", "origin", "destination", "when"]).set_index("case")


def cases(numbers=None):
    """All the cases, or only the ones with the given numbers."""
    return CASES if numbers is None else CASES.loc[list(numbers)]
