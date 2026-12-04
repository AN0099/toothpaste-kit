#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 Aidan Naveja
#
# SPDX-License-Identifier: Apache-2.0
"""cred-fetch-gate: refuse a read that would print a credential into the transcript.

PreToolUse hook, matcher Bash. Written after an agent listed a repository's
webhooks with `gh api repos/OWNER/REPO/hooks` and a selector that took each
hook's config URL, then masked the output. One integration kept its token in
the URL's query string, the mask missed it, and the token reached the
transcript. Masking after the fetch is the defect: the control is not
fetching the field. So this hook refuses the fetch.

Rule, per `gh api` call in the command (calls are split at ; | & && || and
newlines):
  - Its path names a credential-bearing object: hooks, keys, secrets,
    access_tokens, registration-token or remove-token.
  - It is then allowed only with a -q/--jq selector matching SAFE_SEL
    exactly: an optional `.[] |`, then one safe field (`.events`), an object
    of safe fields in shorthand (`{id, events}`), or `length`. Anything else
    is refused: no selector, a --template, a bare `.` or `.[]`, any field
    outside SAFE (config above all), string indexing, or a second output. A
    fixed form is checked because a jq expression cannot be shown safe by
    listing the names it mentions.
Also refused outright: `gh auth token`, `gh auth status` with -t or
--show-token, and curl or wget naming api.github.com with one of those paths,
since neither takes a selector.

Does not check: a token read any other way (a config file, printenv, another
service's API, a script that calls the API itself). It sees GitHub's API
through gh, curl and wget only.

Exit 0 allows; exit 2 blocks, with the reason on stderr. Unlike the kit's
other hooks, an internal error also exits 2: a credential gate that cannot
read the call fails closed.

    cred-fetch-gate.py --selftest   planted block and allow cases, the
                                    original command among them
"""
import json
import re
import shlex
import subprocess
import sys
from urllib.parse import urlsplit

CRED_PATH = re.compile(r"/(hooks|keys|secrets|access_tokens|registration-token|remove-token)(/|\b|$)")
SAFE = ("id", "events", "active", "name", "type", "created_at", "updated_at")
_F = "(?:%s)" % "|".join(SAFE)
SAFE_SEL = re.compile(r"^\s*(?:\.\[\]\s*\|\s*)?(?:\{\s*%s(?:\s*,\s*%s)*\s*\}|\.%s|length)\s*$" % (_F, _F, _F))
SEPS = {";", "|", "&", "&&", "||", "|&", "(", ")"}

REASON = (
    "cred-fetch-gate: refused. This reads a credential-bearing GitHub object (%s) without a "
    "selector limited to safe fields, so its output can carry a token into the transcript. "
    "Add -q/--jq naming only %s, for example -q '.[] | {id, events}'. Fetch nothing you do "
    "not need; never mask afterwards."
)


def segments(cmd):
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";|&()")
    lex.whitespace_split = True
    seg = []
    for tok in lex:
        if tok in SEPS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(tok)
    if seg:
        yield seg


def selector(args):
    for i, a in enumerate(args):
        if a in ("-q", "--jq") and i + 1 < len(args):
            return args[i + 1]
        if a.startswith("--jq="):
            return a[5:]
    return None


def check_gh_api(args):
    paths = [a for a in args if not a.startswith("-") and CRED_PATH.search("/" + a.lstrip("/"))]
    if not paths:
        return None
    if any(a in ("-t", "--template") or a.startswith("--template=") for a in args):
        return paths[0]
    sel = selector(args)
    if sel is None or not SAFE_SEL.match(sel):
        return paths[0]
    return None


def github_cred_url(word):
    """True when word is a URL on api.github.com whose path names a credential object.

    The host is parsed and compared exactly, so case, a trailing dot or the
    name appearing elsewhere in the URL neither hides nor fakes it. curl and
    wget accept a URL with no scheme, so one is supplied before parsing."""
    url = word if "://" in word else "https://" + word
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        return False
    return host == "api.github.com" and bool(CRED_PATH.search(parts.path))


