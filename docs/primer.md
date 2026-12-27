# Start here

A primer for a developer arriving at this kit with no background in AI
agents. It explains what the kit is for and the ideas everything else rests
on, in plain words, before any setup. Reading it takes about fifteen
minutes. Nothing here is a test, and nothing has a deadline.

When you finish, the [quickstart](quickstart.md) walks you through setting
up a workspace, and the [glossary](glossary.md) holds every term this page
uses.

## What an agent is

You have probably used an AI model as a chat assistant: you ask, it
answers, and you copy what you need. An **agent** is the same kind of
model given tools. It can read files, run commands, edit code and check its
own results, one step after another, until a task is done. Claude Code,
which this kit is built around, is one such agent. It runs in a terminal
inside a folder you choose.

That change is the whole subject of this kit. A chat assistant can only be
wrong in what it says. An agent can be wrong in what it does: it can edit
the wrong file, report a check as passed when it never ran, or send
something outside the machine that should have stayed in. The work goes
faster, and the mistakes go faster too.

## What this kit is for

The kit is a set of instructions, checks and records for running agents
with a person in charge of them. It does not try to make agents more
capable. It tries to keep three things true while they work:

- **You can see what state the work is in.** The agent writes down what it
  did and why, in files, so the record does not depend on anyone's memory.
- **A mistake is cheap to correct.** Work is small enough, and recorded well
  enough, that undoing a step costs minutes, not a day.
- **You can stop it.** Some actions wait for a person by design, and the
  agent cannot start them on its own.

## Six ideas the rest is built on

Every document in the kit applies one or more of these. If a rule elsewhere
looks strange, it usually traces back to one of them.

1. **A person decides; an agent prepares.** An agent may draft, stage and
   propose. Merging work into the shared trunk is a decision, and only a
   person makes it.
2. **Nobody checks their own work.** A claim that something is finished
   counts only after a different party has checked it: a script, another
   agent, or a person. That holds for agents and people alike.
3. **The session forgets; the disk remembers.** An agent holds a limited
   amount of conversation at once. When that fills, older parts are
   summarized and detail is lost. So anything that matters is written to a
   file as it happens. If it is not on disk, treat it as not done.
4. **A check must be shown able to fail.** A check that has never caught
   anything has not been shown to work. Before trusting a clean result, the
   kit feeds the check an input built to trip it.
5. **Some content does not leave.** Material is sorted by how sensitive it
   is, and anything moving outward (to a vendor, to a public repository)
   goes through a review first. The strongest version of this is layout:
   sensitive material sits where the agent's tools cannot reach it.
6. **Instructions load when they are needed.** The kit's guidance comes as
   **skills**: short documents an agent reads when its task matches. Some
   skills an agent may run on its own; others only a person can start,
   because they decide something.

## How people work with agents

People tend to move through four ways of working. These describe how
someone works, never how good they are.

| Way of working | What you do | What makes the next one possible |
|---|---|---|
| One session, watched | Run one agent and read every change it makes | Checks the agent can run itself, such as tests |
| Several sessions, reviewed | Run a few agents on separate tasks and review the results | Automatic review, so you read findings and not every line |
| Long runs with checks | Hand over a whole job with a stated end, and check the end | Checks reliable enough to trust without watching |
| Work that starts itself | Agents start on a schedule or an event; you read what they flag | Cost limits and controls fitted to each kind of work |

Most people start at the first and stay there for a while, which is fine.
The kit's controls are what make each later step safe to take: without
them, running more agents only multiplies the mistakes.

## What to expect when you join

- **You will be helped, not tested on vocabulary.** Ask anything, however
  basic. A question you had to ask usually means a document is missing
  something, and that is worth knowing.
- **Your first task is small and real.** It is chosen to fit what you
  already know and to give you one finished, checked piece of work.
- **Part of setup is done without help, on purpose.** The quickstart is
  tested by people following it cold. Where it breaks for you, that is a
  finding about the quickstart, not about you. Write down where you got
  stuck and tell the maintainer.

## Where to go next

In this order:

1. The [quickstart](quickstart.md), to set up a workspace and run a first
   skill.
2. The [glossary](glossary.md), whenever a term is new.
3. The [concepts map](concepts.md), which links each idea above to every
   file that carries it.
4. [Contributing](../CONTRIBUTING.md), before your first change.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
