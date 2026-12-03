#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 Aidan Naveja
#
# SPDX-License-Identifier: Apache-2.0
"""time-check: refuse a write that carries a made-up time.

PreToolUse hook for Write, Edit and MultiEdit. Two rules, both on text the
write adds. A line already in the file is left alone, so rewriting an old
file does not trip on its history: for Write, lines already on disk; for
Edit and each MultiEdit edit, lines already in old_string, which is where
an edit's unchanged context lines sit.

  1. Placeholder time, anywhere: an HH: followed by one or two x's in the
     minute, as in 02:5x or 02:xx. Written
     in place of calling `date`. Blocked. A minute nobody recorded is
     written as "minute not recorded", not as a placeholder.
  2. Heading time ahead of the clock: a markdown heading or a **Date:** line
     whose HH:MM is more than SLACK minutes later than now. Body text may
     name future times freely ("restart at 04:00"), so only headings count.
     A line that also carries a YYYY-MM-DD date is skipped when the date is
     before today, and blocked when the date is after and the line carries
     a time; a future date alone ("Plan for 2026-09-30") is a plan. "Ahead" means ahead by less than 12 hours, so 23:50
     written at 00:10 reads as last night, not as tomorrow.

  3. Time with no source (added 2026-10-10, operator Q7 option 1): in a
     record file (.md, .json, .jsonl, .yaml, .yml, .txt), every HH:MM the
     write adds, heading or body, must already appear somewhere this
     session could have read it: a tool result or a user message in the
     transcript, or the target file as it stands. Assistant text and tool
     inputs are not sources, and neither are Bash trace lines (those
     starting with `+`), since each would let an invented time vouch for
     itself. Plans are skipped: a line dated after today (YYYY-MM-DD, or
     MM-DD as in "on 10-14"), and an undated or today-dated time more than
     SLACK minutes ahead of now. A line dated today is a record, so a due
     time goes on its own undated line ("Due: 04:40"), never beside today's
     date (aide r105 070.4). For Edit and MultiEdit only today's lines of the
     target count, and an HH:MM in old_string is a source too: it is text
     already on disk (operator Q6 option 3, 2026-10-20, finding 106.2). Since
     106.8 only an old_string line the edit removes or changes lends its
     time, and each occurrence lends to one added line: fixing a row keeps
     its time, and a context row kept as it was cannot lend its time to a
     new row beside it. Write and Bash are unchanged. Known limit (106.16,
     operator Q5 option 1): a changed line lends its time even when its new
     version drops it, so a deliberate edit can move a real earlier time
     onto a new row. The hook is aimed at accidental invented times.
     An ISO local time in a source (2026-10-20T17:47, or with :SS and the
     local UTC offset) sources its HH:MM (106.6). A UTC time (Z) or one with
     another offset is not converted and sources nothing.

Exit 2 with a reason on stderr blocks the tool call; exit 0 allows it.

Coverage: sees what goes through Write, Edit and MultiEdit, and since 2026-10-20 (PQ-070,
§ 10(b)) a Bash command that writes (a redirect from any fd, tee, sed or perl in place, a
Python open in a writing mode or a write call) and names a record file: its whole text is
checked, by all three rules, and the record files it names that exist are rule 3 sources.
The redirect and in-place tests skip quoted strings and heredoc bodies, so a `>` in a quoted
pattern or an awk comparison is not a write; a `>` in `[[ ]]` or `$(( ))` still reads as one.
A script file that writes and is only run by name is not seen, nor a command that builds the
file name at runtime, nor cp, mv, dd of= or install, which carry no text to check. Rule 3 does not run
on code files (test data carries times), and it fails open when the hook
input names no readable transcript. An undated time from yesterday that
lies within the next 12 hours of the clock reads as a plan and is not
checked; write the date beside it. Rule 3 proves a time was seen, not that
it is the right one for what the line says. Times are compared in local
time.

    time-check.py             hook mode, reads the tool call on stdin
    time-check.py --selftest  planted positives and negatives, prints each
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

SLACK = 2  # minutes
PLACEHOLDER = re.compile(r"(?<![\w:])([01]?\d|2[0-3]):[0-5xX][xX](?!\w)")
# Two or more hashes: a single `#` is also a Python or shell comment, and
# capture headings are always `##` or deeper.
HEADING = re.compile(r"^\s*(#{2,6}\s|\*\*Date:\*\*)")
# HH:MM with optional :SS (PQ-070, 2026-10-20: without the seconds group a full timestamp
# matched nothing, so rule 3 never saw one).
HHMM = re.compile(r"(?<![\w:])([01]\d|2[0-3]):([0-5]\d)(?::[0-5]\d)?(?!\w|:\d)")
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
SHORTDATE = re.compile(r"(?<![\d-])(0[1-9]|1[0-2])-([0-3]\d)(?![\d-])")
RECORD = (".md", ".json", ".jsonl", ".yaml", ".yml", ".txt")
TRACE = re.compile(r"^\++ ", re.M)
# Bash writes (PQ-070): a redirect into a file (not 2>&1, not /dev/null), tee, sed or perl in
# place, read on the command with its quoted strings and heredoc bodies blanked (aide r105 070.2:
# a `>` inside a quoted pattern or an awk comparison is not a redirect). Any fd may be redirected,
# `1>f` and `&>f` included (070.1).
BASH_SHELL_WRITE = re.compile(r"(?<!>)>>?\s*(?![&>]|/dev/null)\S|\btee\b|"
                              r"\b(sed|perl)\b[^\n|;&]*\s(-[A-Za-z]*i|--in-place)")
# A Python write, read on the whole text, since it sits inside a heredoc or a quoted -c body. Any
# writing open mode (w, a, x, r+, with b, t or +) and write, write_text, write_bytes (070.1).
PY_WRITE = re.compile(r"\bopen\([^)]*['\"]([wax][bt+]*|r[bt]*\+[bt]*)['\"]|\.write(_text|_bytes)?\(")
# Group 1 is the opening line, kept: a redirect or tee after the marker is on it (aide r105 070.6).
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?^\s*\3\s*$", re.M | re.S)
# Not seen: a backslash-escaped quote outside quotes (`it\'s`) pairs with a later quote and can
# hide a redirect between them (aide r105 070.7, accepted as rare).


def strip_quoted(s):
    """Each quoted string replaced by Q, in one pass (CodeQL: the regex this replaces was
    quadratic on an unclosed quote). A double quote that never closes leaves the rest of the
    text as it is, so a redirect after it still counts: that can only add a block, never hide one."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == "'":
            j = s.find("'", i + 1)
            if j >= 0:
                out.append("Q"); i = j + 1; continue
        elif c == '"':
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            if j < n:
                out.append("Q"); i = j + 1; continue
            out.append(s[i:]); break
        out.append(c); i += 1
    return "".join(out)
