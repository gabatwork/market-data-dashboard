#!/usr/bin/env bash
# Write the task list to .beads/issues.jsonl, the only part of beads that is published.
# The database beside it stays private: it keeps old versions of text that was edited later.
set -euo pipefail
cd "$(dirname "$0")/.."

export_file=$(mktemp)
trap 'rm -f "$export_file"' EXIT
bd export --output "$export_file"
# In order of ID, so that a change to one task is a change to one line.
python3 - "$export_file" > .beads/issues.jsonl <<'PYTHON'
import json
import sys

with open(sys.argv[1]) as file:
    tasks = [json.loads(line) for line in file if line.strip()]
for task in sorted(tasks, key=lambda task: task["id"]):
    print(json.dumps(task, ensure_ascii=False))
PYTHON
