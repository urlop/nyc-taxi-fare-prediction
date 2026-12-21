# Local NYC taxi demo

Open [the route map](http://127.0.0.1:8502/) or [the original demo](http://127.0.0.1:8502/?view=classic).
Only the web app is published, on loopback. OSRM and the search index run locally.
The browser loads background tiles from OpenStreetMap, which requires internet access.

## First run

Use Python 3.10 and Docker Desktop. On a fresh clone, if `src/demo/estimator.py`
is missing, load the shared demo files from [PR #14](https://github.com/urlop/nyc-taxi-fare-prediction/pull/14)
into the working tree. Skip this step once that PR is included.

```bash
git fetch origin pull/14/head
git restore --source=FETCH_HEAD --worktree -- app/streamlit_app.py app/route_reference.parquet src/demo/__init__.py src/demo/estimator.py src/demo/cases.py src/models/baseline_data.py models/linear models/tree models/boosting/v2
```

1. Download [NewYork.osm.pbf](https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf)
   from BBBike into `data/raw/`. Source © OpenStreetMap contributors.
2. Run `python -m pip install -r requirements.txt` and `python -m src.data.zone_distances`.
3. Place the LightGBM fare and duration files in `models/boosting/v2/` and
   `models/boosting/v3_measured/`. PR #14 supplies V2. To train V3, prepare
   the [May V2 splits](data_card.md) and run `python -m src.models.boosting --measured`.

## Start and stop

From the repository root with Docker Desktop running:

```powershell
docker compose -f compose.demo.yml up -d --build
docker compose -f compose.demo.yml logs -f app
```

Stop with `docker compose -f compose.demo.yml down`. Volumes retain the road network
and local address index. Restart the app after editing Python or map assets.

Run `docker compose -f compose.demo.yml exec -T app python app/check_airports.py`
to test both directions from Manhattan and Brooklyn and the offline fallback.

## Interpretation

Search for a street address or landmark, pick a suggestion, or click and drag A and B.
The route updates automatically. Click **Calcular viaje** to compare LightGBM V2 and V3.
Edits leave the previous estimate visible until you calculate again. Both versions use
local pickup hour and weekday. Minutes, year and holidays are ignored.
Use the TLC toggle to inspect the boundaries. Routing minimizes driving distance
on the downloaded network. OSRM can snap points to nearby roads within 350 meters.
The address index covers named places and addresses in the extract and is incomplete.

V2 uses zone centroids. V3 substitutes OSRM kilometers for metered distance at inference.
Its test scores with observed distances do not establish real-world routing accuracy.
The route view applies the historical $52 JFK–Manhattan rule in both directions.
Prices reflect May 2022 and exclude tips, tolls and surcharges. Newark (EWR)
shows standard-rate estimates only. Its special rate is outside the fare model,
and the training split has only 42 pickups there.

Search for JFK, LGA or EWR or click inside an airport zone and select a terminal.
The shortcuts use approximate points from the local OpenStreetMap extract, including
the parking area for LGA C. They are not verified taxi stands. If routing fails,
**Calcular viaje** still returns V2 for valid zones. V3 needs a road distance.

## Island transfers

Select an island by name or on the map. Accept the suggested Manhattan street
access near [The Battery](https://www.nps.gov/stli/planyourvisit/basicinfo.htm) for
Liberty or Ellis Island, or the [Battery Maritime Building](https://www.govisland.com/plan-your-visit/ferry)
for Governors Island. Click **Calcular viaje** for the taxi leg only. The estimate
excludes walking, waiting and ferry travel in either direction.

Test all six directions with `docker compose -f compose.demo.yml exec -T app python app/check_islands.py`.
