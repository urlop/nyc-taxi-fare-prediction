# Docker Base Environment (Phase F2)

Reproducible Python 3.10 container setup for **training scripts, tests, and Jupyter Lab**. This corresponds to task **F2** (base image with pinned dependencies and mounted data volumes). Packaging the selected final model into a standalone demo image belongs to task **F3**.

For the broader multi-service container architecture notes, see [README_Docker.md](../README_Docker.md).

---

## Files

| File | Purpose |
|---|---|
| `docker/Dockerfile` | Builds the `python:3.10-slim` base image with `requirements.txt` pinned packages and `src/` code. |
| `docker-compose.yml` | Defines the `jupyter` service (default) and the `train` profile service on a shared `nyc-taxi-net` bridge network. |
| `.dockerignore` | Excludes `.git`, `.venv`, caches, secrets, raw/processed data files, and model artifacts from the build context. |

---

## Quick Start

Run all commands from the **repository root**:

```bash
# 1. Build the base image
docker compose build

# 2. Start Jupyter Lab (http://localhost:8888)
docker compose up jupyter

# Or override the host port
JUPYTER_PORT=8890 docker compose up jupyter
```

### Run Tests & Scripts via the `train` Service

```bash
# Run the pytest suite inside the container
docker compose run --rm train

# Generate zone centroids and haversine distances
docker compose run --rm train python -m src.data.zone_distances

# Run any custom training or data script
docker compose run --rm train python -m src.<module>
```

---

## Volumes & Data Handling

Both services mount project directories from the host into `/app`:

| Host Path | Container Path | Notes |
|---|---|---|
| `./app` | `/app/app` | Read-only. Demo code and the reference table `route_reference.parquet`. |
| `./notebooks` | `/app/notebooks` | Notebooks persist on host; remember to clear outputs before committing. |
| `./src` | `/app/src` | Live package source changes without rebuilding. |
| `./data` | `/app/data` | Raw TLC downloads (`data/raw/`) and generated outputs (`data/processed/`). Never baked into the image or committed to git. |
| `./tests` | `/app/tests` | Unit tests executed by `pytest`. |
| `./docs` | `/app/docs` | Project documentation. |
| `./models` | `/app/models` | Saved model artifacts (persisted locally, ignored by git). |

Download TLC data into `data/raw/` on the host before running notebooks (see [data/README.md](../data/README.md)).

> **Security note:** For local development convenience, the default Jupyter command runs with an empty token and password. Do **not** expose port `8888` to an untrusted or public network without setting `--ServerApp.token=<secret>` or adding an authenticated reverse proxy.
