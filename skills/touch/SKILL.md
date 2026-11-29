---
name: touch
description: Agent-callable single-fact update to a standing file right after the work it records; one queue status, flag or state line, plus a ledger line. Never moves, resolves, rewrites or runs checks. Does not replace or satisfy session-close.
---

# When to Use

Use at a clean boundary to record a task that passed the claimant's checks or was verified by a
second party, an open question raised, or a state change a later session must see. Called by the agent.
The shared rules, marker and placement are in `docs/partial-captures.md`; read that first.

## The allowed edits

One fact per call, and only these kinds:

| Standing file | Allowed |
|---|---|
| Task queue | Set one task's status with the dated evidence described below |
| Open-threads log | Append one dated group before the resolved section |
| Manifest | Append one line to the current state section |

For **self-checked, awaiting independent verification**, add a dated queue note naming the
claimant and pointing to the [verification handoff](../../docs/partial-captures.md#verification-handoff).
The handoff records a check the claimant already ran. A second party reruns it on the recorded
work and checks the result against the expected evidence. After successful independent
verification, record completion with a dated note naming the verifier and what they verified.
If the rerun fails, record the discrepancy and keep the task open.

**The fact must have come from this session's work.** A touch records what just happened; it does
not correct what an earlier session wrote. A wrong line found in a standing file goes into the
open-threads log as a finding, and `session-close` fixes it.

Then append to the day's capture file:

```text
## HH:MM [touch] <file>: <the fact, in a few words>
```

Time from `date`. Build every edit with a script that asserts its anchor occurs exactly once, so a
missing or doubled anchor fails loudly instead of writing in the wrong place.

## What it must not do

- Mark a task complete on the claimant's word alone. Complete needs a second party, named in the
  note.
- Move a thread to the resolved log, delete a flag, or rewrite an existing line. Those are judgment
  over the whole record, and they are `session-close`'s.
- Run the dash sweep or any other check. Record prior check results with their attribution.
- Touch the operating handoff document. Its roster and conventions change by decision, not by
  event.

# Scope Pointer

- `session-close`: the full update of every standing file, with the sweep and the checks. Its close
  heading is where `scripts/reorient` resets the partial count, and a stack of touches does not
  discharge it.
- `jot`: the other partial. It records reasoning; this records facts.
- `daily-dashboard`: reads the standing files and checks them against the tree, so a touch that got
  a fact wrong is caught there if not before.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
