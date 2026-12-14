# GB electricity prices

A dashboard of British wholesale electricity prices, with the pipeline that tests it, packages it and
deploys it to Kubernetes. The prices are real: every half-hour for one year, read from a CSV when the
app starts.

| Daily candlesticks and volume | Price by day and time of day |
|---|---|
| ![Candlestick chart above volume bars](docs/images/candlesticks.png) | ![3D surface of prices](docs/images/surface.png) |

## Try it

With Docker:

```
docker run --rm -p 127.0.0.1:8050:8050 ghcr.io/gabatwork/market-data-dashboard:latest
```

Then open <http://127.0.0.1:8050>.

From source, with [uv](https://docs.astral.sh/uv/):

```
uv sync
uv run python -m market_data_dashboard
```

On a local Kubernetes cluster, with Docker, [kind](https://kind.sigs.k8s.io) and `kubectl`. This
creates the cluster, deploys the app and tests it. Then open <http://127.0.0.1:8070>:

```
scripts/kind_deploy.sh
scripts/kind_delete.sh   # when you have finished
```

## How it works

```mermaid
flowchart LR
    subgraph checks [Every pull request and every merge]
        direction TB
        T[Lint, types, unit<br>and browser tests]
        S[Secret, code and<br>vulnerability scans]
        I[Build the image and<br>run it locked down]
        I --> K[Deploy to a real<br>kind cluster]
    end
    checks -->|main only| G[Publish to GHCR<br>amd64 and arm64]
    G --> A{Manual<br>approval}
    A --> P[Release through<br>Argo CD<br>MOCK]
```

The app is a [Dash](https://dash.plotly.com) page served by gunicorn. It loads and checks the CSV
once, refuses to start if the data is bad, and never uses the network. In Kubernetes it runs as a
non-root user on a read-only filesystem.

| Folder | Contents |
|---|---|
| `src/` | The app |
| `tests/`, `browser_tests/` | Unit tests, and tests that drive the real page in a browser |
| `deploy/` | Kustomize manifests: a shared base, with local, CI and production versions, and the Argo CD application |
| `scripts/` | Deployment, smoke test, scans and data download, shared by CI and local use |
| `.github/` | Workflows and Dependabot |
| `docs/` | Decisions, data notes and the AI prompt log |

## What is real and what is mocked

| Real | Mocked |
|---|---|
| Linting, type checks, unit and browser tests | SonarQube |
| CodeQL, Trivy, gitleaks and Dependabot | Slack notification |
| Checks on the Dockerfile, scripts, workflows and manifests | Production release through Argo CD |
| Publishing the image, and deploying it to a throwaway cluster | |

Every log line from a mock starts with `MOCK:`. The approval before production is real. The release
behind it checks that the new image exists, then prints the change it would commit and the manifests
[Argo CD](https://argo-cd.readthedocs.io) would apply.

## Decisions

- [Elexon electricity prices](docs/adr/0004-elexon-power-prices-instead-of-ecb-rates.md), because
  their licence allows republishing, and they include volume
- [Dash rather than Streamlit](docs/adr/0002-dash-instead-of-streamlit.md), because it loads data
  once at startup and runs easily as several copies
- [A real cluster in CI, with only production mocked](docs/adr/0003-real-kind-deploy-mocked-production.md),
  because it costs nothing and tests the manifests properly
- [Argo CD for production](docs/adr/0005-argo-cd-for-production.md), because the pipeline then needs
  no access to the cluster

The [full list](docs/adr/README.md) includes smaller choices and what was left out.

## Known limits

- The image contains high-severity vulnerabilities in Debian packages that have no fix yet. The scan
  lists them, and fails only on those that can be fixed.
- Production blocks all outgoing connections. That rule is untested, because
  [kind's network plugin](deploy/overlays/local/kustomization.yaml) handles it incorrectly.
- Candlesticks are calculated from half-hourly average prices, not individual trades.

## Next steps

- **A real cluster:** create it with Terraform, install Argo CD, and turn the mocked release into a
  real one.
- **Helm:** worth adding if other teams need to install the app with their own settings.
- **Metrics and alerts:** request times and errors, so that a bad release is noticed.
- **Automatic data updates:** a scheduled job that runs `scripts/fetch_prices.py` and opens a pull
  request.

## How AI was used

Built with Claude Code on a paid Claude subscription. The [prompt log](docs/prompts.md) has the key
prompts, what each produced, and where the AI was wrong. The work was planned
and tracked as tasks in beads: [how that worked](.beads/README.md). [AGENTS.md](AGENTS.md) has what
another agent needs to carry on.

## Licence

The code is under the [MIT licence](LICENSE). The price data is not:

Contains BMRS data © Elexon Limited copyright and database right 2026, used under the
[BMRS open data licence](https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-bmrs-data/).
The data is provided for information only. [More about the data](docs/data.md).
