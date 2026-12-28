"""Configuration tests for the F2 Docker base setup (no daemon required)."""

from pathlib import Path
import shutil
import subprocess

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
IN_CONTAINER = Path("/.dockerenv").exists()


@pytest.mark.skipif(IN_CONTAINER, reason="Host Docker build files are not mounted inside the container")
def test_dockerfile_pinned_python_and_requirements():
    dockerfile = (REPO_ROOT / "docker/Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.10-slim" in dockerfile
    assert "COPY requirements.txt ." in dockerfile
    assert "pip install -r requirements.txt" in dockerfile
    assert "PYTHONPATH=/app" in dockerfile
    assert "EXPOSE 8888" in dockerfile


@pytest.mark.skipif(IN_CONTAINER, reason="Host Docker build files are not mounted inside the container")
def test_dockerignore_excludes_data_and_secrets():
    ignore_lines = {
        line.strip()
        for line in (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    for required in (".git", ".venv", ".env", "data/raw/*.parquet", "data/raw/*.zip", "models/"):
        assert required in ignore_lines, f"Missing '{required}' in .dockerignore"


@pytest.mark.skipif(IN_CONTAINER, reason="Host Docker build files are not mounted inside the container")
def test_docker_compose_yaml_services_and_volumes():
    compose = yaml.safe_load((REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]
    assert "jupyter" in services
    assert "train" in services

    for name in ("jupyter", "train"):
        svc = services[name]
        assert svc["build"]["dockerfile"] == "docker/Dockerfile"
        volumes = set(svc["volumes"])
        for mount in ("./app:/app/app:ro", "./data:/app/data", "./src:/app/src", "./notebooks:/app/notebooks", "./tests:/app/tests"):
            assert mount in volumes, f"Service '{name}' missing volume '{mount}'"
        assert "nyc-taxi-net" in svc["networks"]

    assert "train" in services["train"].get("profiles", [])
    assert compose["networks"]["nyc-taxi-net"]["driver"] == "bridge"


@pytest.mark.skipif(IN_CONTAINER, reason="Host Docker build files are not mounted inside the container")
def test_docker_readme_documents_commands():
    readme = (REPO_ROOT / "docker/README.md").read_text(encoding="utf-8")
    for cmd in ("docker compose build", "docker compose up jupyter", "docker compose run --rm train"):
        assert cmd in readme, f"Missing command '{cmd}' in docker/README.md"


def test_docker_compose_cli_config_valid():
    if shutil.which("docker") is None:
        return
    res_cfg = subprocess.run(
        ["docker", "compose", "config"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_cfg.returncode == 0, res_cfg.stderr

    res_svc = subprocess.run(
        ["docker", "compose", "--profile", "train", "config", "--services"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_svc.returncode == 0, res_svc.stderr
    svc_names = {line.strip() for line in res_svc.stdout.splitlines() if line.strip()}
    assert {"jupyter", "train"}.issubset(svc_names)
