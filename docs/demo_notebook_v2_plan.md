# Plan: demo notebook v2 (final model, map and visualizations)

Branch: `feature/demo-notebook-v2`, created from `feature/route-distance` (commit `7c25113`).

## 1. Scope

| | |
|---|---|
| **Do** | Final demo notebook with the final model, the map and the comparison with the reference price |
| **Includes** | The test cases of task CT: the eight in [demo_cases.md](demo_cases.md) |
| **Excludes** | API and web interface (optional). The localhost app `app/demo_v2.py` was requested later and added as an extra |
| **Done when** | The notebook runs from end to end inside the Docker environment |

Covers FR-26 of [requirements.md](requirements.md). "V2" and "V3" alone are task names (notebook v2, maps); the models are "LightGBM V2" and "LightGBM V3".

## 2. Starting point

| Piece | Where |
|---|---|
| Estimator, cases and reference price | `src/demo/`, `app/route_reference.parquet` |
| Notebook v1 (five cases, tuned tree, no map) | `notebooks/demo_v1.ipynb` |
| Final model | `models/boosting/v2/lightgbm_*.joblib` |
| Zone maps and charts (task V3) | `src/visualization/nyc_maps.py`, merged from `feature/nyc-zone-maps` |
| Docker base with Jupyter (task F2) | `docker/`, `docker-compose.yml`, merged from `feature/docker-base` |
| Interactive route map | `app/map/`, `app/map_demo.py`, `src/demo/map_routes.py`; see [local_map.md](local_map.md) |

### The existing web map

The notebook builds on it and does not replace it.

- Same pickup gold (`#f2ba12`), drop-off teal (`#128978`) and A/B markers in the notebook maps.
- One $52 flat fare rule, in `src/demo/estimator.py`, used by both.
- Address search, terminals, islands and road routes stay in the web map.
- The notebook does not import `map_routes.py`, which needs `osmium` (not in `requirements.txt`).
- The web map is an optional live companion. It needs OSRM, `data/raw/NewYork.osm.pbf` and `models/boosting/v3_measured/`.

## 3. Decisions

1. **Final model: LightGBM V2** ([model_comparison.md](model_comparison.md)). LightGBM V3 uses the metered distance, unknown before a trip.
2. **Environment: the F2 Docker base**, not `compose.demo.yml`, which runs the web app and has no Jupyter.
3. **Static maps** (matplotlib), with the straight line between zone centroids that the model uses.
4. **JFK ↔ Manhattan is $52 by rule** in both directions (FR-09).
5. **New notebook** `notebooks/demo_v2.ipynb`, in English, committed without outputs. v1 is unchanged.
6. **Logic lives in `src/`.**

## 4. Steps

- [x] Merge `feature/docker-base` and `feature/nyc-zone-maps`.
- [x] Mount `app/` in Docker (the reference table is there).
- [x] Shared code: flat fare rule, `src/demo/comparison.py`, trip map and comparison charts, tests.
- [x] Notebook `demo_v2.ipynb`.
- [x] Run it in Docker (command in the [README](../README.md#final-demo-notebook)).
- [x] Update the README and `demo_cases.md`.
- [ ] Open the pull request (one review, see [CONTRIBUTING.md](../CONTRIBUTING.md)).

## 5. Acceptance criteria

- [x] The command ends with exit code 0 from a clean clone, with no files copied by hand.
- [x] The notebook uses LightGBM V2 and shows the eight cases with estimate and reference.
- [x] Case 1 shows $52 as a flat fare.
- [x] The trip maps and the zone maps are shown.
- [x] `pytest` passes in the container.
- [x] The notebook is in Git without outputs.
- [x] No API is added. The only web interface is the demo v2 app, requested after the first plan.

## 6. Open points

- The duration estimate is far from the reference in some cases (case 8: 34 vs 24 min). The reference is a median over all hours, so this is not necessarily an error; the notebook says so.
- The team has not yet approved the CT case list.
- The demo is on January 5, 2027.
