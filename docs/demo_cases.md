# Demo test cases

Eight trips for the demo notebooks, covering airports, Manhattan, rush hour and short and long trips. Each one is a pickup zone, a drop-off zone and a pickup time inside the test week (May 25 to 31, 2022). The notebook `notebooks/demo_v1.ipynb` uses cases 1, 2, 5, 7 and 8; `notebooks/demo_v2.ipynb` uses all eight.

The reference columns are real May 2022 trips on the same route (all hours): the median fare and duration. For JFK to Manhattan the reference is the flat fare (rate code 2), because the fare models are trained on standard-rate trips only. Distance is the straight line between the two zone centroids.

| # | Category | Pickup zone (ID) | Drop-off zone (ID) | Pickup time | Distance (km) | Reference fare ($) | Reference duration (min) | Real trips | Why |
|---:|---|---|---|---|---:|---:|---:|---:|---|
| 1 | Airport (JFK, flat fare) | JFK Airport (132) | Midtown Center (161) | Thu 2022-05-26 14:00 | 20.3 | 52.00 (flat) | 52.8 | 3,801 | Thursday afternoon. JFK to Manhattan has a flat fare, so the model is not the fare to show. |
| 2 | Airport (LaGuardia) | LaGuardia Airport (138) | Upper East Side South (237) | Tue 2022-05-31 20:00 | 7.8 | 30.00 | 30.7 | 1,492 | Tuesday evening. Metered fare from an airport. |
| 3 | Manhattan to airport | Times Sq/Theatre District (230) | LaGuardia Airport (138) | Wed 2022-05-25 06:30 | 9.5 | 35.50 | 32.7 | 4,845 | Wednesday early morning. The most frequent Manhattan to LaGuardia route. |
| 4 | Manhattan | Times Sq/Theatre District (230) | Union Sq (234) | Sat 2022-05-28 14:00 | 2.2 | 9.50 | 12.6 | 2,292 | Saturday afternoon. Medium trip inside Manhattan. |
| 5 | Rush hour | Penn Station/Madison Sq West (186) | Upper East Side South (237) | Thu 2022-05-26 17:30 | 3.2 | 13.00 | 18.5 | 2,867 | Thursday evening peak. Same route as case 6. |
| 6 | Same route, night | Penn Station/Madison Sq West (186) | Upper East Side South (237) | Thu 2022-05-26 03:00 | 3.2 | 13.00 | 18.5 | 2,867 | Thursday at night. Shows how the hour changes the estimate for the same route. |
| 7 | Short trip | Midtown Center (161) | Midtown East (162) | Wed 2022-05-25 12:00 | 0.5 | 5.50 | 6.0 | 3,114 | Wednesday noon. Straight-line distance of about 0.5 km. |
| 8 | Long trip | West Village (249) | Washington Heights South (244) | Fri 2022-05-27 10:00 | 13.0 | 29.00 | 23.7 | 209 | Friday morning. About 13 km along Manhattan. |

## Review

- [ ] The team approved the list of cases.
