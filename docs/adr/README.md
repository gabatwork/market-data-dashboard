# Decisions

| ADR | Decision |
|---|---|
| [0001](0001-ecb-rates-instead-of-yahoo-vod.md) | ~~Use ECB exchange rates, not Vodafone prices from Yahoo~~ Superseded by 0004 |
| [0002](0002-dash-instead-of-streamlit.md) | Use Dash, not Streamlit |
| [0003](0003-real-kind-deploy-mocked-production.md) | Deploy to a real throwaway cluster in CI; mock only production |
| [0004](0004-elexon-power-prices-instead-of-ecb-rates.md) | Use Elexon electricity prices, which have volume and support candlesticks |
| [0005](0005-argo-cd-for-production.md) | Release to production through Argo CD (mocked) |

## Smaller choices

Easy to reverse, so they get a line rather than an ADR.

| Choice | Reason |
|---|---|
| Python 3.14 | Still receives bug fixes (until October 2027) and Dash supports it. 3.13 has only had security fixes since October 2026 |
| uv | One tool for the Python version, lockfile and virtual environment, used locally, in CI and in the image |
| Kustomize | Built into `kubectl`, and three small overlays do not need Helm's templating |
| CSV baked into the image | The image is self-contained, and the file (about 0.85 MB for one year) is close to the 1 MiB ConfigMap limit |
| Official Python slim image | Matches our Python version exactly. A smaller base would save little, because the libraries alone take about 290 MB |
| GHCR | Free for public images, and the workflow's built-in token can publish, so no registry secret is stored |
| arm64 and amd64 images | Development is on Apple silicon; GitHub's standard runners and most cloud nodes are amd64 |
| Functions, with frozen dataclasses for results | The app loads data, calculates and draws. Nothing changes after startup, so classes holding state would add structure without a use. Add a class when something needs state that changes or several interchangeable versions |
| NodePort to reach kind | Traffic goes through the Service, as in production. `kubectl port-forward` would skip it, and a broken Service would pass the smoke test |
| No CPU limit | It would slow the app down even when the node has CPU to spare. Memory is limited |
| No ConfigMap | The app has no settings that differ between environments |
| Scanners run from official images, not third-party actions | Less outside code runs in the pipeline, and the same scripts work locally. Trivy's action was compromised in March 2026 |
| Scan fails only on high or critical vulnerabilities with a fix | Failing on ones nobody can fix yet would block every change. They are still listed in the log |
| Local kind before CI | Keeps manifest faults separate from pipeline faults |

## Deliberately left out

Helm and Terraform. They suit a real, long-lived environment, which this project does not have. The
README lists them as next steps.