# 106.6: an ISO date-time. The T before the hour defeats HHMM's lookbehind, so this is read
# on its own, in sources only. Group 7 is the offset: none (local), Z, or +HH:MM / +HHMM.
ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})T([01]\d|2[0-3]):([0-5]\d)(?::([0-5]\d)(?:\.\d+)?)?"
                 r"(Z|[+-]\d{2}:?\d{2})?(?![\w:+-])")
_NAME_RUN = re.compile(r"[\w./~$-]+")
_RECORD_TAIL = re.compile(r"\.(md|json|jsonl|yaml|yml|txt)\b")


def record_names(text):
    """Record file names in the text: in each run of path characters, the longest prefix ending
    in a record extension. Linear, where the single regex it replaces was quadratic (CodeQL)."""
    out = []
    for run in _NAME_RUN.findall(text):
        last = None
        for last in _RECORD_TAIL.finditer(run):
            pass
        if last and last.start() > 0:
            out.append(run[:last.end()])
    return out


def _texts(content):
    """Plain text out of a message content: a string, or a list of blocks."""
    if isinstance(content, str):
        yield content
    elif isinstance(content, list):
        for b in content:
            if isinstance(b, dict):
                if "text" in b and isinstance(b["text"], str):
                    yield b["text"]
                if "content" in b:
                    yield from _texts(b["content"])


TWELVE = re.compile(r"(?<![\w:])(0?[1-9]|1[0-2]):([0-5]\d)(?::([0-5]\d))?\s*([AaPp])\.?[Mm]\b")


def twelve_hour_times(text):
    """HH:MM (and HH:MM:SS) in 24-hour form of every 12-hour time in text, so `date` output
    like 06:16:15 PM sources 18:16:15 (false block on an INDEX write, 2026-10-28 18:17:53)."""
    out = set()
    for m in TWELVE.finditer(text):
        h = int(m.group(1)) % 12 + (12 if m.group(4) in "Pp" else 0)
        hm = "%02d:%s" % (h, m.group(2))
        out.add(hm)
        if m.group(3):
            out.add("%s:%s" % (hm, m.group(3)))
    return out


def iso_local_times(text):
    """HH:MM (and HH:MM:SS) of every ISO date-time in text written in local time (106.6).

    Local means no offset, or the offset this machine's zone has at that date and time. Z
    and any other offset are not converted: a derived time is not a time anyone was shown."""
    out = set()
    for m in ISO.finditer(text):
        off = m.group(7)
        if off:
            if off == "Z":
                continue
            try:
                local = dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                                    int(m.group(4)), int(m.group(5))).astimezone().utcoffset()
            except (ValueError, OverflowError, OSError):
                continue
            o = off.replace(":", "")
            mins = int(o[1:3]) * 60 + int(o[3:5])
            if local is None or dt.timedelta(minutes=-mins if o[0] == "-" else mins) != local:
                continue
        hm = "%s:%s" % (m.group(4), m.group(5))
        out.add(hm)
        if m.group(6):
            out.add("%s:%s" % (hm, m.group(6)))
    return out