def check(cmd):
    """Return what was refused, or None when the command may run."""
    if "gh" not in cmd and "api.github.com" not in cmd.lower():
        return None
    for seg in segments(cmd):
        words = [w for w in seg if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w)] or seg
        if len(words) >= 2 and words[0] == "gh" and words[1] == "auth":
            if "token" in words[2:3] or ("status" in words[2:3] and ({"-t", "--show-token"} & set(words))):
                return "gh auth token"
        if len(words) >= 2 and words[0] == "gh" and words[1] == "api":
            hit = check_gh_api(words[2:])
            if hit:
                return hit
        if words and words[0] in ("curl", "wget"):
            for w in words[1:]:
                if github_cred_url(w):
                    return w
    return None


def main():
    data = json.load(sys.stdin)
    cmd = (data.get("tool_input") or {}).get("command") or ""
    hit = check(cmd)
    if hit:
        print(REASON % (hit, ", ".join(SAFE)), file=sys.stderr)
        return 2
    return 0


R = "repos/o/r"
BLOCK = [
    # The original command's shape: the config URL taken, then masked.
    "gh api %s/hooks -q '.[]|{id,active,events,url:(.config.url|sub(\"/[^/]+/[^/]+/github$\";\"/<redacted>/github\")),ct:.config.content_type}' 2>&1" % R,
    "date; gh pr list -R x; gh api %s/hooks" % R,
    "gh api %s/hooks/1" % R,
    "gh api -X PATCH %s/hooks/1 -f 'events[]=release'" % R,
    "gh api %s/hooks -q '.'" % R,
    "gh api %s/hooks -q '.[]'" % R,
    "gh api %s/hooks -q '.[] | {id, config}'" % R,
    "gh api %s/hooks -q '.[] | .id, .'" % R,
    "gh api %s/hooks -q '.[] | .[\"config\"]'" % R,
    "gh api %s/hooks --jq '.[].config.url'" % R,
    "gh api %s/hooks -t '{{range .}}{{.config.url}}{{end}}'" % R,
    "gh api %s/keys" % R,
    "gh api orgs/x/hooks -q '.[] | {id, events}' ; gh api %s/actions/runners/registration-token -X POST" % R,
    "gh auth token",
    "gh auth status --show-token",
    "curl -s https://api.github.com/%s/hooks" % R,
    "x=1 gh api %s/hooks" % R,
    "curl -s https://API.GITHUB.COM/%s/hooks" % R,
    "curl -s api.github.com/%s/keys" % R,
    "wget -qO- https://api.github.com./%s/hooks" % R,
]
ALLOW = [
    "gh api %s/hooks -q '.[] | {id, events}'" % R,
    "gh api %s/hooks/1 -q '.events'" % R,
    "gh api -X PATCH %s/hooks/1 -f 'events[]=pull_request' -f 'events[]=release' -q '.events'" % R,
    "gh api %s/hooks -q 'length'" % R,
    "gh api %s/pulls -q '.[].number'" % R,
    "gh pr view 1 -R x --json body -q .body",
    "gh auth status",
    "echo 'gh api repos/x/hooks is refused by the gate'",
    "ls -la",
    "curl -s https://example.com/?next=api.github.com/%s/hooks" % R,
    "curl -s https://api.github.com/%s/pulls" % R,
]


def selftest():
    failed = 0
    cases = [(c, True) for c in BLOCK] + [(c, False) for c in ALLOW]
    for cmd, want in cases:
        got = check(cmd) is not None
        ok = got == want
        failed += not ok
        print("%s  %s: %s" % ("PASS" if ok else "FAIL", "block" if want else "allow", cmd[:90]))
    # Fail closed: input the hook cannot parse must block, through main().
    p = subprocess.run([sys.executable, __file__], input="not json", capture_output=True, text=True)
    ok = p.returncode == 2
    failed += not ok
    print("%s  unreadable input exits 2 (got %d)" % ("PASS" if ok else "FAIL", p.returncode))
    total = len(cases) + 1
    print("%d of %d passed" % (total - failed, total))
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    try:
        sys.exit(main())
    except Exception as e:
        print("cred-fetch-gate internal error, blocking: %s" % e, file=sys.stderr)
        sys.exit(2)
