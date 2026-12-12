# Deploy to a real throwaway cluster in CI; mock only production

There is no budget for a hosted cluster, but a fully mocked deployment would prove nothing about
the manifests. GitHub Actions can run kind for free, so the pipeline creates a real cluster,
deploys the image it just built, runs the smoke test and deletes the cluster. Only the production
deploy is mocked: it waits for approval, then renders the production manifests and prints what it
would apply.

## Consequences

- The smoke test is one script, shared by local kind and CI, so both check the same thing.
- The repository holds no cluster or cloud credentials. A request for one means the scope has
  changed and needs the user's decision.
- Approval gates and CodeQL are free here because the repository is public. Making it private
  could disable them.