def seen_times(transcript, path, today=None):
    """HH:MM strings this session could have read, or None without a transcript.

    Sources: user entries in the transcript (the operator's messages and every
    tool result, minus Bash trace lines) and the target file as it stands. path
    is one file or a list of them (a Bash command's record files). With today
    (YYYY-MM-DD), only the files' lines carrying that date count (operator Q2
    option 1, 2026-10-20, finding 070.8: a large log holds half of all HH:MM
    values, so counting it whole lets an invented time through about half the time).
    Edit and MultiEdit also pass today, and main adds old_string_sources (operator Q6
    option 3, 2026-10-20, finding 106.2)."""
    if not transcript or not os.path.isfile(transcript):
        return None
    seen = set()
    try:
        with open(transcript, encoding="utf-8", errors="replace") as f:
            for raw in f:
                if '"user"' not in raw:
                    continue
                try:
                    e = json.loads(raw)
                except ValueError:
                    continue
                if e.get("type") != "user":
                    continue
                for t in _texts((e.get("message") or {}).get("content")):
                    t = "\n".join(l for l in t.splitlines() if not TRACE.match(l))
                    seen.update(h.group(0) for h in HHMM.finditer(t))
                    seen |= iso_local_times(t) | twelve_hour_times(t)
    except OSError:
        return None
    for p in ([path] if isinstance(path, str) else path or []):
        if p and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if today is None or today in line:
                            seen.update(h.group(0) for h in HHMM.finditer(line))
                            seen |= iso_local_times(line) | twelve_hour_times(line)
            except OSError:
                pass
    seen.update(x[:5] for x in list(seen) if len(x) == 8)  # a seen HH:MM:SS sources its HH:MM
    return seen


def line_date(line, now):
    """The line's date as YYYY-MM-DD, or None."""
    d = DATE.search(line)
    if d:
        return d.group(1)
    s = SHORTDATE.search(line)
    if s:
        return "%d-%s-%s" % (now.year, s.group(1), s.group(2))
    return None


def unsourced(text, now, seen, lend=None):
    """Rule 3: times the write adds that nothing in the session showed.

    lend: HH:MM counts from the old_string lines an Edit removes or changes (106.8). Each
    count sources one added occurrence and is then spent, so one row cannot vouch for two."""
    out = []
    lend = dict(lend or {})
    today = now.strftime("%Y-%m-%d")
    nowmin = now.hour * 60 + now.minute
    for line in text.splitlines():
        d = line_date(line, now)
        if d and d > today:
            continue
        for h in HHMM.finditer(line):
            if h.group(0) in seen:
                continue
            if lend.get(h.group(0)[:5], 0) > 0:
                lend[h.group(0)[:5]] -= 1
                continue
            # Only an undated time can be a plan. A line carrying today's date is a record of
            # what happened, so a time on it ahead of the clock is invented, not planned
            # (PQ-070, operator Q3 CONFIRM, 2026-10-20: a status line written 5 minutes ahead).
            if not d:
                t = int(h.group(1)) * 60 + int(h.group(2))
                if SLACK < (t - nowmin) % 1440 < 720:
                    continue
            out.append("time %s has no source in this session (no tool result or "
                       "operator message shows it): take it from `date`, git or a "
                       "timestamp on disk, or state the window" % h.group(0))
    return out


def added_text(tool, inp):
    """The text this call adds, minus lines the file already holds."""
    if tool == "Write":
        new = inp.get("content", "")
        path = inp.get("file_path", "")
        old = set()
        if path and os.path.isfile(path):
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    old = set(f.read().splitlines())
            except OSError:
                pass
        return "\n".join(l for l in new.splitlines() if l not in old)
    if tool == "Edit":
        return _minus(inp.get("new_string", ""), inp.get("old_string", ""))
    if tool == "Bash":
        cmd = inp.get("command", "")
        return cmd if bash_writes_record(cmd) else ""
    if tool == "MultiEdit":
        return "\n".join(_minus(e.get("new_string", ""), e.get("old_string", ""))
                         for e in inp.get("edits", []))
    return ""


def bash_writes_record(cmd):
    """True when a Bash command both writes a file and names a record file (PQ-070).

    The command's whole text is then checked, since a heredoc or script body cannot be split
    into what reaches the file and what does not. Built after unsourced times reached
    tracked/index.md (10-19) and a round note draft (10-20) through Bash."""
    if re.search(r"\bqueue-set\b", cmd):  # writes a task queue, named only by the task id
        return True
    shell = strip_quoted(HEREDOC.sub(lambda m: m.group(1) + "H", cmd))
    return bool((BASH_SHELL_WRITE.search(shell) or PY_WRITE.search(cmd)) and record_names(cmd))


