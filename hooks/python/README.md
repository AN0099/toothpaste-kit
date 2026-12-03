# Python hooks

Claude Code hooks that check a lead's reply or write against a rule, each a single Python 3 file with no dependency outside the standard library.

| Hook | Event | Blocks when |
|---|---|---|
| `cite-check.py` | Stop | the final message has a `§` with no standard code directly before it (`§ 9(c)` instead of `WR § 9(c)`); text inside code fences is skipped |
| `nudge-check.py` | Stop | the reply contains `Nudge:` and no segment of the operator's last prompt is a departure from the answer grammar |
| `time-check.py` | PreToolUse, matcher `Write\|Edit\|MultiEdit\|Bash` | the added text carries a placeholder minute (an hour followed by x's), a heading time ahead of the clock, or, in a record file, a clock time that no tool result, user message or the target file already holds |

Each docstring states the rule in full and what it does not check.

## Exit codes

- `0`: nothing found, or `stop_hook_active` is set, so a Stop hook never loops on a fault it cannot clear.
- `2`: a fault. The reason goes back to the agent and the stop or the tool call is refused.
- `1`: an internal error. Claude Code shows it to the person and does not block.

## Install

Copy the files into your tree and register them in `.claude/settings.json`. The paths below assume the files sit in `hooks/python/` under the project directory.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit|MultiEdit|Bash",
        "hooks": [
          {"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/hooks/python/time-check.py"}
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/hooks/python/cite-check.py"},
          {"type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/hooks/python/nudge-check.py"}
        ]
      }
    ]
  }
}
```

## Test

```sh
python3 hooks/python/cite-check.py --selftest
python3 hooks/python/nudge-check.py --selftest
python3 hooks/python/time-check.py --selftest
```

Each runs planted positives and negatives and exits non-zero if any case gives the wrong verdict.

## Limits

- `nudge-check.py` names the answer grammar file at the path one deployment keeps it, `tracked/docs/plans/answer-grammar-proposal.md`, in its block message. The kit does not ship that file; the check carries its own copy of the grammar's forms and never opens the file.
- `time-check.py` reads the session transcript from the event's `transcript_path`, so it needs a harness that passes one.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
