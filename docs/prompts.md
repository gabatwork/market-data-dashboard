# AI usage and key prompts

Built with Claude Code on a paid Claude subscription, using Claude Opus 5.5. Prompts are
edited for length, clarity and privacy. The last part of each entry records where the AI was wrong,
or where checking changed the plan.

## 1. Planning

> I'd like to do a planning stage where we go back and forth on architectural decisions and create
> beads for the tasks. I have OrbStack and kind locally, and think it makes sense to get the Python
> application running locally first, then move on to CI/CD.

**Result:** a proposed architecture with four open questions, and an extra stage, local kind,
between the app and CI.

## 2. Challenging assumptions and public exposure

> If at any point I make an incorrect assumption, don't take it as fact; highlight it so we can
> re-think. Let's go public so it's easy to share, but it is paramount that we don't put anything
> compromising there. Highlight any risks to me first. Why Python 3.13 when my local is 3.9?

**Result:** a list of public-repo risks, an approval gate before the first push, and 23 beads
(6 epics and 17 tasks).

**Corrected:**

- The AI had suggested committing Vodafone prices. Checking Yahoo's terms showed they cannot be
  redistributed, so the source became the ECB.
- The AI had suggested Python 3.13. Checking support dates showed it now gets only security fixes,
  so we moved to 3.14. The local 3.9 was not an option: it is out of support and too old for
  current Dash.

## 3. Recording decisions and scaffolding

> Document architectural decisions, such as going for the European Central Bank over Yahoo and why.
> Create a docs/ folder and add anything another agent might find useful, so they don't have to
> question the decisions. Start the scaffold.

**Result:** the decision records, data notes, public-repo rules, `AGENTS.md` and the Python project
skeleton.

## 4. Questioning the data source

> Is there no other dataset that we can use which would enable us to add candlesticks and volume?

**Result:** a switch from ECB exchange rates to Elexon electricity prices, then the download script,
loader and tests.

**Corrected:**

- The AI had settled on ECB data without looking for an openly licensed source with volume. The
  question led to a better one, and removed the need for a synthetic surface.
- Checking the data showed that a price of 0 with a volume of 0 means nobody traded. Reading it as a
  real price would have put false £0 lows on the candlesticks.

## 5. Building the price page

> Build the price page and commit it locally. From an architectural planning perspective, does an
> object-oriented design make sense for this project, or would it add structure we don't need?

**Response:** only lightly. Classes earn their place when state changes over time or when several
versions of something must be interchangeable. This app loads one file, calculates and draws, and
nothing changes after startup, so a class such as `PriceService` would only wrap functions and make
them harder to test. Functions do the work, and small frozen dataclasses (`Summary`, `PricePoint`)
hold the results. A second data source would change the answer: a shared interface with one class per
source would then make sense. The decision is recorded in the [decision list](adr/README.md).

**Result:** the page with candlesticks, a half-hourly line, volume and summary figures.

**Corrected:** opening the page in a browser found faults that the first passing tests had missed.

- The tooltip left out volume.
- Choosing a single day broke the candlestick chart. The AI's first fix caused browser errors and its
  second made the candle invisible. Only the screenshot showed that. A test now covers the cause.

## 6. Testing the chart toolbar

> Test the buttons on top of the chart, some of them are not working. For example, box select should
> cancel when you click on it again. Also, make the buttons always show, not only when hovering over
> them.

**Result:** every button tested in both views. Clicking an active tool again now cancels it and
clears the selection, the toolbar is always visible, and zooming keeps the volume bars whole. Buttons
that did nothing useful were removed.

**Corrected:** the AI had checked the charts but not the toolbar, so it missed these.

- A default "Share chart" button uploaded the chart to Plotly Cloud. Dash's documentation says it is
  off by default, but Plotly 7 turns it on. It is now off, with a test.
- Box and lasso select could not be cancelled, and did nothing on the half-hourly line.

## 7. Questioning the toolbar features

> What is the point of the lasso select? Evaluate, and if you decide there is no point, remove it. The
> zoom out feature seems useless when the whole graph already fits the display; it should only be
> active after zooming in.

**Result:** lasso removed, because candles run in date order and box select covers every useful
selection. Zoom out is disabled at the full view, and no longer overshoots into empty space.

**Corrected:** retesting showed that the AI's fix in entry 6 was faulty. After a box selection was
cancelled, the next drag was ignored or brought the selection back, because Dash redraws from its own
copy of the chart and had not been told about the change.

## 8. Stretching the price axis

