# CLAUDE.md

Loaded into every Claude Code session started in this directory. Keep it
short, and add a line only when something goes wrong twice.

## Where things are

- The provenance layer is `.agents/context/`; session logs go there.
- The standing files are listed in `index.md`, in this directory, under
  "Ensure These are Up-to-Date". Paths in this workspace are written from
  this directory.

## Conventions

- No completion claim is fact until verified by someone other than the
  claimer. Self-audit is not verification.
- Record work that passed your own checks as **self-checked, awaiting independent verification**.
  Leave a rerunnable check in the verification handoff described by `touch`.
- State a check's coverage, or it is not a check.
- Verify a check against a planted positive before believing a clean
  result.
- Two occurrences before a conclusion, including for a diagnosis.
- Two document layers, never mixed in one file.
- Record decisions and findings in this workspace's files, never only in
  the harness's own memory: work not written here did not happen.
- Describe people by their function, never by identity or biography. Check
  each mention for identifying detail on its own and together with what the
  files already hold, since details add up.
- Sensitive files: after generating one, stop and wait for the user to
  confirm explicitly that it may be deleted, then delete it. Never delete one
  on the assumption that it was already saved elsewhere.
- File names are lowercase by default; ALLCAPS only for a file a person must
  notice, such as `README.md`.

<!-- Add your own conventions below this line. -->

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
