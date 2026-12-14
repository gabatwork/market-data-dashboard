# Public repo rules

Deleting something after a push does not undo it: clones, forks and caches may keep it.

## Before the first push

The user approves the first public push after seeing the full file list and any risks. Scan the
files and the whole git history, not just the latest commit: `gitleaks git .`

## Before every commit

Turn on the check for secrets, personal email addresses and home folder paths once per clone. It needs
[gitleaks](https://github.com/gitleaks/gitleaks).

```
git config core.hooksPath .githooks
```

## What stays out

| Risk | Do this instead |
|---|---|
| Personal email in commits | Use the GitHub no-reply address in this repo's local git config. Check with `git log --format='%ae %ce'` |
| Secrets, keys, kubeconfigs | Keep them outside the repo. `.gitignore` is a safety net, not a control |
| Raw AI transcripts | Write a summary by hand. Transcripts contain emails, local paths and account details |
| The beads database | Publish only `.beads/README.md` and `.beads/issues.jsonl`, which `scripts/export_tasks.sh` writes. The database keeps old versions of edited text, and may hold sync credentials and private agent notes |
| Who requested this project | Describe the work in our own words, without naming the requester or quoting their brief |
| Data we may not redistribute | Record the licence terms in an ADR before committing the file |
| Home directory paths | Use paths relative to the repo |

## The running app

- Keep `showSendToCloud` off on every chart. Plotly 7 turns it on by default, and it adds a button
  that uploads the chart to Plotly Cloud.
- Load scripts, styles and fonts from the app itself, so that visiting the page contacts no one else.

## Workflows

- Start each workflow with read-only `permissions` and widen them per job.
- Pin third-party actions to a full commit SHA, because tags can be moved.
- Use `pull_request`, not `pull_request_target`, which gives code from forks access to secrets.
- Pull requests build images but never publish them.
