# stage 1: build dependencies
FROM python:3.15-slim-trixie AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /bin/uv
ENV UV_PYTHON_DOWNLOADS=0 \
  UV_COMPILE_BYTECODE=1 \
  UV_LINK_MODE=copy

WORKDIR /app
# Dependencies first, so code changes do not reinstall them.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --no-editable


# stage 2: image to run
FROM python:3.15-slim-trixie

RUN useradd --system --no-create-home --uid 10001 app

WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY migrations ./migrations
ENV PATH="/app/.venv/bin:$PATH"

USER 10001
EXPOSE 7000
CMD ["gunicorn", "payment_api.app:create_app()", "--bind=0.0.0.0:7000", "--workers=2", "--access-logfile=-"]
