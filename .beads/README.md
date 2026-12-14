# How the work was planned

The project was planned and tracked in [beads](https://github.com/steveyegge/beads), a task tracker
that AI agents can use from the command line. It keeps the plan outside the AI's conversation, so work
can stop and resume, or pass to someone else, without losing track.

1. **Plan first.** Before any code, the work was split into 6 epics and 17 tasks. Each has acceptance
   criteria that say what "done" means.
2. **Let dependencies set the order.** A task stays blocked until the ones it needs are closed, and
   `bd ready` lists what can start next.
3. **Close with evidence.** Each task's closing note says what was finished or checked.
4. **Add work as it appears.** Browser tests for the chart controls, for example, became a task after
   manual testing found faults.

```mermaid
flowchart LR
    App[App running<br>locally] --> Kind[Container and<br>local Kubernetes]
    Kind --> Safety{Safety review<br>approved}
    Safety --> CI[CI pipeline] --> CD[CD pipeline] --> Docs[README]
```

The safety review shows why the order matters. This repo is public, so every CI task was blocked until
a person had approved the first push.

To browse the tasks, [install beads](https://github.com/steveyegge/beads) and run this in a clone:

```
bd init --prefix mdd --from-jsonl --stealth --skip-agents --skip-hooks
bd list --all       # every task, grouped by epic
bd show mdd-4s2.3   # the safety review: criteria, dependencies and outcome
```

Only a [text export](issues.jsonl) of the tasks is published. The beads database stays private,
because it [keeps old versions of edited text](../docs/public-repo-rules.md).