def bash_record_files(cmd, cwd):
    """Existing record files a Bash command names, resolved against its cwd (aide r105 070.3).

    Their text is a rule 3 source, as the target file is for Write and Edit. A record file the
    command only reads counts too; its times are on disk for any tool to show."""
    out = []
    for name in record_names(cmd):
        p = os.path.expanduser(name)
        p = p if os.path.isabs(p) else os.path.join(cwd or os.getcwd(), p)
        if os.path.isfile(p):
            out.append(p)
    return out


def old_string_sources(tool, inp):
    """HH:MM counts the old_string of an Edit, or of every MultiEdit edit, lends.

    Text already on disk (106.2), but since 106.8 only from an old line the edit removes or
    changes, that is one not kept verbatim in its new_string, and once per occurrence. A
    row kept as context comes back unchanged, is not added text, and so needs no source;
    letting it lend would let it vouch for a new row beside it (aide plant C)."""
    pairs = [(inp.get("old_string", ""), inp.get("new_string", ""))] if tool == "Edit" else \
        [(e.get("old_string", ""), e.get("new_string", "")) for e in inp.get("edits", [])] \
        if tool == "MultiEdit" else []
    lend = {}
    for old, new in pairs:
        kept = set((new or "").splitlines())
        for line in (old or "").splitlines():
            if line in kept:
                continue
            for h in HHMM.finditer(line):
                lend[h.group(0)[:5]] = lend.get(h.group(0)[:5], 0) + 1
    return lend


def _minus(new, old):
    """Lines of new that old does not already hold: an edit's context lines
    come back in new_string unchanged and are not the edit's to answer for."""
    keep = set(old.splitlines())
    return "\n".join(l for l in new.splitlines() if l not in keep)


def problems(text, now):
    out = []
    today = now.strftime("%Y-%m-%d")
    nowmin = now.hour * 60 + now.minute
    for n, line in enumerate(text.splitlines(), 1):
        m = PLACEHOLDER.search(line)
        if m:
            out.append("placeholder time %r: take the time from `date`, or write "
                       "'minute not recorded'" % m.group(0))
        if not HEADING.search(line):
            continue
        d = DATE.search(line)
        if d and d.group(1) < today:
            continue
        if d and d.group(1) > today and HHMM.search(line):
            out.append("heading dated %s, after today (%s): take it from `date`"
                       % (d.group(1), today))
            continue
        for h in HHMM.finditer(line):
            t = int(h.group(1)) * 60 + int(h.group(2))
            if d:
                # Dated today: compare directly. The 12-hour wrap is only
                # for undated headings; with a date, a heading from early
                # this morning read as ahead once the afternoon came.
                ahead = t - nowmin
            else:
                ahead = (t - nowmin) % 1440
            if SLACK < ahead < 720:
                out.append("heading time %s is %d min ahead of the clock (%s): "
                           "take it from `date`" % (h.group(0), ahead, now.strftime("%H:%M")))
    return out


