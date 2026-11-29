# Partial captures: the rules `jot` and `touch` share

`session-log`, `session-close` and `daily-dashboard` are run by a person, because they are expensive
and because each one either decides something or certifies something. Between them the agent still
needs to record things as they happen. Two small skills cover that, `jot` for reasoning and `touch`
for standing-file facts. This file holds the rules both depend on, so neither restates them.

## A partial capture never reads as a full one

Both skills write something that looks like the output of a larger procedure. The defect to prevent
is a later reader, human or agent, taking a stack of partials as proof that the larger procedure
ran. So:

- **Every partial is marked in its heading**, with `[jot]` or `[touch]`, and the marker is the
  first thing after the time. A reader scanning headings sees what kind of entry it is before
  reading any of it.
- **Neither discharges anything.** A day with ten jots and no `session-log` before a compaction has
  lost what `session-log` would have kept. A day with twenty touches and no `session-close` was
  never closed.
- **The count is visible.** An orient tool counts partials written since the last close, so the
  debt shows at every orientation instead of accumulating silently. `scripts/reorient` resets the
  count at a close heading, such as one containing `session-close run`.

## Where they go

The day's capture file in the provenance layer, the same file `session-log` appends to, named by
the tree's always-loaded config. `jot` appends its entry there. `touch` edits a standing file and
then appends a one-line ledger entry there, so every standing-file edit made outside a close has a
dated trace in one place.

## Heading shape

```text
## HH:MM [jot] <what the stretch was>
## HH:MM [touch] <file>: <the fact, in a few words>
```

`HH:MM` comes from `date` at the moment of writing. Never write a placeholder minute or a time
ahead of the clock; a tree can gate both mechanically, though no gate in `scripts/gates.sh` does.

## When the agent calls them

At a clean boundary: right after a commit, a dispatch, or a closed decision, when the fact is fresh
and nothing else is mid-flight. Not in the middle of a task, and not as a substitute for the
person's `session-log` when compaction is near. Near compaction the right move is to prompt the
person to run `session-log`.

## Verification handoff

Use this form when the claimant's check passed and the queue status is
**self-checked, awaiting independent verification**. Keep the filled form in the day's capture
file under its own heading, and reference it from the dated queue note. Use one command block
per check.

```markdown
### Verification handoff for <task ID>

- Claimant and date
- Work to check (commit, or base commit and patch reference for uncommitted work)
- Working directory relative to the replay tree
- Prerequisites and setup commands, including any test inputs
- Coverage (the claim this check exercises)
- Expected exit code and required output or artifact
- Observed exit code and output or artifact from the claimant's run

Paste the exact commands in a fenced block labeled with the shell to use.
```

For example, a check of the workspace stubs would specify the kit root as its working directory,
Python 3 as its prerequisite, and exit code 0 as its expected result. Its coverage is the stubs'
agreement with the standing-document inventory. The commands field would contain:

```sh
python3 scripts/check-workspace-stubs.py
```

The verifier prepares the recorded work and prerequisites, then runs the block verbatim in the
specified shell and directory. The verifier compares the exit code and evidence with the expected
result and records their name, date, and result for the queue update.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
