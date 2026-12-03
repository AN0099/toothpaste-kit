#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 Aidan Naveja
#
# SPDX-License-Identifier: Apache-2.0
"""Stop hook: check every rule cite in the lead's final message.

Added 2026-11-22 on operator prose after 16:38:49 PST: the lead kept citing
rules as bare section numbers ("§ 11(a)(1)'s temporary exception") with no
standard named and no sentence quoted, as justification or limit without
context. A count over the six newest session transcripts at that time found
190 bare cites in 116 assistant messages, so this is past the second near miss
and owes an engineered control (WR § 10(b)).

The requirement it checks:
  WR § 9(g)(1): a kit standard is cited as `XX § N(a)(1)`, two letters first
    (SG, DD, TW, RC, CN, RK, EP, PM, and WR for the working rules).

Checks, outside ``` fences:
  bare      a `§` with no standard code directly before it

Not checked, by the operator's scope (prose after 16:38:49 PST, narrowed
before the next reply): whether a cite quotes its sentence or explains the
rule. Context goes where it adds something, not on every cite, so those stay
review prompts under WR § 9(c). A first-draft unquoted check was dropped for
that reason.

On a fault it exits 2, which blocks the stop and hands the reason to the
agent. When stop_hook_active is set it exits 0, so a fault it cannot clear
never loops. An internal error exits 1: shown to the operator, never blocking.

    cite-check.py              the hook: event JSON on stdin
    cite-check.py --selftest   good and bad fixtures, each shown able to fail
"""
import json
import re
import sys

CODES = "WR|SG|DD|TW|RC|CN|RK|EP|PM"
CITE = re.compile(r"(?:\b(?P<code>[A-Z]{2}) )?§\s?(?P<sec>\d+(?:\([a-z0-9]+\))*)")
FENCE = re.compile(r"^\s*```")


def final_text(transcript):
    rows = [json.loads(l) for l in open(transcript) if l.strip()]
    last_user = max((i for i, r in enumerate(rows) if r.get("type") == "user"), default=-1)
    out = []
    for r in rows[last_user + 1:]:
        if r.get("type") == "assistant":
            for b in r.get("message", {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    out.append(b.get("text", ""))
    return "\n".join(out)


def paragraphs(text):
    """Paragraphs outside ``` fences: runs of non-blank lines."""
    inside, cur, out = False, [], []
    for l in text.splitlines():
        if FENCE.match(l):
            inside = not inside
            continue
        if inside:
            continue
        if l.strip():
            cur.append(l)
        elif cur:
            out.append("\n".join(cur))
            cur = []
    if cur:
        out.append("\n".join(cur))
    return out


def faults(text):
    bad = []
    for p in paragraphs(text):
        for m in CITE.finditer(p):
            code, sec = m.group("code"), m.group("sec")
            if not code or not re.fullmatch(CODES, code):
                bad.append("bare      '§ %s': name its standard first (WR § %s for the working rules)" % (sec, sec))
    return bad


def main():
    try:
        event = json.load(sys.stdin)
        if event.get("stop_hook_active"):
            return 0
        bad = faults(event.get("last_assistant_message") or final_text(event["transcript_path"]))
    except Exception as e:
        sys.stderr.write("cite-check: could not check the cites: %s: %s\n" % (type(e).__name__, e))
        return 1
    if not bad:
        return 0
    sys.stderr.write("cite-check: a rule cite breaks WR § 9(g)(1); resend with each cite "
                     "naming its standard.\n  " + "\n  ".join(bad) + "\n")
    return 2


def selftest():
    good_q = ('WR § 11(a)(1) says "The lead MAY propose an agent for another reason, such as speed." '
              "It limits agents to saving tokens or checking work.")
    cases = [
        ("no cite passes", "Readback: nothing open.", 0),
        ("a named, quoted cite passes", good_q, 0),
        ("curly quotes pass", good_q.replace('"', "“", 1).replace('."', ".”"), 0),
        ("a second mention of the same cite passes", good_q + "\n\nSo WR § 11(a)(1) applies.", 0),
        ("a cite inside a fence is ignored", "```\n§ 3(a)\n```", 0),
        ("the 16:24 cite fails: bare", "This needs § 11(a)(1)'s temporary exception.", 1),
        ("a bare cite beside a quote still fails", good_q.replace("WR § 11(a)(1)", "§ 11(a)(1)"), 1),
        ("a named cite with no quote passes", "Per WR § 7(o), one thread at a time.", 0),
        ("a kit standard cite passes", "TW § 2(e)(2) and SG § 3(a).", 0),
        ("an unknown code fails as bare", 'XY § 2(a) says "a b c d e f g".', 1),
        ("two bare cites give two faults", "§ 5(d) and § 5(e).", 2),
    ]
    failed = 0
    for name, text, want in cases:
        got = len(faults(text))
        ok = got == want
        failed += not ok
        print("%s  %s (faults %d, want %d)" % ("PASS" if ok else "FAIL", name, got, want))
    print("%d of %d passed" % (len(cases) - failed, len(cases)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main())
