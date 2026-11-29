# CHANGELOG

## v10

The description names `session-log` as what this is not. The opening section is `# When
to Use`. The Scope Pointer names `jot` and `touch`, which hand this procedure work.
The close now says to head its capture entry `## HH:MM session-close run`, the heading
`scripts/reorient` reads as the close.

## v9

Phase 4 ends the report on what was done and what is still open, each stated plainly, and drops
"The human makes the close call". The close stays the human's; the report no longer asks for it.
No change to the procedure.

## v8

The description, shown in the `/` list, drops "this PKD" and "the six files that must stay current":
the kit defines neither, and the example workspace's manifest lists five. It now says the standing
files your manifest lists. No change to the procedure.

## v7

Phases 1 and 2 point to `examples/workspace/CLAUDE.md` for what a tree's provenance-layer and
standing-files lines look like, and say it is an example, not your tree's path. No change to the
procedure.

## v6

The scope pointer to `session-log` says it records decisions and findings, where it said it
captures reasoning, to match `session-log` v3. No change to the procedure. Untested against the
classifier stop that prompted `session-log` v3.

## v5

**BREAKING.** Migration: name your provenance layer in your `CLAUDE.md`. Where it names none,
phase 1 now stops and asks instead of writing to `agents/claude/context/`.

Three fixes, all found by a newcomer running the loop from the quickstart and reported in issue #11.

**Phase 1 named a directory from the tree it was written in.** Provenance went to
`agents/claude/context/`, while `session-log` already read the location from `CLAUDE.md`. The run
in the issue wrote to the right place anyway, because the agent followed `CLAUDE.md` over the
skill, which is the outcome this revision makes the instruction. It also says to stop and ask when
`CLAUDE.md` names nothing, the same rule `session-log` states. This removes a behavior, which
`docs/releasing.md` counts as breaking whatever the opening note said about substituting
filenames. It skips the deprecation window as a safety fix: the old default could write session
reasoning into a repository that later gains a public remote, the mixing the two-layer rule
forbids.

**Phase 3's dash sweeps used `grep -P`, which only GNU grep has.** Each command now builds the
character with `printf` and walks with `find`. That also folds the old "known coverage gap"
command into the main ones: the ignore-file wrapper problem it described is the reason every
sweep now drives its own walk, rather than a footnote under one of them. Tested under `sh` against
a planted file in a hidden directory, an exempt filename and an en dash, in the default and the C
locale. Not tested on BSD or macOS userland.

**The memory store check read as a requirement of every tree.** It named `.mcp.json`, a tier
directory and a procedure document that exist only in the tree this skill came from, so a new tree
could neither run it nor tell whether skipping it was allowed. It is now conditional on the tree
keeping a store, keeps the same check where one exists, and says to report "no store" rather than
skip silently. The guarantee is unchanged for every tree that has a store, so this is not a
weakening.

## v4

Two additions, both found by shipping `daily-dashboard` and running this repo's
own integration checklist against the result.

**A closing cross-reference section, which this file never had.** `skill-creation`
names it required and last in every `SKILL.md`. This skill shipped without one
through v3 and nobody noticed, because nothing checks. The immediate reason to add
it now is that `daily-dashboard` is the other half of this procedure's loop, and a
skill that does not name its counterpart leaves a reader no way to find out that
what it writes is meant to be read back. The section also names `session-log`,
shipped the same day, whose whole risk is being mistaken for a cheaper version of
this procedure. Three other skills in the repo are still
missing the same section; that is logged as an open thread rather than fixed here,
since each one needs its own boundaries stated rather than a template pasted in.

**A caveat on phase 3's memory containment check.** The check greps
`MEMORY_FILE_PATH` out of `.mcp.json` and confirms the path lands inside the
restricted tier. It reads a declaration, not the running server. A memory server
registered anywhere else the harness accepts one keeps running while this grep
passes against a config that no longer governs it, and the result is a check that
succeeds without meaning anything.

That is the same defect v3 fixed one section earlier in the same phase, in a
different disguise, which is the argument for writing it down rather than trusting
that the lesson generalized. The fix here is a caveat rather than a new command,
because the correct command depends on where the server was moved to, and a
specific one guessed now would be the third version of this same mistake.

## v3

Phase 3's dash sweep covered the em dash only, while the convention it enforces
bans an em dash and any punctuation substituting for the same grammatical
function. Measured 2026-09-04: 100 files carried an em
dash and the check found them, 73 carried an en dash and the check reported clean
on every one. The skill that warns about a check looking like coverage contained
one.

The fix is a second command reported as a review prompt rather than a gate.
**Alternative considered and rejected:** widening the pattern to flag en dashes
outside digit pairs. Measured before adopting, and it flagged `Mar 15 - Aug 30`
and `Apr-Jun 2026` across 54 files. Those are ranges. A gate that is mostly false
positives gets ignored inside a week, which is the standing finding from the
register-metric work. Ranges and separators were not mechanically separable here,
so the human reads the hits.

## v2

Phase 1 item 6 gained two named cases, both found by missing them. A file moved between sensitivity tiers leaves stale paths in every document that referenced it, and a description of its contents is content wherever that description sits. A document whose framing was overtaken still reads correctly sentence by sentence while arguing a superseded position.

Also added: a sweep for references by name has to drive its own directory walk. A recursive grep that honors ignore files will skip the tier tree and report clean, which is the failure mode where a check looks like coverage.

## v1 (initial)

End-of-session capture. Sweeps a session for reasoning, decisions, near misses,
and corrections that exist nowhere on disk, then updates the documents that must
stay current.

The problem it solves is that anything living only in a session is gone when the
session ends, including a completion claim resting on a skill mount that does not
survive it. This existed as a prompt a human had to remember to type. The skill is
now the trigger.

Two things are deliberate.

**Phase 1 is not skippable on the grounds that nothing comes to mind.** The
prompt that motivated the skill found six unrecorded items on a session where the
honest first answer was "nothing." Categories are asked separately for that
reason.

**Phase 4 forbids self-certification.** The procedure reports what was recorded
and what was checked and stops there. A completion claim is not a fact until
someone other than the claimant checks it, and an agent auditing its own session
is the claimant.

`disable-model-invocation` is set so the human decides when a session ends,
rather than an agent deciding it has finished.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
