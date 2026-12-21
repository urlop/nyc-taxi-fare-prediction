# NYC Taxi Fare Prediction

Machine learning model that estimates the fare and trip duration of an NYC yellow taxi trip before it starts, to power an app that shows riders the price in advance. Trained on 2022 NYC TLC yellow taxi trips (no weather data).

What the product must do (actors, functional and non-functional requirements): see [docs/requirements.md](docs/requirements.md).

## Folder structure

```
.
├── data/            # Not in git. raw/ = TLC downloads, processed/ = cleaned data
├── docker/          # Docker setup (phase F2)
├── docs/            # Project documentation (requirements.md = product requirements)
├── notebooks/       # EDA and experiments (NN_initials_topic.ipynb)
├── src/             # Python package
│   ├── data/        #   loading and cleaning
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
