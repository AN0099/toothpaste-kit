# Handoff Note Template

Fill this out before ending a turn, a session, or handing a thread to a different agent, human or LLM. This is the state-handoff artifact referenced in `protocol.md`.

```text
## Handoff: <thread_id>

**From:** <agent_id> (<surface>)
**To:** <agent_id, or "next agent, unspecified"> (<surface, if known>)
**As of:** <timestamp>

### Completed this turn
- <what got done, specific enough that the next agent does not have to re-derive it>

### Next
- <what the next agent should do first, and why it's next>

### Watch out for
- <anything non-obvious: a gotcha, an assumption made, a place where the next agent might otherwise repeat work already ruled out>

### How to verify current state
- <a concrete check: a command, a file to read, a test to run>
```

Its workspace-level counterpart is [`examples/workspace/.agents/lead-handoff.md`](../../examples/workspace/.agents/lead-handoff.md), the standing document a newcomer reads to take over a workspace (roster, conventions, open items). This note is per turn: what changed, what is next, and how to check it, between any two agents in this system, not only between two sessions of the same tool.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
