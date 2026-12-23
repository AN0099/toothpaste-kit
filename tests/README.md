# Tests

The test suite is `scripts/gates.sh --selftest`, the same command CI runs. Run it with `tests/run`
from the repository root, or by its path from anywhere. What each gate covers, and how each is shown
able to fire (by a planted positive, or by the tool's own selftest) before a clean result is
trusted, is in the header of `scripts/gates.sh` and in `CONTRIBUTING.md`.

Two gates read their cases from tables here, one case per row after the header row, so a new case
needs no code change. Each is tab-separated with no comment lines, so GitHub shows it as a table; a
field holding a double quote is written in double quotes with the quote doubled.

| File | Read by | Columns |
|---|---|---|
| `attribution-cases.tsv` | gate 14 in `scripts/gates.sh`, on `.githooks/commit-msg` | `expect` (block or allow); `trailer`, one line of a commit message, which the gate wraps in a subject, a body and a test author's sign-off, a `\n` splitting several trailers into lines |
| `branch-guard-cases.tsv` | `scripts/check-hooks.py`, on `hooks/hookify.branch-name-guard.local.md` | `expect`; `command`, a shell command as an agent would send it, the first being the near miss the guard describes |

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