def selftest():
    now = dt.datetime(2026, 9, 23, 3, 10)
    x = "x"
    cases = [
        # (label, text, expect_block)
        ("placeholder in heading", "## 02:5" + x + ", a capture", True),
        ("placeholder in table", "| 00:3" + x + " | aide asks |", True),
        ("placeholder upper X", "at 00:2X the plan", True),
        ("heading ahead", "## 03:40, eleventh capture", True),
        ("Date line ahead", "**Date:** 2026-09-23 03:30, from date", True),
        ("heading now", "## 03:10, capture", False),
        ("heading within slack", "## 03:12, capture", False),
        ("heading past", "## 02:57, capture", False),
        ("heading yesterday by wrap", "## 23:50, before midnight", False),
        ("heading ahead but other date", "### 2026-09-22 22:00: flags", False),
        ("dated today, ahead", "## State at 2026-09-23 03:30", True),
        ("dated today, past", "## State at 2026-09-23 00:05 close", False),
        ("body text future time", "Restart at 04:00 with the operator.", False),
        ("python comment with a time", "    # wrap: 23:5" + "0 at 00:10", False),
        ("hex-like token", "value 0x5a and ratio 3:5 and 12:30:45", False),
        ("minute not recorded", "| 00:28 to 00:37, minute not recorded |", False),
        ("placeholder both digits", "## 02:" + x + x + ", a capture", True),
        ("placeholder both upper", "at 00:" + "XX the plan", True),
        ("heading dated tomorrow", "## State at 2026-09-24 01:00", True),
        ("body dated tomorrow", "Due 2026-09-24 01:00, a plan.", False),
        ("past date, time ahead in wrap", "## 2026-09-22 05:00 close", False),
        ("future date, no time", "## Plan for 2026-09-30", False),
    ]
    bash = [
        # (label, command, expect_writes_record)
        ("bash heredoc append to md", "cat >> notes.md <<'EOF'\n## 03:40\nEOF", True),
        ("bash python open w on md", "python3 - <<'EOF'\nopen('a/b.md','w').write(s)\nEOF", True),
        ("bash tee json", "echo x | tee -a q.json", True),
        ("bash sed -i on md", "sed -i 's/a/b/' index.md", True),
        ("bash read of md", "grep -n 03:40 notes.md 2>&1 | head", False),
        ("bash devnull with md", "grep x notes.md >/dev/null", False),
        ("bash write, no record file", "echo 03:40 > out.log", False),
        ("bash queue-set", "tracked/system/bin/queue-set PQ-1 note+ x", True),
        ("bash 1> redirect (070.1)", "echo x 1>notes.md", True),
        ("bash &> redirect (070.1)", "make &>build.txt", True),
        ("bash sed -E -i (070.1)", "sed -E -i 's/a/b/' index.md", True),
        ("bash sed -n -i (070.1)", "sed -n -i.bak '1p' index.md", True),
        ("bash sed --in-place (070.1)", "sed --in-place 's/a/b/' index.md", True),
        ("bash perl -pi (070.1)", "perl -pi -e 's/a/b/' index.md", True),
        ("bash python w+ (070.1)", "python3 -c \"open('a.md','w+').write(s)\"", True),
        ("bash python wt (070.1)", "python3 - <<'EOF'\nf = open(p.md, 'wt')\nEOF", True),
        ("bash python a+ (070.1)", "python3 - <<'EOF'\nopen('a.md', mode='a+')\nEOF", True),
        ("bash python r+ (070.1)", "python3 - <<'EOF'\nopen('a.md', 'r+')\nEOF", True),
        ("bash write_bytes (070.1)", "python3 - <<'EOF'\nPath('a.md').write_bytes(b)\nEOF", True),
        ("bash quoted > in grep (070.2)", "grep '<t>' SESSION-LOG.md | awk 'NR > 1'", False),
        ("bash diff grep ^> (070.2)", "diff a.md b.md | grep '^>'", False),
        ("bash heredoc > in body (070.2)", "python3 - <<'EOF'\nif n > 1: print(open('a.md').read())\nEOF", False),
        ("bash redirect after marker (070.6)", "cat <<'EOF' >> notes.md\nx\nEOF", True),
        ("bash tee after marker (070.6)", "cat <<'EOF' | tee -a notes.md\nx\nEOF", True),
        ("bash python > after marker (070.6)", "python3 - <<'EOF' > notes.md\nx\nEOF", True),
        ("bash > only in body (070.6)", "cat <<'EOF'\n> notes.md\nEOF", False),
        ("bash python read r (070.2)", "python3 -c \"print(open('a.md','r').read())\"", False),
        ("bash sed -n read (070.2)", "sed -n '1,5p' index.md", False),
        ("bash quoted redirect target", "echo x > \"notes.md\"", True),
    ]
    bad = 0
    for label, cmd, want in bash:
        got = bash_writes_record(cmd)
        bad += got != want
        print("%s  %-30s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "write" if want else "skip", "write" if got else "skip"))
    for label, text, want in cases:
        got = bool(problems(text, now))
        ok = got == want
        bad += not ok
        print("%s  %-30s want %-5s got %s" % ("ok  " if ok else "FAIL", label,
                                             "block" if want else "pass",
                                             "block" if got else "pass"))
    # Regression: in the afternoon, a heading dated today from early morning
    # is more than 12 hours back and read as ahead through the wrap.
    pm = dt.datetime(2026, 9, 23, 13, 43)
    for label, text, want in [
            ("pm: dated early morning", "## State at 2026-09-23 01:4" + "0, restart", False),
            ("pm: dated, ahead", "## State at 2026-09-23 14:1" + "0 close", True)]:
        got = bool(problems(text, pm))
        bad += got != want
        print("%s  %-30s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass",
                                             "block" if got else "pass"))
    # Write mode: a line already on disk is not re-judged.
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write("## 02:5" + x + ", old history\n")
        path = f.name
    try:
        inp = {"file_path": path, "content": "## 02:5" + x + ", old history\n## 03:05, new\n"}
        got = bool(problems(added_text("Write", inp), now))
        ok = not got
        bad += not ok
        print("%s  %-30s want pass  got %s" % ("ok  " if ok else "FAIL", "old line on disk",
                                               "block" if got else "pass"))
        inp["content"] += "## 03:4" + x + ", new placeholder\n"
        got = bool(problems(added_text("Write", inp), now))
        bad += not got
        print("%s  %-30s want block got %s" % ("ok  " if got else "FAIL", "new line beside old",
                                               "block" if got else "pass"))
    finally:
        os.unlink(path)
    # Edit and MultiEdit: context lines carried from old_string are not judged.
    old_row = "| 00:3" + x + " | old row |"
    for label, tool, inp, want in [
            ("edit beside old placeholder", "Edit",
             {"old_string": old_row + "\nfoo", "new_string": old_row + "\nbar"}, False),
            ("edit adds a placeholder", "Edit",
             {"old_string": "foo", "new_string": "foo 01:" + x + x}, True),
            ("multiedit beside old", "MultiEdit",
             {"edits": [{"old_string": old_row + "\na", "new_string": old_row + "\nb"}]}, False),
            ("multiedit adds one", "MultiEdit",
             {"edits": [{"old_string": "a", "new_string": "a"},
                        {"old_string": "c", "new_string": "## 03:4" + x}]}, True)]:
        got = bool(problems(added_text(tool, inp), now))
        bad += got != want
        print("%s  %-30s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass",
                                             "block" if got else "pass"))
    # Rule 3, against a fixed set of seen times. now is 03:10 on 2026-09-23.
    seen = {"02:41", "03:08"}
    for label, text, want in [
            ("r3: seen time", "Q5 answered at 02:41.", False),
            ("r3: unseen past body time", "Q5 answered at 02:44.", True),
            ("r3: unseen time in slack", "## 03:11, capture", True),
            ("r3: unseen, dated yesterday", "pushed 23:54 on 2026-09-22", True),
            ("r3: unseen, short date past", "answered 22:15 on 09-22", True),
            ("r3: future plan, undated", "Restart at 04:00 with the operator.", False),
            ("r3: future date plan", "Due 2026-09-24 01:00, a plan.", False),
            ("r3: short date plan", "first work at 09:00 on 09-30", False),
            ("r3: one seen one not", "between 02:41 and 02:50", True),
            ("r3: no time at all", "a line with ratio 3:5", False)]:
        got = bool(unsourced(text, now, seen))
        bad += got != want
        print("%s  %-30s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass",
                                             "block" if got else "pass"))
    # Rule 3 sources: a planted transcript. Only user entries count, and a
    # Bash trace line inside a tool result does not.
    d = tempfile.mkdtemp()
    tr = os.path.join(d, "t.jsonl")
    target = os.path.join(d, "f.md")
    with open(tr, "w") as f:
        for e in [
                {"type": "user", "message": {"content": "operator says 01:15"}},
                {"type": "user", "message": {"content": [
                    {"type": "tool_result", "content": "+ eval 'echo 01:16'\n2026-09-23 01:17"}]}},
                {"type": "user", "message": {"content": [
                    {"type": "tool_result", "content": [{"type": "text", "text": "at 01:18"}]}]}},
                # A field valued "user" gets it past the cheap prefilter, so
                # the type check is what has to drop it.
                {"type": "assistant", "parent": "user",
                 "message": {"content": [{"type": "text", "text": "at 01:19"}]}},
                {"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "input": {"content": "## 01:20"}}]}}]:
            f.write(json.dumps(e) + "\n")
        f.write("not json, mentions \"user\" 01:21\n")
    with open(target, "w") as f:
        f.write("## 01:22, an older entry\n")
    s = seen_times(tr, target) or set()
    for label, hhmm, want in [
            ("src: operator message", "01:15", True),
            ("src: trace line excluded", "01:16", False),
            ("src: tool result string", "01:17", True),
            ("src: tool result blocks", "01:18", True),
            ("src: assistant text excluded", "01:19", False),
            ("src: tool input excluded", "01:20", False),
            ("src: bad json line skipped", "01:21", False),
            ("src: target file", "01:22", True)]:
        got = hhmm in s
        bad += got != want
        print("%s  %-30s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "seen" if want else "not", "seen" if got else "not"))
    for label, text, want in [
            ("src: dated today, ahead of clock", "  - 2026-09-23 03:15: built", True),
            ("src: undated, ahead (a plan)", "restart at 03:15 tonight", False),
            ("src: dated tomorrow (a plan)", "due 2026-09-24 01:00", False),
            ("src: dated today, within slack", "  - 2026-09-23 03:11: built", True),
            ("src: dated today, seconds, ahead", "  - 2026-09-23 03:15:40: built", True),
            ("src: seconds, past, unseen", "at 02:10:05 the gate ran", True)]:
        got = bool(unsourced(text, dt.datetime(2026, 9, 23, 3, 10), set()))
        bad += got != want
        print("%s  %-34s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass", "block" if got else "pass"))
    got = unsourced(added_text("Bash", {"command": "cat >> n.md <<'EOF'\nseen 01:02, new 01:5" + "9\nEOF"}),
                    dt.datetime(2026, 9, 23, 3, 10), {"01:02"})
    ok = len(got) == 1 and "01:59" in got[0]
    bad += not ok
    print("%s  %s" % ("ok  " if ok else "FAIL", "bash write: unsourced time caught, seen one passes"))
    got = twelve_hour_times("Wed Oct 28 06:16:15 PM PDT 2026; 12:02:08 AM; 9:11 p.m.; 1:34 pm")
    ok = got == {"18:16", "18:16:15", "00:02", "00:02:08", "21:11", "13:34"}
    bad += not ok
    print("%s  %s" % ("ok  " if ok else "FAIL", "src: a 12-hour date output sources its 24-hour time"))
    named = bash_record_files("cat >> f.md <<'EOF'\nx\nEOF", d)
    ok = named == [target] and "01:22" in (seen_times(tr, named) or set())
    bad += not ok
    print("%s  %s" % ("ok  " if ok else "FAIL", "src: a Bash write's existing record file (070.3)"))
    with open(target, "a") as f:
        f.write("- 2026-09-23 01:23 dated today\n- 2026-09-22 01:24 dated yesterday\n")
    s = seen_times(tr, named, "2026-09-23") or set()
    for label, hhmm, want in [("src: Bash target, line dated today (070.8)", "01:23", True),
                              ("src: Bash target, undated line (070.8)", "01:22", False),
                              ("src: Bash target, dated yesterday (070.8)", "01:24", False)]:
        got = hhmm in s
        bad += got != want
        print("%s  %s" % ("ok  " if got == want else "FAIL", label))
    ok = bash_record_files("cat >> gone.md", d) == []
    bad += not ok
    print("%s  %s" % ("ok  " if ok else "FAIL", "src: a Bash write's new file names no source"))
    # Edit, MultiEdit and Write through hook mode (operator Q6 option 3, 2026-10-20, finding 106.2).
    td = dt.date.today().strftime("%Y-%m-%d")
    tgt = os.path.join(d, "e.md")
    with open(tgt, "w") as f:
        f.write("- 2026-01-01 03:33 old row\n- %s 03:44 today row\n" % td)

    def hook(tool, inp):
        call = {"tool_name": tool, "tool_input": dict(inp, file_path=tgt), "transcript_path": tr}
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], input=json.dumps(call),
                           capture_output=True, text=True)
        return r.returncode == 2
    old_row = "- 2026-01-01 03:33 old row"
    for label, tool, inp, want in [
            ("edit: time only on an earlier-dated line", "Edit",
             {"old_string": "x", "new_string": "- %s 03:33 new" % td}, True),
            ("edit: time on a line dated today", "Edit",
             {"old_string": "x", "new_string": "- %s 03:44 new" % td}, False),
            ("edit: time in old_string (106.2)", "Edit",
             {"old_string": old_row, "new_string": "- 2026-01-01 03:33 old row fixed"}, False),
            ("multiedit: time only on an earlier-dated line", "MultiEdit",
             {"edits": [{"old_string": "x", "new_string": "- %s 03:33 new" % td}]}, True),
            ("multiedit: time in a later edit's old_string", "MultiEdit",
             {"edits": [{"old_string": "x", "new_string": "y"},
                        {"old_string": old_row, "new_string": "- 2026-01-01 03:33 fixed"}]}, False),
            ("write: whole target counts (unchanged)", "Write",
             {"content": "- %s 03:33 new\n" % td}, False)]:
        got = hook(tool, inp)
        bad += got != want
        print("%s  %-46s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass", "block" if got else "pass"))
    # 106.8: an old_string time lends only to the row it came from (aide plants A and C)
    today_row = "- %s 03:44 today row" % td
    for label, tool, inp, want in [
            ("106.8 A: fix yesterday's row, keep its time", "Edit",
             {"old_string": old_row, "new_string": old_row + ", fixed"}, False),
            ("106.8 C: anchor on old row, new row reuses time", "Edit",
             {"old_string": old_row, "new_string": old_row + "\n- %s 03:33 new row" % td}, True),
            ("106.8 C2: change old row and add one, same time", "Edit",
             {"old_string": old_row, "new_string": old_row + ", fixed\n- %s 03:33 new" % td}, True),
            ("106.8 C3: multiedit, anchor kept, new row", "MultiEdit",
             {"edits": [{"old_string": old_row, "new_string": old_row + "\n- %s 03:33 n" % td}]}, True),
            ("106.8 A2: multiedit, row fixed in a later edit", "MultiEdit",
             {"edits": [{"old_string": "x", "new_string": "y"},
                        {"old_string": old_row, "new_string": old_row + ", fixed"}]}, False),
            ("106.8 control: today's row in the file sources", "Edit",
             {"old_string": today_row, "new_string": today_row + "\n- %s 03:44 again" % td}, False)]:
        got = hook(tool, inp)
        bad += got != want
        print("%s  %-46s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass", "block" if got else "pass"))
    os.unlink(tgt)
    # 106.6: an ISO local time in a tool result sources its HH:MM; Z and other offsets do not.
    # The offset is this machine's own for that date and time, so the rows hold in any zone.
    lo = dt.datetime(2026, 10, 20, 17, 47).astimezone().utcoffset()
    lm = int(lo.total_seconds() // 60)

    def offs(m):
        return "%s%02d:%02d" % ("-" if m < 0 else "+", abs(m) // 60, abs(m) % 60)
    tri = os.path.join(d, "iso.jsonl")
    for label, text, hhmm, want in [
            ("106.6: ISO, no offset", "built 2026-10-20T17:47 ok", "17:47", True),
            ("106.6: ISO, seconds and local offset", "2026-10-20T17:47:16" + offs(lm), "17:47", True),
            ("106.6: ISO, local offset, HH:MM:SS", "2026-10-20T17:47:16" + offs(lm), "17:47:16", True),
            ("106.6: ISO, local offset, no colon", "2026-10-20T17:47:16" + offs(lm).replace(":", ""),
             "17:47", True),
            ("106.6: ISO, Z, not converted", "2026-10-21T00:47:16Z", "17:47", False),
            ("106.6: ISO, Z, its own HH:MM not local", "2026-10-21T00:47:16Z", "00:47", False),
            ("106.6: ISO, another offset", "2026-10-20T17:47:16" + offs(lm + 60), "17:47", False),
            ("106.6: plain time unchanged (control)", "2026-10-20 17:47:16", "17:47", True)]:
        with open(tri, "w") as f:
            f.write(json.dumps({"type": "user", "message": {"content": [
                {"type": "tool_result", "content": text}]}}) + "\n")
        got = hhmm in (seen_times(tri, None) or set())
        bad += got != want
        print("%s  %-46s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "seen" if want else "not", "seen" if got else "not"))
    # 106.6 through hook mode, the aide's shape: an Edit adding a row at that time
    tg2 = os.path.join(d, "iso.md")
    open(tg2, "w").close()
    for label, text, want in [
            ("106.6 hook: ISO local offset sources the row", "2026-10-20T17:47:16" + offs(lm), False),
            ("106.6 hook: ISO no offset sources the row", "2026-10-20T17:47", False),
            ("106.6 hook: Z time, row in local, blocks", "2026-10-21T00:47:16Z", True),
            ("106.6 hook: no time blocks (control)", "nothing here", True)]:
        with open(tri, "w") as f:
            f.write(json.dumps({"type": "user", "message": {"content": [
                {"type": "tool_result", "content": text}]}}) + "\n")
        call = {"tool_name": "Edit", "transcript_path": tri, "tool_input": {
            "file_path": tg2, "old_string": "x", "new_string": "- 2026-10-20 17:47 built"}}
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], input=json.dumps(call),
                           capture_output=True, text=True)
        got = r.returncode == 2
        bad += got != want
        print("%s  %-46s want %-5s got %s" % ("ok  " if got == want else "FAIL", label,
                                             "block" if want else "pass", "block" if got else "pass"))
    os.unlink(tri)
    os.unlink(tg2)
    for label, got in [("src: no transcript fails open", seen_times(None, target) is None),
                       ("src: missing transcript", seen_times(tr + ".gone", target) is None)]:
        bad += not got
        print("%s  %s" % ("ok  " if got else "FAIL", label))
    for p in (tr, target):
        os.unlink(p)
    os.rmdir(d)
    # CodeQL's polynomial-regex alerts: an unclosed quote before many escaped quotes, and a long
    # run of $, each read in well under the hook's time where the old patterns took seconds.
    for label, cmd in (("unclosed quote, many escaped quotes", 'echo "' + '\\"' * 20000),
                       ("long run of $", "cat " + "$" * 40000)):
        t0 = time.monotonic()
        bash_writes_record(cmd)
        bash_record_files(cmd, "/")
        ok = time.monotonic() - t0 < 0.5
        bad += not ok
        print("%s  %s" % ("ok  " if ok else "FAIL", "linear time: " + label))
    print("selftest: %d failure(s)" % bad)
    return 1 if bad else 0


def main():
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    try:
        call = json.load(sys.stdin)
    except ValueError:
        return 0
    inp = call.get("tool_input", {}) or {}
    text = added_text(call.get("tool_name", ""), inp)
    now = dt.datetime.now()
    found = problems(text, now)
    path = inp.get("file_path", "")
    today = None
    if call.get("tool_name") == "Bash" and text:
        path = bash_record_files(text, call.get("cwd"))
        today = now.strftime("%Y-%m-%d")
    if call.get("tool_name") in ("Edit", "MultiEdit"):
        today = now.strftime("%Y-%m-%d")
    if (isinstance(path, str) and path.endswith(RECORD)) or (call.get("tool_name") == "Bash" and text):
        seen = seen_times(call.get("transcript_path"), path or None, today)
        if seen is not None:
            found += unsourced(text, now, seen, old_string_sources(call.get("tool_name"), inp))
    if not found:
        return 0
    sys.stderr.write("time-check blocked this write:\n" + "\n".join("  " + p for p in found) + "\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
