# NYC Taxi · Local demo

Start Docker Desktop or Docker Engine with Compose v2. Run this command at the repository root.

```sh
docker compose -f compose.demo.yml up -d --build
```

Open [NYC Taxi](http://127.0.0.1:8502/) once the app is healthy. Check progress with
`docker compose -f compose.demo.yml ps -a` and stop with `docker compose -f compose.demo.yml down`.

The image includes the two fitted LightGBM models, error rates, training medians and
TLC zone boundaries from `app/runtime/`. It also includes the calendar and charts
from `app/map/`. No local Python setup, trip files, training or API key is required.

The first run caches the [BBBike New York road extract](https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf)
(about 155 MB), builds the OSRM network and indexes addresses. Allow several minutes.
An existing `data/raw/NewYork.osm.pbf` is reused when initializing the map volume.
The map and address index persist across restarts. Source © OpenStreetMap contributors.
The browser needs internet access for map tiles. Only the app is published on loopback.
Rebuild after changing the packaged files.

Run the route tests with `docker compose -f compose.demo.yml exec -T app python -m unittest app.check_airports app.check_islands`.

## Share with ngrok

In the repository root, create or edit
`.env` and set `NGROK_AUTHTOKEN=` to your [ngrok authtoken](https://dashboard.ngrok.com/get-started/your-authtoken).
Keep this file private. Git ignores it.

```powershell
docker compose -f compose.share.yml up --attach ngrok
```

Share the HTTPS address after `url=` in the tunnel log. Anyone with the link can
access the Streamlit app, including test mode. OSRM stays internal.
Keep Docker and the terminal running. Press Ctrl+C to stop the stack, or run
`docker compose -f compose.share.yml stop ngrok` in another terminal to stop
only public access. The local startup command does not start a tunnel.

## Interpretation

Search for a street address or landmark, pick a suggestion, or click and drag A and B.
The route updates automatically. Click **Estimate trip** for LightGBM V3 estimates.
Edits leave the previous estimate visible until you calculate again. V3 uses
local pickup hour, weekday and a holiday flag. The date field displays the New York
holiday name immediately. The calendar covers 2000–2050, including observed dates.
Use the TLC toggle to inspect the boundaries. Routing minimizes driving distance
on the downloaded network. OSRM can snap points to nearby roads within 350 meters.
The address index covers named places and addresses in the extract and is incomplete.

V3 substitutes OSRM kilometers for metered distance at inference.
Each ± margin equals the prediction times the test WAPE for that target.
WAPE divides total absolute error by total absolute observed value.
Rates come from the October–December 2024 holdout.
These global rates use recorded distances and do not guarantee coverage for
individual rides. Fixed fares have no fare margin. Older metrics files without
`test.wape` show no margins.
Its test scores with observed distances do not establish real-world routing accuracy.
The route view applies the $70 JFK–Manhattan rule in both directions.
Prices reflect 2023–2024 and exclude tips, tolls and surcharges. Newark (EWR)
shows standard-rate estimates only. Its special rate is outside the fare model.

Search for JFK, LGA or EWR or click inside an airport zone and select a terminal.
The shortcuts use approximate points from the local OpenStreetMap extract, including
the parking area for LGA C. They are not verified taxi stands. If routing fails,
the app shows a warning because V3 needs a road distance.

## Island transfers

Select an island by name or on the map. Accept the suggested Manhattan street
access near [The Battery](https://www.nps.gov/stli/planyourvisit/basicinfo.htm) for
Liberty or Ellis Island, or the [Battery Maritime Building](https://www.govisland.com/plan-your-visit/ferry)
for Governors Island. Click **Estimate trip** for the taxi leg only. The estimate
excludes walking, waiting and ferry travel in either direction.


## Test mode and charts

**Test mode** shows ten short (≤3 km) and ten long (≥15 km) trips from October–December 2024.
Each group includes five trips with the lowest combined absolute
relative errors and five near the group's fare and duration MAEs. The latter
minimize the sum of distances from each MAE divided by that MAE. Each ordered
zone pair appears once per group. Each set of five includes one holiday trip and
four ordinary trips, ranked separately. Only standard fares
between distinct zones qualify. Newark, ferry islands and JFK–Manhattan are
excluded. These selected examples use recorded distance. The dashed line joins
centroids because the source has no exact endpoints.

**View charts** compares V3 with the recorded values. City charts summarize 74,021,843 cleaned trips across all 24 months of 2023–2024, including special fares. They group by local hour, weekday or weekend, pickup zone and borough. The map shows pickup-zone
medians for zones with at least 30 trips. The moon button saves the theme locally.

## Rebuild V3

Optional for maintainers only. Use Python 3.10. The full run used 32 GB of RAM.

```sh
python -m pip install -r requirements.txt -r requirements-history.txt
python -m src.data.zone_distances
python -m src.features.calendar_ny
python -m src.data.download_history
python -m src.data.history
python -m src.models.history
python -m src.models.evaluate_history calendar base
python -m src.demo.runtime
python -m src.demo.build_gallery
python -m pytest -q
docker compose -f compose.demo.yml up -d --build
```

Keep the exported models, metrics, reference table and gallery together in the same release.
