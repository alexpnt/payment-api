set dotenv-load

flask := "uv run flask --app payment_api.app"

# List the available commands
default:
  @just --list

# Install dependencies, create .env and turn on the git hooks
setup:
  uv sync
  test -f .env || cp .env.example .env
  uv run pre-commit install

# Start the local database
db:
  docker compose up -d --wait db

# Apply migrations first, then run the API
run: upgrade
  docker compose stop api
  {{flask}} run --debug --port 7000

# Apply database migrations
upgrade: db
  {{flask}} db upgrade

# Create an empty migration: just revision "add payments table"
revision message:
  {{flask}} db revision -m "{{message}}"

# Run the tests: just test, or just test tests/test_health.py
test *args:
  uv run pytest {{args}}

# Run the coverage report
coverage:
    uv run pytest --cov

# Lint, format and type-check every file
check:
  uv run pre-commit run --all-files

# Run the push checks without pushing
check-push:
  uv run pre-commit run --hook-stage pre-push --all-files

# Build and run the API and database in Docker
up:
  docker compose up --build --wait
  docker compose exec api flask --app payment_api.app db upgrade

# Stop the containers, keeping the data
down:
  docker compose down

# DELETE the local database and recreate it from db/init.sql and the migrations
reset-db:
  docker compose down -v
  docker compose up -d --wait db
  {{flask}} db upgrade
