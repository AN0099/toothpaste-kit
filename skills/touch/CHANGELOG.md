# CHANGELOG

## v4

The Scope Pointer says the partial count resets at `session-close`'s close heading, read by
`scripts/reorient`. No change to the procedure.

## v3

The task queue may hold **self-checked, awaiting independent verification**, with a dated note
naming the claimant and pointing to the verification handoff in `docs/partial-captures.md`. "What
it must not do" now allows recording a prior check result with its attribution, in place of never
stating that one passed. When to Use says "at a clean boundary", as `docs/partial-captures.md`
does. Part of #175.

## v2

The frontmatter description is shortened to fit the description gate (pull request #63). No change
to when the skill fires or to its procedure.

## v1 (initial generation)

Added in toothpaste-kit 0.2.0, with `jot` and the shared rules in `docs/partial-captures.md`. The
agent-callable update of one fact in a standing file, made right after the work it records.

**Why a narrow list of allowed edits.** One task status, one appended flag group, or one manifest
line. Each is an event that just happened. Moving a thread to the resolved log, deleting a flag or
rewriting a line is judgement over the whole record, and it stays with `session-close`. The operating
handoff document is excluded because its roster and conventions change by decision, not by event.

**Why only this session's facts.** A touch records what just happened and does not correct what an
earlier session wrote. A wrong line found in a standing file becomes a finding in the open-threads
log, and `session-close` fixes it.

**Why a second party before complete.** A task is not marked complete on the claimant's word alone;
the note names who verified it. This is the kit's standing rule that a completion claim needs a
party other than the one making it.

**Why the ledger line and the anchored edit.** Every touch appends a `[touch]` line to the day's
capture file, so each standing-file edit made outside a close has a dated trace in one place, and a
stack of touches is never taken as a close. Each edit asserts that its anchor occurs exactly once, so
a missing or doubled anchor fails loudly instead of writing in the wrong place.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