> I'm not seeing prompts.md being updated. Add a feature to shrink and expand the candlesticks,
> similar to trading apps, where the Y axis shows a smaller or bigger range by clicking and dragging.

**Result:** dragging the price axis up stretches the prices and dragging it down shrinks them.
Double-clicking resets it. Prompts are now logged when they arrive, not when the work is committed.

**Corrected:** the first version only responded in a 20-pixel strip beside the chart and ignored drags
on the price labels. A browser test caught it.

## 9. Browser tests and the price surface

> Yes, add the browser tests, then build the surface tab. I'm also still not seeing the prompts in
> the file, are they in the main branch?

**Result:** a browser test suite that runs the real app, and a 3D surface of real prices by day and
London time of day. The prompts were on `main`, but only locally, because nothing had been pushed.

**Corrected:**

- Breaking the code on purpose showed that one new browser test could not fail for the fault it was
  meant to catch. It was rewritten.
- The AI kept the wrong "reset camera" button, which jumped to a generic viewpoint. A browser test
  caught it.
- The surface tooltip left out the time of day, which only a screenshot showed.

## 10. Health endpoints and production server

> Yes, build the health endpoints and production server.

**Result:** `/healthz`, `/readyz` and a gunicorn setup that loads the prices once and refuses to start
on bad data. The tests start the real server, including one that shows debug mode stays off.

**Corrected:** checks on the running server found two surprises. This gunicorn version opens an admin
socket in the home directory by default, now turned off. Dash also returns status 200 for unknown
paths, so later health checks must look at the response body.

## 11. Container image

> Yes, write the Dockerfile and test it in OrbStack.

**Result:** a two-stage image with pinned bases, run as a non-root user on a read-only filesystem. The
same 17 browser tests pass against the container. Under load (600 full-year requests, 20 at a time)
it peaked at 338 MB, which sets the Kubernetes memory limit.

**Corrected:** the AI's earlier estimate of 190 MB, measured outside a container, was too low.

## 12. Kubernetes manifests and local cluster

> Yes, write the manifests and deploy to local kind.

**Result:** Kustomize manifests for local, CI and production, and one command that goes from no
cluster to a tested deployment. Updating under constant traffic and killing a pod lost no requests. A
deliberately broken release failed with its cause in the log, while the old version kept serving.

**Corrected:**

- The first deployment was healthy but unreachable. The smoke test found it, and testing one change
  at a time traced it to how kind's network plugin handles the rule against outgoing connections.
- The first smoke test to pass was answered by the old pod, so it could have approved a broken
  release. The script now waits until old pods are gone.

## 13. Safety review before publishing

> Yes, install gitleaks and run the safety review.

**Result:** every file and the whole git history scanned, with no secrets or personal details found.
Every later commit is now checked for both.

## 14. CI pipeline

> Yes, build the CI workflows and open the pull request.

**Result:** quality checks, browser tests, configuration checks, secret and vulnerability scans, and an
image published only from `main`. SonarQube and Slack are labelled mocks. Each configuration check and
the vulnerability scan was shown to fail on a planted fault.

**Corrected:** ShellCheck found weaknesses in the AI's own deploy scripts.

## 15. Sharing the task list safely

> I noticed we've gitignored everything to do with beads. I would like to have them in the repo so
> someone else could pick up where I left off. Is there a safe way to include them? What sort of
> sensitive data are we trying to keep out, and can we do it without including such data?

**Response:** yes. The risk is in the database, which keeps old versions of edited text and can hold
sync credentials and private agent notes. The task list itself is safe once reviewed, so only a text
export is published. A fresh clone can load it and continue.

**Result:** the export, a script that writes it, and a commit check for personal details.

**Corrected:** the AI had planned to leave the task list until the end, and had named every task ID
after a private folder. The IDs and two descriptions were changed before publishing.

## 16. Deployment pipeline

> Yes, build the deployment pipeline and open the pull request.

**Result:** every run deploys the image it just built to a real, throwaway cluster, then updates it.
After publishing, a mocked production deploy waits for approval and prints the exact manifests.

**Corrected:** the AI's first pipeline let only one run on `main` proceed at a time, so one run waiting
for approval would have held up every later one.

## 17. README and licence

> Yes, write the README, add the MIT licence and open the PR.

**Result:** the README, with every quick start route run from a fresh clone, and the licence, which
covers the code but not the price data.

## 18. Argo CD for the production release

> In the production release, instead of `kubectl apply`, can we mock it being deployed with Argo CD?

**Result:** the mocked release now commits the approved image's digest to Git for Argo CD to pick up,
so the pipeline would need no cluster access. The Argo CD configuration is checked against its schema.
