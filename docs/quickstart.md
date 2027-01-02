# Quickstart

Six steps, in order, from nothing to a first session log on disk. Each step
ends with what you should now see. If you see something else, stop there:
the steps after it assume it worked.

Steps 1 through 4 set up the workspace. Steps 5 and 6 cover both an
interactive Claude Code session and an agent running in another harness.
[The installing guide](installing.md) covers other ways to install.
To try the kit without installing its dependencies on your machine, run
these steps inside [the starter container](../containers/starter/README.md),
which holds them all and needs only Podman on the host.

## What you will have at the end

A workspace directory that Claude Code starts in, holding the files the
kit's skills read, with every skill installed into it except the optional
ones step 4 names. You will have run one
skill, `session-log`, and it will have written a file. That file is the
point of the kit: **if work is not written into the store, it did not
happen.**

## 1. Check the prerequisites

You need git, a POSIX shell on Linux, and an agent that can read and
write files in the workspace. For the Claude Code paths, you also need a
Claude account and Claude Code installed; use the
[Claude Code setup guide](https://code.claude.com/docs/en/setup) if
`claude --version` fails. On another harness, leave that line out.

```sh
claude --version
git --version
ls ~/toothpaste-kit ~/tpkit-workspace
```

**You should now see** a Claude Code version (unless you left that line
out), a git version number and
`No such file or directory` for both paths. If either path
exists, stop: the steps below create both, and this page does not cover
installing over an existing copy. If you already have a clone, or must work
in another folder, follow [the subsection after step 2](#if-you-already-have-a-clone-or-must-work-in-a-given-folder) instead.

## 2. Clone the kit

```sh
git clone https://github.com/AN0099/toothpaste-kit.git ~/toothpaste-kit
```

**You should now see** `~/toothpaste-kit/skills/` and
`~/toothpaste-kit/examples/workspace/` when you run:

```sh
ls -A ~/toothpaste-kit/skills ~/toothpaste-kit/examples/workspace
```

`-A` shows the hidden `.agents` folder in the example workspace.

The clone is the kit. Your own work never goes inside it, so that updating
the kit never touches your work.

### If you already have a clone, or must work in a given folder

Skip the clone above and the copy in step 3. Set the two paths once, then
copy with them:

```sh
kit=~/toothpaste-kit
dest=~/tpkit-workspace
test ! -e "$dest" && cp -R "$kit/examples/workspace" "$dest"
```

Put your clone's path in `kit` and your folder in `dest`. If `dest`
already exists, nothing is copied and `test` exits 1: choose a folder that
does not exist yet. In the steps after this one, read `$kit` for
`~/toothpaste-kit` and `$dest` for `~/tpkit-workspace`.

## 3. Copy the example workspace

```sh
cp -R ~/toothpaste-kit/examples/workspace ~/tpkit-workspace
ls -A ~/tpkit-workspace ~/tpkit-workspace/.agents
```

**You should now see** `.agents`, `CLAUDE.md` and `index.md` in the
workspace, and `context`, `lead-handoff.md`, `task-queue.json`,
`threads-flagged.md` and `threads-resolved.md` in `.agents`.

These are the standing files the skills read. `CLAUDE.md` tells every
session where the others are: the session logs go in `.agents/context/`, and
`index.md` lists the files that must stay current. The rest are stubs with
comments saying what goes in them, plus a starter task in
`task-queue.json` to verify the files listed in `index.md` exist.

The workspace is not a git repository, and the kit does not need it to
be. To keep a history of your own files, run `git init` in it.

To try a delegated first task, ask the agent to choose and report the
first eligible task from `.agents/task-queue.json`. It takes the first
`pending` task in file order assigned to it or with a null assignee.
On a fresh desk that is `TK-001`. Ask the agent to do the task when
you want it to begin. See [Task queue](standing-documents.md#task-queue)
for the entry fields and statuses.

## 4. Install the skills into the workspace

```sh
~/toothpaste-kit/scripts/link-skills.sh ~/tpkit-workspace/.claude/skills
```

It prints its plan before writing anything; add `--dry-run` to see that
plan without writing (docs/installing.md has the detail).

**You should now see** the plan, then one `link` line per skill it installs and an
`optional` line for each skill left out, then a summary line ending
`0 skipped, into` and the workspace's `.claude/skills` path, and a last
line saying the optional skills were not linked.

The default run links every skill but the optional ones. The optional
skills are `daily-review`, `weekly-review` and `monthly-review`, the review
skills. Each reads a lane-board tool that this kit does not yet ship, so
the script links them only when given `--all`.

Each skill is now a symlink into the clone, so updating the clone updates
the skills. It also means the agent must be allowed to read the clone, not
only the workspace: step 5 starts Claude Code with `--add-dir` for that
reason, and another harness needs the same access to `~/toothpaste-kit`.

## 5. Load the workspace config

Use the workspace from step 3 as the agent's working directory.

Running Claude Code with no one at the prompt, as `claude -p`? Use
[the subsection at the end of step 6](#claude-code-without-a-prompt-claude--p)
for steps 5 and 6 instead.

### Other harnesses: Read the config explicitly

Give the agent this request:

```text
Read CLAUDE.md from the workspace root and follow it as the workspace
configuration for this session. Tell me where session logs go and which
file lists the standing files.
```

**You should now see** the agent identify `.agents/context/` and
`index.md` from the copied workspace config.

### Claude Code only: Check slash command discovery

Claude Code loads the workspace's `CLAUDE.md` when started here.

```sh
cd ~/tpkit-workspace
claude --add-dir ~/toothpaste-kit
```

Claude Code lets a session read only the folder it starts in and the
folders added with `--add-dir`. Without it, every skill file is a link the
session cannot follow, and the agent asks for approval at each read.

If this is the first time Claude Code has run for your user account, it
first asks you to choose a theme and to sign in; complete both. It then
asks whether you trust the folder. Answer yes.

**You should now see** `session-log` in the list when you type
`/session` at the prompt. The skills run when you type their names this
way; none of the loop's skills starts on its own.

## 6. Run `session-log`

`session-log` records the decisions and findings that a long
conversation would otherwise lose. A first-run capture with one decision
is enough for a smoke test. Give the agent a decision to record:

```text
We decided to keep the workspace at ~/tpkit-workspace, outside the kit's
clone, so that updating the kit never touches our own files.
```

The agent may record the decision at once with the `jot` skill. That is
expected: `session-log` then adds its own entry to the same file.

In interactive Claude Code, type:

```text
/session-log
```

In another harness, explicitly request the skill by name. Ask the agent to
read the linked skill file and follow its procedure by hand:

```text
Run session-log for the decision above. Read
.claude/skills/session-log/SKILL.md from the workspace root and follow
its capture procedure using the workspace config you loaded in step 5.
```

That direct request is the invocation.

### Claude Code without a prompt (`claude -p`)

A script, or anything else that runs Claude Code with no one at the
prompt, cannot answer a permission prompt, so step 6's write is refused
unless the session may edit files. Each `claude -p` call is also a new
conversation unless given `--continue`. From the workspace, run steps 5
and 6 as:

```sh
cd ~/tpkit-workspace
claude -p "Read CLAUDE.md from the workspace root and follow it as the workspace configuration for this session. Tell me where session logs go and which file lists the standing files." --add-dir ~/toothpaste-kit
claude -p --continue "We decided to keep the workspace at ~/tpkit-workspace, outside the kit's clone, so that updating the kit never touches our own files." --permission-mode acceptEdits --add-dir ~/toothpaste-kit
claude -p --continue "/session-log" --permission-mode acceptEdits --add-dir ~/toothpaste-kit
```

`--add-dir` takes every word after it as a folder, so it comes last, after
the quoted request. `acceptEdits` lets these sessions write files without
asking, in the workspace and in the kit clone `--add-dir` adds.

After the first `claude -p` command, check it as step 5 says: the agent names
`.agents/context/` and `index.md`. After the last, run
`git -C ~/toothpaste-kit status --short`; it should print nothing, since
the sessions had no reason to change the clone.

When the capture finishes, run
`ls .agents/context` in a shell from the workspace root or ask the agent
to list it. In Claude Code you can type `! ls .agents/context` at the prompt.

**You should now see** one file named `session-` followed by today's date
and a short slug, ending `.md`. It holds an entry headed with the time,
recording the decision you typed, and may hold a `jot` entry before it.

The skills ask for no em dash in what they write, and nothing enforces
that yet: the installing guide's Hooks section installs the hook that does.

## Done

The loop has two checkpoints, and you have passed the first.

- **A first logged turn.** You requested `session-log` after a decision, and it
  appended an entry headed with the time to the day's
  `.agents/context/session-<date>-<slug>.md`. It does not close the session.
- **A closed session.** You request `session-close` at the end of a working
  session. It sweeps the session for decisions, near misses, corrections,
  conventions, open questions and superseded material, writes that
  reasoning to `.agents/context/`, and updates the standing files `index.md`
  lists, moving each thread that closed from `.agents/threads-flagged.md` to
  `.agents/threads-resolved.md`.

Request `orient` when you return to a session, or after the harness compacts
the conversation. It runs `~/toothpaste-kit/scripts/reorient "$PWD"` from
the workspace, which reports where the workspace stands and ends with a
`COVERAGE` block naming what it read and what it deliberately did not.
On another harness, run `~/toothpaste-kit/scripts/reorient --portable "$PWD"`
instead, so the PIN and TASK lines say they were skipped.

Request `daily-dashboard` at the start of the next session to read those
files back. Use slash commands in interactive Claude Code or direct
requests with the matching `SKILL.md` in another harness.
[The installing guide](installing.md) covers updating and removing the kit,
installing for every project instead of one, hooks, and what to read next.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
