# Use Dash, not Streamlit

The app must read its CSV at startup and run well on Kubernetes. We chose Dash because it is a
Flask app: the CSV loads once when the process starts, and a readiness endpoint can report that.
Streamlit would have needed less code, but it reruns its script for each session, so the load
would happen on the first visit, and its in-memory session state usually needs sticky sessions
once there is more than one replica.

## Consequences

- Keep callbacks stateless: each result depends only on the callback's inputs and the read-only
  data loaded at startup. Any replica can then answer any request.
- gunicorn serves the app. Dash's development server and debug mode are for local use only,
  because debug mode exposes internals.
