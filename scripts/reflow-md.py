#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 Aidan Naveja
#
# SPDX-License-Identifier: Apache-2.0

"""Unwrap hard-wrapped Markdown paragraphs to one line each.

Markdown collapses single newlines, so a hard wrap changes nothing about how a
document renders. What it does change is that the author's column width gets
baked into the file, and every reader inherits it: at 200% zoom, in a narrow
split, or through a screen reader. Unwrapping lets the text reflow to whatever
the reader actually has.

Paragraphs and list items are joined to a single line. Everything that depends
on its own line structure is left exactly as found:

  - fenced code blocks (``` and ~~~), including the fence lines
  - YAML front matter
  - ATX headings, and setext headings with their underline
  - tables
  - blockquotes
  - horizontal rules
  - HTML blocks
  - blank lines, which separate blocks

Known limits, stated rather than discovered later: indented (four-space) code
blocks are not detected, because they are ambiguous with list continuations, so
a document using them should be checked by eye. Hard line breaks made with two
trailing spaces are preserved as line breaks rather than joined.

Usage:
    reflow-md.py FILE...            rewrite in place
    reflow-md.py --check FILE...    report what would change, write nothing,
                                    exit 1 if any file would change
    reflow-md.py --selftest         run the fixture, write nothing, exit nonzero on failure

The fixture is reflow-md.test.md next to this script, with the expected result
in reflow-md.expected.md. It covers every block type the reflow has to leave
alone. Two bugs were caught by it that the token-stream check above could not
see, because that check normalizes whitespace: a nested list item losing its
indentation, and a hard break losing the two trailing spaces that create it.
Both changed the rendered document while preserving every word. Run --selftest
after any change here.

Every rewrite is verified before it is written: the whitespace-normalized token
stream must be identical before and after. A file that fails verification is
left untouched and reported. Standard library only.
"""

import argparse
import difflib
import os
import re
import sys
import tempfile

FENCE = re.compile(r'^(\s*)(`{3,}|~{3,})')
LIST = re.compile(r'^(\s*)([-*+]\s+|\d+[.)]\s+)')
SETEXT = re.compile(r'^\s*(=+|-{2,})\s*$')
HRULE = re.compile(r'^\s*([-*_])(\s*\1){2,}\s*$')
TABLE = re.compile(r'^\s*\|')
QUOTE = re.compile(r'^\s*>')
HTML = re.compile(r'^\s*<')
# An autolink is inline, not an HTML block, so it continues a paragraph.
AUTOLINK = re.compile(r'^\s*<([A-Za-z][A-Za-z0-9+.-]{1,31}:[^\s<>]*|[^\s<>@]+@[^\s<>]+)>')
HEADING = re.compile(r'^\s*#{1,6}\s')


def reflow(text):
    lines = text.split('\n')
    out, buf = [], []

    def joined(parts):
        # Keep the first line's indentation: a nested list item that loses it
        # gets promoted to top level, which changes the document.
        head = parts[0]
        indent = head[:len(head) - len(head.lstrip())]
        return indent + ' '.join(p.strip() for p in parts if p.strip())

    def flush():
        if buf:
            out.append(joined(buf))
            buf.clear()

    fence_close = None      # closing marker while inside a fenced block
    in_front = False
    in_list = False
    # Set by any list item and cleared only by a paragraph at the margin, so a
    # numbered item after an indented paragraph inside the item above is
    # still a sibling item, not a continuation of that paragraph.
    list_open = False

    for i, line in enumerate(lines):
        # YAML front matter, only when it opens on the very first line
        if i == 0 and line.strip() == '---':
            in_front = True
            out.append(line)
            continue
        if in_front:
            out.append(line)
            if line.strip() == '---':
                in_front = False
            continue

        # fenced code: copy verbatim until the matching closer
        if fence_close is not None:
            out.append(line)
            # A closer is a run of the opener's character, at least as long
            # and with nothing after it, so ``` cannot close ```` and
            # ```python cannot close anything.
            run = line.strip()
            if (run and set(run) == {fence_close[0]}
                    and len(run) >= len(fence_close)):
                fence_close = None
            continue
        m = FENCE.match(line)
        if m:
            flush()
            in_list = False
            fence_close = m.group(2)
            out.append(line)
            continue

        if line.strip() == '':
            flush()
            in_list = False
            # Runs of blank lines collapse to one here, outside fences and
            # front matter, so a blank run inside a fence is kept.
            if not out or out[-1] != '':
                out.append('')
            continue

        # a setext underline belongs to the line above it
        if SETEXT.match(line) and buf and not in_list:
            tail = buf.pop()
            flush()
            out.append(tail.strip())
            out.append(line)
            continue

        if (HEADING.match(line) or HRULE.match(line) or TABLE.match(line)
                or QUOTE.match(line)
                or (HTML.match(line) and not AUTOLINK.match(line))):
            flush()
            in_list = False
            out.append(line)
            continue

        # Only an ordered list starting at 1 can interrupt a paragraph, so
        # "2. " inside an open paragraph continues it.
        m = LIST.match(line)
        if (m and buf and not in_list and not list_open
                and m.group(2)[0].isdigit()
                and int(m.group(2).rstrip('.) \t')) != 1):
            buf.append(line)
            continue

        if m:
            flush()
            in_list = list_open = True
            buf.append(line.rstrip())
            continue

        # A hard break (two trailing spaces) ends the joined line. The two
        # spaces are what cause the break, so they have to survive the join.
        if line.endswith('  '):
            buf.append(line)
            out.append(joined(buf) + '  ')
            buf.clear()
            continue

        # indented continuation of the current list item
        if in_list and line.startswith('  '):
            buf.append(line)
            continue

        if in_list:
            flush()
            in_list = False

        if not buf and line == line.lstrip():
            list_open = False
        buf.append(line)

    flush()
    result = '\n'.join(out)
    return result.rstrip('\n') + '\n'


