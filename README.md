# Payment API

Payment API built with Flask and PostgreSQL.

[![CI](https://github.com/alexpnt/solid-works-payment-api/actions/workflows/ci.yaml/badge.svg?branch=master)](https:/
/github.com/alexpnt/solid-works-payment-api/actions/workflows/ci.yaml)


## Requirements

- [Docker](https://docs.docker.com/get-docker/) with Compose
- [uv](https://docs.astral.sh/uv/), to run the API locally or run the tests
- [just](https://just.systems), optional, for shortcuts
- Ports 7000 (API) and 5432 (database) free

## Run with Docker

```bash
docker compose up --build --wait
docker compose exec api flask --app payment_api.app db upgrade
curl http://localhost:7000/health/ready
```

The curl request should get `{"status":"ok"}`. The first compose command creates the database and loads
the base tables and sample data from `db/init.sql`.

## Run the API locally

Run the API on your machine, with only the database in Docker.

```bash
uv sync
cp .env.example .env
docker compose stop api          # frees port 7000 if the Docker API is running
docker compose up -d --wait db
uv run --env-file .env flask --app payment_api.app db upgrade
uv run --env-file .env flask --app payment_api.app run --port 7000
```

## Test

```bash
uv run pytest
```

The tests start their own temporary PostgreSQL, so Docker must be running.

## Stop

```bash
docker compose down
```

This keeps the data. To delete it as well, add `-v`.

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health/live` | The app is running |
| `GET /health/ready` | The app can reach the database (`503` if not) |

## Shortcuts

| Command | What it does |
|---|---|
| `just setup` | Install dependencies, `.env` and git hooks (once, before `just run`) |
| `just up` | Run the API and database in Docker |
| `just run` | Run the API locally, reloading on changes |
| `just test` | Run the tests |
| `just down` | Stop the containers |
