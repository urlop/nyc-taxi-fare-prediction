# NYC Taxi Fare Prediction

Machine learning model that estimates the fare and trip duration of an NYC yellow taxi trip before it starts, to power an app that shows riders the price in advance. Trained on 2022 NYC TLC yellow taxi trips (no weather data).

What the product must do (actors, functional and non-functional requirements): see [docs/requirements.md](docs/requirements.md).

## Folder structure

```
.
├── app/             # Streamlit demo (streamlit_app.py) and its route reference table
├── data/            # Not in git. raw/ = TLC downloads, processed/ = cleaned data
├── docker/          # Docker setup (phase F2)
├── docs/            # Project documentation (requirements.md = product requirements)
├── notebooks/       # EDA and experiments (NN_initials_topic.ipynb)
├── src/             # Python package
│   ├── data/        #   loading and cleaning
│   ├── demo/        #   estimates and reference prices shared by the demo notebook and the app
│   ├── features/    #   feature engineering
│   └── models/      #   training, evaluation and prediction
├── tests/           # pytest tests
├── requirements.txt
├── GETTING_STARTED.md
└── CONTRIBUTING.md
```

## New to the team?

Start with [GETTING_STARTED.md](GETTING_STARTED.md): the first steps checklist (setup, data download and your test commit).

## Setup

Requires **Python 3.10** (the whole team uses the same version, so results and pinned packages match).

```bash
git clone https://github.com/urlop/nyc-taxi-fare-prediction.git
cd nyc-taxi-fare-prediction

# Create the virtual environment with Python 3.10
# Windows:        py -3.10 -m venv .venv
# macOS / Linux:  python3.10 -m venv .venv

# Activate it
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate

pip install -r requirements.txt
```

Then download the TLC data into `data/raw/` following [data/README.md](data/README.md).

Check the setup with:

```bash
pytest
```

## Demo

An app that estimates the fare and duration of a trip (pickup zone, drop-off zone, date and time) with any of the saved models and shows what real trips on the same route cost. The trips used as examples are in [docs/demo_cases.md](docs/demo_cases.md).

```bash
streamlit run app/streamlit_app.py
```

It needs the zone tables in `data/processed/` (`python -m src.data.zone_distances`) and the saved models in `models/`. The reference table `app/route_reference.parquet` is in Git; rebuild it with `python -m src.demo.route_reference` after the splits in `data/processed/v2/` change. The same estimates are in the notebook `notebooks/demo_v1.ipynb`.

### Final demo notebook

`notebooks/demo_v2.ipynb` uses the final model (LightGBM V2) on the eight test cases, compares each estimate with the price of real trips and shows them on maps of New York City. Run it from end to end in Docker, from the repository root:

```bash
docker compose build
docker compose run --rm jupyter sh -c "python -m src.data.zone_distances && jupyter nbconvert --to notebook --execute notebooks/demo_v2.ipynb --output-dir data/processed/demo_v2 --ExecutePreprocessor.timeout=600"
```

To see the same results as a web page, with a clickable map, start demo v2 and open <http://localhost:8503>:

```bash
docker compose up demo                                   # with Docker
streamlit run app/demo_v2.py --server.port 8503          # or with the virtual environment
```

The map tiles and the Leaflet library are loaded from the internet.

The executed copy is written to `data/processed/demo_v2/` (not in Git). The first run needs internet to download the TLC zone shapefile and the May 2022 trips.

## Data preparation decisions

- [Pre-trip inputs and prediction targets](docs/targets_and_inputs.md) (pending Isaac and Ruby's approval).
- [Zone centroids and haversine distances](docs/zone_distances.md).
- [Train and test splits with geographic inputs](docs/data_card.md).

## Models

[Compare train and test scores](docs/model_comparison.md) · [Run the local route demo](docs/local_map.md)

[Train XGBoost and LightGBM and review the May 2022 results](docs/boosting.md).

## Contributing

Branch names, commit messages and notebook rules: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Team

See [TEAM.md](TEAM.md).
