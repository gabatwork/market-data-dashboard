# Market data dashboard

A Dash app that charts half-hourly British electricity prices and volumes from a CSV, packaged
for Kubernetes and shipped through GitHub Actions.

## Commands

- Set up: `uv sync`
- Run: `uv run python -m market_data_dashboard`, then open <http://127.0.0.1:8050>
- Run as production does: `uv run gunicorn --config python:market_data_dashboard.gunicorn_config
  market_data_dashboard.wsgi:server`
- Build the image: `docker build -t market-data-dashboard:dev .`
- Run it as Kubernetes will: `docker run --rm --read-only --cap-drop ALL --security-opt
  no-new-privileges -p 127.0.0.1:8060:8050 market-data-dashboard:dev`
- Deploy to a local cluster: `scripts/kind_deploy.sh`, then open <http://127.0.0.1:8070>. Remove it
  with `scripts/kind_delete.sh`.
- Use `kubectl` on that cluster: `KUBECONFIG=.kube/config kubectl -n market-data get pods`
- Check: `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`
- Check the Dockerfile, scripts, workflows and manifests: `scripts/check_config.sh`
- Browser tests: `uv run pytest browser_tests --browser-channel chrome`. Run them after changing the
  page, the charts or anything in `assets/`. Without Chrome installed, run
  `uv run playwright install chromium` once and drop the option. Add
  `--base-url http://127.0.0.1:8060` to test a running container instead.

## This repo is public

Treat every committed byte as permanent and world-readable. Read
[docs/public-repo-rules.md](docs/public-repo-rules.md) before committing, pushing, adding data,
or writing anything derived from a conversation.

## Settled decisions

Build on these. If new evidence contradicts one, show it to the user and let them decide.

- [docs/adr/](docs/adr/): read before changing the data source, web framework, deployment
  approach or image publishing, or before adding a tool. Its README also lists smaller choices
  and what was deliberately left out.
- [docs/data.md](docs/data.md): read before touching the CSV, the loader, or any figure
  calculated from the prices.

## Gotchas

- Dash answers **every** unknown path with the normal page and status 200, so a mistyped health path
  looks healthy. Check the body of `/healthz` and `/readyz`, not just the status.
- The server starts listening only after the prices load. Until then `/readyz` refuses connections
  rather than returning an error.
- The kind overlays allow outgoing connections only because kind's network plugin would otherwise
  block replies to visitors. Production keeps the strict rule, which kind therefore cannot test.
- After a rollout, old pods answer for a few more seconds. Wait until they are gone before testing.
- `.dockerignore` is an allow-list. A new file the image needs must be added there.

- The `production` environment is set up on GitHub, not in this repo: one required reviewer, and only
  `main` may deploy. A run on `main` stays "waiting" until someone approves or rejects it.
- The `production` branch named in `deploy/argocd/application.yaml` does not exist. The release that
  would create it is a mock.
- Tool versions in `scripts/check_config.sh`, `scripts/scan_image.sh` and the gitleaks and kind
  versions in `ci.yml` are updated by hand, because Dependabot does not read them.

## Working habits

- Work is tracked in [beads](https://github.com/steveyegge/beads): `bd ready` for what is next,
  `bd show <id>` for acceptance criteria. In a fresh clone, load the tasks first:
  `bd init --prefix mdd --from-jsonl --stealth --skip-agents --skip-hooks`
- After changing a task, run `scripts/export_tasks.sh` and commit `.beads/issues.jsonl` with the work.
  Task text is public, so write it accordingly.
- Mocked steps print `MOCK:` at the start of every log line, so nobody mistakes them for real.
- Log key prompts in [docs/prompts.md](docs/prompts.md) as soon as they arrive, before starting the
  work, then fill in the result and corrections before committing. A prompt is key if it starts a
  piece of work, changes a decision, or reports a fault or unwanted behaviour.
