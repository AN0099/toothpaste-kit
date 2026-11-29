# CHANGELOG

## v6

Phase 1 names `--portable` for a harness other than Claude Code, so the PIN and TASK lines say
they were skipped instead of reading as clean. No change to the procedure. Part of #169.

## v5

Phase 1 runs `scripts/reorient` from the kit clone as `docs/quickstart.md` lays it out, naming the
workspace as `"$PWD"`, since the example workspace has no `scripts/` of its own. A tree with its own
copy still runs that copy. No change to the procedure. Part of #171.

## v4

Phase 1's pointer to prior art names `scripts/` and `bin/`, and `just --summary` only where the tree has a
justfile; it named a `just` recipe in a kit that ships no justfile. No change to the procedure.

## v3

The scope pointer to `session-log` says it records decisions and findings, where it said it
records reasoning, to match `session-log` v3. No change to the procedure. Untested against the
classifier stop that prompted `session-log` v3.

## v2

Phase 1 names the kit's own `scripts/reorient`, which now ships, in place of one tree's path. The
skill shipped its judging half without its observing half until this revision. No change to the
procedure.

## v1 (initial generation)

Added in toothpaste-kit 0.2.0. The cheap reorientation: after a compaction, a handoff or a return to
a session, before any belief about the state is acted on.

**Why the split between observing and orienting.** Observing which branch a tree is on, what mail
arrived and what is dirty is mechanical, so a script does it and the model reads one output.
Noticing that two records disagree is judgement, so the model does that and no script tries. An
unstructured reorientation spends eight to twelve exploratory commands on the mechanical half. This
spends one.

**Why the tree's own tool and not a new one.** The skill delegates observation to whatever state
tool the adopting tree already has, and says to extend that tool rather than run an ad hoc command,
so the next run has the same coverage. It was first written around a second, near-identical tool
built without checking for the first, and the duplicate was deleted the same session.

**Why it may be model-invoked.** It chooses nothing. It reads and reports, and the boundary that
most needs it, a compaction, is an event only the agent notices. `daily-dashboard` sets
`disable-model-invocation` because it chooses a day's priority; this skill has no such choice to
make, and it still ends without starting any work.

**Why it writes nothing.** Anything worth keeping belongs to `session-log` or `session-close`, and a
finding recorded in two places goes stale in one of them.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