def tokens(text):
    """Whitespace-normalized token stream, for verifying nothing was lost."""
    return text.split()


def selftest():
    """Reflow the fixture and compare against the expected result.

    Writes only to a temporary directory. Also checks idempotence:
    reflowing an already-unwrapped document must be a no-op, or repeated runs
    would keep changing the file.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    fixture = os.path.join(here, 'reflow-md.test.md')
    expected_path = os.path.join(here, 'reflow-md.expected.md')

    try:
        with open(fixture, encoding='utf-8') as fh:
            src = fh.read()
        with open(expected_path, encoding='utf-8') as fh:
            expected = fh.read()
    except OSError as err:
        print(f'selftest: cannot read fixture: {err}', file=sys.stderr)
        return 1

    ok = run_checks(reflow, src, expected, quiet=False)

    # Front matter opens only on the very first line. A '---' later, even
    # with nothing written out yet, is a setext underline, so the fixture
    # (which opens with front matter) cannot show this one.
    late = 'Title\n---\nname: x\n---\n'
    if reflow(late) != late:
        ok = False
        print('FAIL  a --- after the first line opened front matter',
              file=sys.stderr)
    else:
        print('pass  front matter only on the first line')

    # Fenced code is copied as found: a shorter run or one with an info string
    # does not close a fence, and a blank run inside one is not collapsed.
    # A numbered item after an indented paragraph in the item above stays an
    # item, while a paragraph at the margin still closes the list.
    for name, text, want in (
            ('a ``` inside a ```` fence', '````\n```\na\nb\n````\n', None),
            ('a ```python line inside a fence', '```\n```python\na\nb\n```\n', None),
            ('a blank run inside a fence', '```\na\n\n\n\nb\n```\n', None),
            ('11. after a paragraph inside 10.', '10. a\n\n   b\n   c\n11. d\n',
             '10. a\n\n   b c\n11. d\n'),
            ('2. after a paragraph at the margin', '- a\n\nPara\n2. x\n',
             '- a\n\nPara 2. x\n')):
        want = text if want is None else want
        got = reflow(text)
        if got != want:
            ok = False
            print(f'FAIL  {name}: got {got!r}', file=sys.stderr)
        else:
            print(f'pass  {name}')

    # The fixture file ends in a newline, so its last paragraph is flushed by
    # the blank line that follows. A file without one needs the final flush.
    if reflow('no final\nnewline') != 'no final newline\n':
        ok = False
        print('FAIL  a last paragraph with no newline after it was lost',
              file=sys.stderr)
    else:
        print('pass  last paragraph kept without a final newline')

    # The two checks after the fixture match only fire on faults the match
    # cannot see, so the real reflow never exercises them. Each is planted
    # here: a stand-in that matches the expected file but is not idempotent,
    # and one whose expected file lost a word. Both must fail.
    def not_idempotent(text):
        return expected if text == src else text + 'x\n'
    lossy = expected.replace('wrapped', '', 1)

    def drops_a_word(text):
        return lossy if text == src else text
    for name, fn, want in (('idempotence', not_idempotent, expected),
                           ('token', drops_a_word, lossy)):
        if run_checks(fn, src, want, quiet=True):
            ok = False
            print(f'FAIL  planted {name} fault passed the checks',
                  file=sys.stderr)
        else:
            print(f'pass  planted {name} fault is caught')

    # --check is a gate only if its exit status says what it found: 1 for a
    # file that would change, 0 for one already unwrapped.
    with tempfile.TemporaryDirectory() as tmp:
        for name, text, want in (('a wrapped', 'a\nb\n', 1),
                                 ('an unwrapped', 'a b\n', 0)):
            path = os.path.join(tmp, name.split()[-1] + '.md')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(text)
            got = process([path], check=True, quiet=True)
            with open(path, encoding='utf-8') as fh:
                kept = fh.read() == text
            if got != want or not kept:
                ok = False
                print(f'FAIL  --check on {name} file exited {got}, '
                      f'want {want}{"" if kept else ", and wrote it"}',
                      file=sys.stderr)
            else:
                print(f'pass  --check on {name} file exits {want}')

    # The write path: a wrapped file is rewritten in place, and an unreadable
    # one is reported and fails the run without stopping the files after it.
    with tempfile.TemporaryDirectory() as tmp:
        wrapped = os.path.join(tmp, 'wrapped.md')
        with open(wrapped, 'w', encoding='utf-8') as fh:
            fh.write('a\nb\n')
        got = process([os.path.join(tmp, 'missing.md'), wrapped],
                      check=False, quiet=True)
        with open(wrapped, encoding='utf-8') as fh:
            rewritten = fh.read()
        if got != 1 or rewritten != 'a b\n':
            ok = False
            print(f'FAIL  write path exited {got}, want 1, and left '
                  f'{rewritten!r}, want {"a b" + chr(10)!r}', file=sys.stderr)
        else:
            print('pass  write path rewrites a file past an unreadable one')

    return 0 if ok else 1


def run_checks(fn, src, expected, quiet):
    """Fixture match, idempotence and token checks on reflow function fn."""
    def say(msg, bad):
        if not quiet:
            print(msg, file=sys.stderr if bad else sys.stdout)

    ok = True

    got = fn(src)
    if got != expected:
        ok = False
        say('FAIL  fixture output does not match expected:', True)
        for line in difflib.unified_diff(
                expected.split('\n'), got.split('\n'),
                fromfile='expected', tofile='got', lineterm=''):
            say('  ' + line, True)
    else:
        say('pass  fixture reflows to the expected output', False)

    if fn(expected) != expected:
        ok = False
        say('FAIL  not idempotent: reflowing the expected output changed it',
            True)
    else:
        say('pass  idempotent on already-unwrapped input', False)

    if tokens(src) != tokens(got):
        ok = False
        say('FAIL  token stream changed', True)
    else:
        say('pass  token stream unchanged', False)

    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('files', nargs='*', metavar='FILE')
    ap.add_argument('--check', '-n', action='store_true',
                    help='report changes without writing')
    ap.add_argument('--selftest', action='store_true',
                    help='run the bundled fixture and exit')
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if not args.files:
        ap.error('no files given')

    return process(args.files, args.check)


def process(paths, check, quiet=False):
    """Reflow each file, or with check only report. 1 on any failure, or
    with check on any file that would change."""
    def say(msg):
        if not quiet:
            print(msg)

    failed = False
    for path in paths:
        try:
            with open(path, encoding='utf-8') as fh:
                before = fh.read()
        except OSError as err:
            print(f'error  {path}: {err}', file=sys.stderr)
            failed = True
            continue

        after = reflow(before)

        if tokens(before) != tokens(after):
            print(f'FAILED {path}: token stream changed, not written',
                  file=sys.stderr)
            failed = True
            continue

        if before == after:
            say(f'ok     {path} (already unwrapped)')
            continue

        n_before, n_after = len(before.split('\n')), len(after.split('\n'))
        if check:
            say(f'would  {path}: {n_before} -> {n_after} lines')
            failed = True
            continue

        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(after)
        say(f'wrote  {path}: {n_before} -> {n_after} lines')

    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
