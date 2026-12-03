#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 Aidan Naveja
#
# SPDX-License-Identifier: Apache-2.0
"""Stop hook: block a grammar nudge aimed at a reply that was already standard.

Added 2026-10-23 on operator Q7 CONFIRM, as the control § 10(b) owes after a
second near miss: the lead nudged `qN, pr: <text>` as a departure on 2026-10-13
(five times) and again on 2026-10-23, though the grammar file lists it. Both
times the claim came from memory, never from the table in
tracked/docs/plans/answer-grammar-proposal.md.

The check reads the operator's last prompt, not the nudge text, since a nudge
quotes its own invented "standard form" and that is exactly what goes wrong.
The prompt is split into segments as the grammar splits them (line break, or a
`;` before another answer or a comment). Each segment is one of:
  standard     an Answer, Range answer, Answer with prose, Prose answer or
               Comment row of the grammar table
  answer-ish   starts like an answer (`f q3`, `q6`, `F q9`) but is not a
               standard form: a real departure, which a nudge may name
  directive    any other text, which § 2(d) says is never nudged
A reply containing `Nudge:` is blocked when no segment is answer-ish.

Codes are read as any one to three lowercase letters or one digit, since rule
3 says a code outside a question's list is not a departure. Not checked: mobile
mode (a capital first letter reads as answer-ish, so a nudge is allowed there and
stays a review prompt), and whether a nudge names the right standard form.

Exit 2 blocks the stop with the reason; stop_hook_active exits 0 so it never
loops; an internal error exits 1, shown to the operator and never blocking.

    nudge-check.py              the hook: event JSON on stdin
    nudge-check.py --selftest   planted positives and negatives
"""
import json
import re
import sys

CODE = r"(?:[a-z]{1,3}|\d)"
STANDARD = [
    re.compile(rf"^{CODE} ?q[1-9](?:-[1-9])?$"),
    re.compile(rf"^{CODE} ?q[1-9], ?pr: ?\S.*$"),
    re.compile(r"^q[1-9], ?pr: ?\S.*$"),
    re.compile(r"^\((?:c|comment): .*\)$"),
]
ANSWERISH = re.compile(r"^(?:[a-z]{1,3}|\d)? ?q[1-9]\b", re.I)
SPLIT = re.compile(rf";\s*(?=(?:{CODE} ?q[1-9]\b|q[1-9],|\((?:c|comment):))")
NUDGE = re.compile(r"\bNudge:")


def segments(prompt):
    out = []
    for line in prompt.splitlines():
        out += [s.strip() for s in SPLIT.split(line) if s.strip()]
    return out


def kind(seg):
    if any(p.match(seg) for p in STANDARD):
        return "standard"
    return "answer-ish" if ANSWERISH.match(seg) else "directive"


def verdict(prompt, reply):
    """Return a reason to block, or None."""
    if not NUDGE.search(reply):
        return None
    kinds = [(s, kind(s)) for s in segments(prompt)]
    if any(k == "answer-ish" for _, k in kinds):
        return None
    shown = "; ".join(f"`{s[:40]}` {k}" for s, k in kinds) or "(empty)"
    return ("nudge-check: the reply nudges a grammar departure, but every segment of the "
            f"operator's message is standard or a directive ({shown}). Check the table in "
            "tracked/docs/plans/answer-grammar-proposal.md and remove the nudge.")


def prompt_text(row):
    c = row.get("message", {}).get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list) and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
        return "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return None


def turn(transcript):
    rows = [json.loads(l) for l in open(transcript) if l.strip()]
    idx = max((i for i, r in enumerate(rows) if r.get("type") == "user" and prompt_text(r)), default=-1)
    if idx < 0:
        return "", ""
    reply = []
    for r in rows[idx + 1:]:
        if r.get("type") == "assistant":
            for b in r.get("message", {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    reply.append(b.get("text", ""))
    return prompt_text(rows[idx]), "\n".join(reply)


def selftest():
    nudge = "Readback: ... Nudge: that is a departure; the standard form is `pr: q6 x`."
    clean = "Readback: Q6 CONFIRM. Grammar is standard, no nudge."
    cases = [
        ("blocks today's miss: prose answer", "q6, pr: unsure, check for bug", nudge, True),
        ("blocks: answer with prose", "f q7, pr: do that then compact", nudge, True),
        ("blocks: two answers", "f q1; f q2", nudge, True),
        ("blocks: digit and range", "1 q4; f q5-6", nudge, True),
        ("blocks: prose alone is a directive", "that is just a wall of text", nudge, True),
        ("blocks: answer then comment", "d q3; (c: later)", nudge, True),
        ("allows: prose without pr:", "fq3, i dont think they are my changes", nudge, False),
        ("allows: bare number", "q6 unsure", nudge, False),
        ("allows: capital code", "F q9", nudge, False),
        ("allows: no nudge in reply", "q6, pr: unsure", clean, False),
    ]
    bad = 0
    for name, p, r, want in cases:
        got = verdict(p, r) is not None
        ok = got == want
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"--- {len(cases) - bad}/{len(cases)} selftest checks passed")
    return 1 if bad else 0


def main():
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    event = json.load(sys.stdin)
    if event.get("stop_hook_active"):
        return 0
    reason = verdict(*turn(event["transcript_path"]))
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # never block on the hook's own fault
        print(f"nudge-check internal error: {e}", file=sys.stderr)
        sys.exit(1)
