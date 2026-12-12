# Digests pin the exact images. Update the tag and digest together.
FROM ghcr.io/astral-sh/uv:0.13.14@sha256:c27ad011934a5ce853963fef628d402706dac38f6621bf9ccdae416e8fb225e8 AS uv

FROM python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS python

FROM python AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# Dependencies change less often than our code, so they get their own cached layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project
COPY src ./src
RUN uv sync --locked --no-editable

FROM python
# The app never installs anything, so leave nothing to install with.
RUN pip uninstall --yes --root-user-action=ignore pip
WORKDIR /app
COPY --from=build /app/.venv ./.venv
COPY data ./data
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
# A number, because Kubernetes cannot tell whether a named user is root. The files stay owned by
# root, so the app cannot change its own code or data.
USER 10001:10001
EXPOSE 8050
# gunicorn needs somewhere to write worker heartbeats, and /dev/shm stays writable when the rest of
# the filesystem is read-only.
CMD ["gunicorn", "--config", "python:market_data_dashboard.gunicorn_config", \
     "--bind", "0.0.0.0:8050", "--worker-tmp-dir", "/dev/shm", "market_data_dashboard.wsgi:server"]
