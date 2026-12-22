#!/usr/bin/env sh

# SPDX-FileCopyrightText: 2026 Aidan Naveja
#
# SPDX-License-Identifier: Apache-2.0

# Mechanical gates for this repository.
#
# One implementation, run from two places: `.github/workflows/gates.yml` in
# CI, and by hand before a push. That is deliberate. A gate whose CI copy and
# local copy are separate texts can diverge, and the divergence is invisible
# until a contributor's clean local run is rejected by CI. It also means a
# gate checked by typing its line is not the gate that is installed, which is
# the failure this repository's conventions single out.
#
# Every gate blocks. Two of them are stated in CONTRIBUTING.md as absolutes,
# and a warn-level implementation of a stated absolute weakens the rule it
# claims to enforce.
#
# Coverage, stated because a check that does not state its coverage is not a
# check. These nineteen gates cover: the em dash ban, the private task ID ban,
# JSON wellformedness, registry self-consistency (including every vendor
# file's shape against surface-descriptor.schema.json, checked by
# scripts/schema-check.py, which fails loudly on any schema keyword it does
# not implement rather than skip it), skill frontmatter (presence, and each
# description's length and one-line YAML scalar rules), the
# reflow script's own selftest, markdown structure via scripts/mdlint.py,
# which states its own nineteen-rule coverage in its header, and the example
# workspace's stubs against docs/standing-documents.md via
# scripts/check-workspace-stubs.py and its --selftest, which states its own coverage too, and
# the remote classifier's own selftest in scripts/remote-level.sh, and
# scripts/reorient's selftest, which runs it on examples/workspace as a second
# tree and against planted positives, and scripts/link-skills.sh's selftest,
# which links the skills into a temporary directory and checks each link, and
# the hooks/ rules' structure, regex validity and planted cases via
# scripts/check-hooks.py and its --selftest, which states its own coverage, including the branch
# name guard's cases in tests/branch-guard-cases.tsv, and the branch and tag
# name rule's selftest in scripts/check-branch-name, which also fails if the
# ruleset's prefix list has drifted from the script's, and the commit-msg
# hook's attribution, provenance and sign-off rules against
# tests/attribution-cases.tsv and three sign-off cases, and the pull
# request body checker's selftest in scripts/check-pr-body, which plants each
# finding it reports, and the review-round records under
# examples/ via scripts/round-check.py, which states its own keyword coverage
# and runs its own selftest first, and the action pin check in
# scripts/sbom.py, run on planted action and docker:// pins by tag and by
# commit SHA or digest and then on this tree, so a workflow action not
# pinned by a full commit SHA, or a docker:// action not pinned by digest,
# fails, and the blog builder's selftest in scripts/blog.py, which plants
# each page and feed check it makes, then a build of blog/posts, so a post
# the builder refuses fails here and not at deploy, and each hook under
# hooks/python/ passing its own --selftest, which carries its planted
# positives and negatives. They
# do NOT cover: en dashes (ranges and clause separators are not mechanically
# separable, so that stays a review prompt), prose quality, internal link
# validity, whether a skill's Scope Pointer is last, or whether any document's
# claims are true.
#
# Usage: scripts/gates.sh            run every gate
#        scripts/gates.sh --selftest show each gate can fire, then run them

set -u

# Every gate reads paths from the kit root, so start there whatever the
# current directory. dirname, not git, so it works in a tree whose .git is
# missing, such as a container's copy. Run from elsewhere without this, the
# selftest's plants failed with messages about the gates, not the directory.
cd "$(dirname "$0")/.." || exit 2

# Most gates run python3. Without it they fail with a message about the gate,
# not about python3, so say so once, before any gate runs.
if ! command -v python3 >/dev/null 2>&1; then
  echo "gates: python3 is not installed, and most gates need it. Install python3 and run again."
  exit 2
fi

fail=0
pass_n=0
gate_start() { printf '\n== %s ==\n' "$1"; }
gate_ok()    { printf 'PASS  %s\n' "$1"; pass_n=$((pass_n + 1)); }
gate_bad()   { printf 'FAIL  %s\n' "$1"; fail=1; }

EM=$(printf '\342\200\224')   # U+2014, built rather than typed so this file
                              # does not contain the character it forbids

# ---------------------------------------------------------------- 1
gate_em_dash() {
  gate_start "no em dashes"
  # Options before `--`: after it, --exclude-dir is read as a file name and
  # .git is searched. Exit 2 means grep could not run the search, and an
  # empty result from a search that never ran is not a pass.
  hits=$(grep -rl --exclude-dir=.git -- "$EM" . 2>&1); rc=$?
  if [ "$rc" -gt 1 ]; then
    printf '%s\n' "$hits" | sed 's/^/  /'
    echo "::error::grep could not run this gate (exit $rc)"
    gate_bad "no em dashes"
  elif [ -n "$hits" ]; then
    printf '%s\n' "$hits" | sed 's/^/  /'
    echo "::error::em dash found in the files listed above"
    echo "  Exempt by filename if a file must quote one; do not loosen the pattern."
    gate_bad "no em dashes"
  else
    gate_ok "no em dashes"
  fi
}

# ---------------------------------------------------------------- 2
gate_task_ids() {
  gate_start "no private task IDs"
  hits=$(grep -rnE --exclude-dir=.git '\b(P[0-9]+-[0-9]+|OPEN_[0-9]+)\b' . 2>&1); rc=$?
  if [ "$rc" -gt 1 ]; then
    printf '%s\n' "$hits" | sed 's/^/  /'
    echo "::error::grep could not run this gate (exit $rc)"
    gate_bad "no private task IDs"
  elif [ -n "$hits" ]; then
    printf '%s\n' "$hits" | sed 's/^/  /'
    echo "::error::private task ID format found in the lines above"
    echo "  This repo uses TK- ids only. A private-format id usually means"
    echo "  private context arrived with it, so check the whole sentence."
    gate_bad "no private task IDs"
  else
    gate_ok "no private task IDs"
  fi
}

# ---------------------------------------------------------------- 3
gate_json() {
  gate_start "every .json parses"
  bad=0
  for f in $(find . -path ./.git -prune -o -name '*.json' -print | sort); do
    if ! python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$f" 2>/dev/null; then
      echo "::error file=$f::invalid JSON"
      bad=1
    fi
  done
  [ "$bad" -eq 0 ] && gate_ok "every .json parses" || gate_bad "every .json parses"
}

# ---------------------------------------------------------------- 4
gate_registry() {
  gate_start "registry entries are self-consistent"
  if python3 - <<'PY'
import glob, json, sys

def derive(c):
    if c["interface"] == "programmatic" and c["autonomy"] == "none":
        return "programmatic-contractual"
    if c["human_presence"] == "required":
        return "interactive-synchronous"
    return "autonomous-asynchronous"

bad = 0
files = [p for p in glob.glob("orchestration/registry/*.json")
         if not p.endswith("surface-descriptor.schema.json")]
for path in files:
    doc = json.load(open(path))
    for s in doc["surfaces"]:
        got = derive(s["capability"])
        if got != s["regime"]:
            print(f"::error file={path}::{s['id']} states regime "
                  f"{s['regime']}, capability derives {got}")
            bad += 1
        if not s["id"].startswith(doc["vendor"] + ":"):
            print(f"::error file={path}::{s['id']} is not under "
                  f"vendor namespace {doc['vendor']}")
            bad += 1
        if s["confidence"] == "verified" and not s["sources"]:
            print(f"::error file={path}::{s['id']} claims confidence "
                  f"'verified' with no sources")
            bad += 1
n = sum(len(json.load(open(p))["surfaces"]) for p in files)
print(f"  checked {n} surface entries across {len(files)} registry files")
sys.exit(1 if bad else 0)
PY
  then
    if python3 scripts/schema-check.py
    then gate_ok "registry entries are self-consistent"
    else gate_bad "registry entries are self-consistent"; fi
  else gate_bad "registry entries are self-consistent"; fi
}

# ---------------------------------------------------------------- 5
# The description is checked against the YAML rules for a one-line scalar
# rather than parsed, because the gates run on python3 alone and no YAML
# parser ships with it. A presence check passed skills/orient with an
# unquoted ": " that a strict loader rejects. Covers: at most 250 characters
# as written, one line, and for a plain value no ": " or trailing ":", no
# " #" (the rest is a comment), no leading indicator; a quoted value must
# close, may be followed by a comment, and is otherwise accepted. Does NOT
# cover block scalars, tags, anchors, or the name field's value. The
# selftest calls this same function.
check_descriptions() {
  python3 - "$@" <<'PY'
import re, sys
MAX = 250
def problems(v):
    p = []
    if len(v) > MAX: p.append("longer than %d characters (%d)" % (MAX, len(v)))
    if v[:1] == '"':
        if not re.fullmatch(r'"(?:[^"\\]|\\.)*"(?:\s+#.*)?', v): p.append("double quote not closed")
    elif v[:1] == "'":
        if not re.fullmatch(r"'(?:[^']|'')*'(?:\s+#.*)?", v): p.append("single quote not closed")
    elif not v: p.append("empty")
    else:
        if v[0] in ",[]{}#&*!|>%@`" or (v[0] in "-?:" and v[1:2] in ("", " ")):
            p.append("plain value starts with indicator %r" % v[0])
        if re.search(r":(\s|$)", v): p.append('plain value contains ": " (quote it, or use "; ")')
        if re.search(r"\s#", v): p.append('plain value contains " #", which starts a comment')
    return p
bad = 0
for f in sys.argv[1:]:
    lines = open(f, encoding="utf-8").read().split("\n")
    end = lines.index("---", 1) if lines[:1] == ["---"] and "---" in lines[1:] else 0
    for i in range(1, end):
        if not lines[i].startswith("description:"): continue
        p = problems(lines[i][len("description:"):].strip())
        # A blank line inside a plain value folds, so the value continues
        # past it: look at the next line that is not blank.
        nxt = next((l for l in lines[i + 1:end] if l.strip()), "")
        if nxt[:1] in (" ", "\t"):
            p.append("continues onto a second line")
        for m in p:
            print("::error file=%s,line=%d::frontmatter description %s" % (f, i + 1, m))
            bad = 1
sys.exit(bad)
PY
}

gate_frontmatter() {
  gate_start "skill frontmatter present and valid"
  bad=0
  n=0
  for f in skills/*/SKILL.md; do
    n=$((n + 1))
    head -6 "$f" | grep -q '^name:' || { echo "::error file=$f::missing frontmatter name"; bad=1; }
    head -6 "$f" | grep -q '^description:' || { echo "::error file=$f::missing frontmatter description"; bad=1; }
  done
  check_descriptions skills/*/SKILL.md || bad=1
  echo "  checked $n skills"
  [ "$bad" -eq 0 ] && gate_ok "skill frontmatter present and valid" || gate_bad "skill frontmatter present and valid"
}

# ---------------------------------------------------------------- 6
gate_reflow() {
  gate_start "reflow-md selftest"
  if python3 scripts/reflow-md.py --selftest; then
    gate_ok "reflow-md selftest"
  else
    gate_bad "reflow-md selftest"
  fi
}

# ---------------------------------------------------------------- 7
gate_markdown() {
  gate_start "markdown structure"
  if python3 scripts/mdlint.py .; then
    gate_ok "markdown structure"
  else
    gate_bad "markdown structure"
  fi
}

# ---------------------------------------------------------------- 8
gate_stubs() {
  gate_start "example workspace matches standing-documents.md"
  if python3 scripts/check-workspace-stubs.py --selftest && python3 scripts/check-workspace-stubs.py; then
    gate_ok "example workspace matches standing-documents.md"
  else
    gate_bad "example workspace matches standing-documents.md"
  fi
}

# ---------------------------------------------------------------- 9
gate_remote_level() {
  gate_start "remote-level selftest"
  if bash scripts/remote-level.sh --selftest; then
    gate_ok "remote-level selftest"
  else
    gate_bad "remote-level selftest"
  fi
}

gate_link_skills() {
  gate_start "link-skills selftest"
  if sh scripts/link-skills.sh --selftest; then
    gate_ok "link-skills selftest"
  else
    gate_bad "link-skills selftest"
  fi
}

gate_hooks() {
  gate_start "hooks rules"
  if python3 scripts/check-hooks.py --selftest && python3 scripts/check-hooks.py; then
    gate_ok "hooks rules"
  else
    gate_bad "hooks rules"
  fi
}

# ---------------------------------------------------------------- 19
# Every hook under hooks/python/ runs its own --selftest. A hook added there
# without a selftest mode fails, which is intended: a check with no planted
# case has not been shown able to fire.
hook_selftests() {
  hs_rc=0
  for h in "$1"/*.py; do
    [ -e "$h" ] || continue
    python3 "$h" --selftest >/dev/null 2>&1 || { printf 'selftest failed: %s\n' "$h"; hs_rc=1; }
  done
  return $hs_rc
}

gate_hook_selftests() {
  gate_start "python hook selftests"
  if hook_selftests hooks/python; then
    gate_ok "python hook selftests"
  else
    gate_bad "python hook selftests"
  fi
}

gate_reorient() {
  gate_start "reorient selftest"
  if bash scripts/reorient --selftest; then
    gate_ok "reorient selftest"
  else
    gate_bad "reorient selftest"
  fi
}

# ---------------------------------------------------------------- 13
gate_branch_names() {
  gate_start "branch and tag name rule"
  if sh scripts/check-branch-name --selftest; then
    gate_ok "branch and tag name rule"
  else
    gate_bad "branch and tag name rule"
  fi
}

# ---------------------------------------------------------------- 14
# Runs the hook itself, so the pattern tested is the one installed. ATTR_HOOK
# lets the selftest point it at a weakened copy.
gate_attribution() {
  gate_start "commit attribution hook"
  hook=${ATTR_HOOK:-.githooks/commit-msg}
  msg=$(mktemp) || { gate_bad "commit attribution hook: no scratch file"; return; }
  # A missing cases file must fail, not leave the three sign-off cases to
  # pass alone: n has to reach every case the file holds, plus those three.
  cases=tests/attribution-cases.tsv
  [ -r "$cases" ] || { gate_bad "commit attribution hook: $cases is not readable"; rm -f "${msg:?}"; return; }
  tab=$(printf '\t')
  want_n=$(( $(grep -cv -e '^#' -e '^$' -e "^expect$tab" "$cases") + 3 ))
  n=0
  bad=0
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|'#'*|"expect$tab"*) continue ;; esac
    want=${line%%"$tab"*}
    trailer=${line#*"$tab"}
    # %b splits a case of several trailers joined by \n into lines.
    printf 'subject\n\nbody\n\n%b\nSigned-off-by: Test Author <author@example.com>\n' "$trailer" > "$msg"
    if GIT_AUTHOR_NAME='Test Author' GIT_AUTHOR_EMAIL=author@example.com \
      sh "$hook" "$msg" >/dev/null 2>&1; then got=allow; else got=block; fi
    n=$((n + 1))
    if [ "$got" != "$want" ]; then
      printf '  wanted %s, got %s: %s\n' "$want" "$got" "$trailer"; bad=1
    fi
  done < "$cases"
  # The sign-off rule: the author's own line passes, another person's or none
  # fails.
  for c in 'allow:Signed-off-by: Test Author <author@example.com>' \
           'block:Signed-off-by: Someone Else <else@example.com>' \
           'block:no sign-off'; do
    want=${c%%:*}
    printf 'subject\n\n%s\n' "${c#*:}" > "$msg"
    if GIT_AUTHOR_NAME='Test Author' GIT_AUTHOR_EMAIL=author@example.com \
      sh "$hook" "$msg" >/dev/null 2>&1; then got=allow; else got=block; fi
    n=$((n + 1))
    if [ "$got" != "$want" ]; then
      printf '  wanted %s, got %s: %s\n' "$want" "$got" "${c#*:}"; bad=1
    fi
  done
  rm -f "${msg:?}"
  printf '  %s cases\n' "$n"
  if [ "$n" -eq "$want_n" ] && [ "$bad" -eq 0 ]; then
    gate_ok "commit attribution hook"
  else
    gate_bad "commit attribution hook"
  fi
}

# ---------------------------------------------------------------- 16
gate_pr_body() {
  gate_start "pull request body checker"
  if python3 scripts/check-pr-body --selftest >/dev/null; then
    gate_ok "pull request body checker"
  else
    gate_bad "pull request body checker"
  fi
}

# ---------------------------------------------------------------- 18
# Review rounds (docs/review-rounds.md). Runs scripts/round-check.py's own
# selftest, then --cases on every schema-cases directory under examples/ (one
# holding a cases.json), so each case, invalid ones included, still gets the
# expect it records. Then the validator over every round directory under
# examples/: a directory holding a review-round.json, except under an invalid/
# directory, whose cases are expected to fail and are not a success path. A tree with
# none of the review-round files has nothing to check, and says so; a tree
# with some of them and no validator fails, because records nobody checks are
# what the gate exists to stop.
gate_review_rounds() {
  gate_start "review-round records"
  if [ ! -f scripts/round-check.py ]; then
    if [ -d orchestration/schemas/round ] || [ -d examples/review-round ]; then
      echo "review-round files are present but scripts/round-check.py is not"
      gate_bad "review-round records"
    else
      echo "no review-round files in this tree"
      gate_ok "review-round records"
    fi
    return
  fi
  # Quiet on success, whole on failure: the selftest's own lines name the
  # case that did not behave.
  if ! out=$(python3 scripts/round-check.py --selftest --require-roles 2>&1); then
    printf '%s\n' "$out"
    gate_bad "review-round records: round-check selftest"
    return
  fi
  # Each schema-cases directory must still match the expect its cases.json
  # records, invalid cases included; the round directories below are only
  # the valid ones.
  cases_bad=0
  for c in $(find examples -name cases.json 2>/dev/null | sort); do
    if ! out=$(python3 scripts/round-check.py --cases "$(dirname "$c")" 2>&1); then
      printf '%s\n' "$out"
      cases_bad=1
    fi
  done
  if [ "$cases_bad" -ne 0 ]; then
    gate_bad "review-round records: schema cases differ from cases.json"
    return
  fi
  dirs=$(find examples -name review-round.json ! -path '*/invalid/*' 2>/dev/null | sed 's|/review-round.json$||' | sort)
  if [ -z "$dirs" ]; then
    gate_ok "review-round records (selftest only, no round directory under examples/)"
    return
  fi
  # Word splitting on $dirs is intended: kit paths hold no spaces, and
  # mdlint's file-name rules keep it that way.
  # shellcheck disable=SC2086
  if python3 scripts/round-check.py $dirs; then
    gate_ok "review-round records"
  else
    gate_bad "review-round records"
  fi
}

# ---------------------------------------------------------------- 19
gate_sbom() {
  gate_start "sbom"
  if python3 scripts/sbom.py --selftest && python3 scripts/sbom.py >/dev/null; then
    gate_ok "sbom"
  else
    gate_bad "sbom"
  fi
}

# ---------------------------------------------------------------- 20
# The selftest, then a build of blog/posts itself into a scratch directory,
# since pages.yml deploys only what builds and the selftest reads no post.
blog_check() {
  python3 scripts/blog.py --selftest 2>&1 || return 1
  site=$(mktemp -d) || return 1
  python3 scripts/blog.py build "$site/out" 2>&1
  rc=$?
  rm -rf "${site:?}"
  return $rc
}

gate_blog() {
  gate_start "blog"
  if out=$(blog_check); then
    gate_ok "blog"
  else
    printf '%s\n' "$out" | grep -E '^FAIL|failure' || printf '%s\n' "$out" | tail -5
    gate_bad "blog"
  fi
}

run_all() {
  gate_em_dash
  gate_task_ids
  gate_json
  gate_registry
  gate_frontmatter
  gate_reflow
  gate_markdown
  gate_stubs
  gate_remote_level
  gate_reorient
  gate_link_skills
  gate_hooks
  gate_hook_selftests
  gate_branch_names
  gate_attribution
  gate_pr_body
  gate_review_rounds
  gate_sbom
  gate_blog
  printf '\n%s of 19 gates passed\n' "$pass_n"
  [ "$fail" -eq 0 ] || { echo "gates: FAILED"; return 1; }
  echo "gates: all passed"
  return 0
}

# A gate that has never returned a hit has not been shown capable of
# returning one, so each of the first five, and the eighth, is run against a
# planted positive in a scratch tree, as are 12, 13, 14, 16, 18, 19 and 20. Gates 6, 9, 10
# and 11 run their tools' own selftests, which carry their own planted cases, and
# gate 7 plants one positive per rule below.
run_selftest() {
  tmp=$(mktemp -d) || return 1
  # Each signal gets its own handler WITH an exit. A handler that only cleans
  # up returns to where the shell was interrupted, so the run continued against
  # a scratch tree that had just been deleted. Codes are the conventional
  # 128 plus the signal number.
  trap 'rm -rf "$tmp"' EXIT
  trap 'rm -rf "$tmp"; exit 130' INT
  trap 'rm -rf "$tmp"; exit 143' TERM
  plant_fail=0
  plant_n=0 # counted as the plants run, so the closing line cannot drift from the code
  # The two senses are opposite and conflating them reports backwards, which
  # is how the first draft of this selftest "failed" against gates that were
  # working. A search gate fires by FINDING the plant, so exit 0 is correct.
  # A validity gate fires by REJECTING the plant, so non-zero is correct.
  plant_found() {    # expects exit 0: the search found the planted positive
    plant_n=$((plant_n + 1))
    if [ "$1" -eq 0 ]; then
      printf 'PLANT ok    %s fires on a planted positive\n' "$2"
    else
      printf 'PLANT FAIL  %s did not find a planted positive\n' "$2"; plant_fail=1
    fi
  }
  # A validity gate fires by REJECTING the plant, so non-zero is correct. But
  # non-zero is also what a validator returns when it cannot open the file at
  # all, and those are not the same result. Checked: pointing the JSON and
  # frontmatter plants at a path that does not exist produced PLANT ok from
  # both. So a validity plant takes two exit codes, and the clean fixture is
  # what makes the rejection mean anything.
  plant_rejected() { # $1 exit on the bad fixture, $2 exit on the good one
    plant_n=$((plant_n + 1))
    if [ "$1" -ne 0 ] && [ "$2" -eq 0 ]; then
      printf 'PLANT ok    %s rejects a plant and accepts a clean fixture\n' "$3"
    elif [ "$1" -eq 0 ]; then
      printf 'PLANT FAIL  %s accepted a planted positive\n' "$3"; plant_fail=1
    else
      printf 'PLANT FAIL  %s rejected its own clean fixture, so the non-zero on the plant proves nothing\n' "$3"; plant_fail=1
      # The cause is often not the plant: a gate that fails on everything,
      # such as a validator whose own selftest broke, fails the clean copy
      # too. Show what the gate said about the clean copy, so the line above
      # is not the only clue.
      if [ -s "$tmp/gate.out" ]; then
        printf '            the gate said, on the clean fixture:\n'
        grep -v '^[[:space:]]*$' "$tmp/gate.out" | head -n 8 | sed 's/^/              /'
      fi
    fi
    rm -f "$tmp/gate.out"
  }

  # The two search gates run as installed, by calling their own functions in
  # a planted tree. A copy of a gate's grep line can fire while the line in
  # the gate is blind, which is what happened before this selftest called
  # them. The clean fixture holds the same plant inside .git, so it also
  # proves the .git exclusion works.
  # The output of the last run is kept in $tmp/gate.out for plant_rejected.
  run_gate() { ( cd "$1" && fail=0 && "$2" >"$tmp/gate.out" 2>&1; exit "$fail" ) }
  # Gate 7's own selftest passes only on mdlint's success line with no
  # PLANT FAIL, so a crash at any point fails it. The exit is not read: after
  # its plants mdlint lints the tree, and findings there exit 1.
  mdlint_selftest() { # $1 the mdlint.py to run; shows its output on failure
    md=$(python3 "$1" --selftest 2>&1)
    if printf '%s\n' "$md" | grep -q 'PLANT FAIL' ||
       ! printf '%s\n' "$md" | grep -q '^selftest: all rules fired on their plants'; then
      printf '%s\n' "$md" | grep -v '^PLANT ok' | head -n 8 | sed 's/^/  /'
      return 1
    fi
  }
  mkdir -p "$tmp/g-bad/.git" "$tmp/g-ok/.git"
  printf 'text %s text\n' "$EM" > "$tmp/g-bad/a.md"
  printf 'text %s text\n' "$EM" > "$tmp/g-ok/.git/a.md"
  run_gate "$tmp/g-bad" gate_em_dash; bad=$?
  run_gate "$tmp/g-ok" gate_em_dash
  plant_rejected $bad $? "em dash gate"

  # Assembled, for the same reason EM is: a literal here makes this file
  # itself a hit for the gate it is testing, and the real run then fails on
  # the test fixture rather than on the repository.
  rm -f "$tmp/g-bad/a.md" "$tmp/g-ok/.git/a.md"
  printf 'see P%s-%s for detail\n' 12 34 > "$tmp/g-bad/b.md"
  printf 'see P%s-%s for detail\n' 12 34 > "$tmp/g-ok/.git/b.md"
  run_gate "$tmp/g-bad" gate_task_ids; bad=$?
  run_gate "$tmp/g-ok" gate_task_ids
  plant_rejected $bad $? "private task ID gate"

  printf '{"unclosed": \n' > "$tmp/c.json"
  python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$tmp/c.json" 2>/dev/null
  bad=$?
  printf '{"closed": true}\n' > "$tmp/c-ok.json"
  python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$tmp/c-ok.json" 2>/dev/null
  plant_rejected $bad $? "JSON parse gate"

  # a registry file whose stated regime contradicts its own capability
  cat > "$tmp/r.json" <<'JSON'
{"vendor":"acme","surfaces":[{"id":"acme:x","regime":"interactive-synchronous",
 "capability":{"interface":"programmatic","autonomy":"none","human_presence":"optional"},
 "confidence":"verified","sources":[]}]}
JSON
  python3 - "$tmp/r.json" <<'PY' >/dev/null 2>&1
import json, sys
def derive(c):
    if c["interface"] == "programmatic" and c["autonomy"] == "none":
        return "programmatic-contractual"
    if c["human_presence"] == "required":
        return "interactive-synchronous"
    return "autonomous-asynchronous"
doc = json.load(open(sys.argv[1]))
bad = 0
for s in doc["surfaces"]:
    if derive(s["capability"]) != s["regime"]: bad += 1
    if s["confidence"] == "verified" and not s["sources"]: bad += 1
sys.exit(1 if bad else 0)
PY
  bad=$?

  # The same validator against an entry whose regime does match its capability.
  cat > "$tmp/r-ok.json" <<'JSON'
{"vendor":"acme","surfaces":[{"id":"acme:x","regime":"programmatic-contractual",
 "capability":{"interface":"programmatic","autonomy":"none","human_presence":"optional"},
 "confidence":"verified","sources":["https://example.com/doc"]}]}
JSON
  python3 - "$tmp/r-ok.json" <<'PY' >/dev/null 2>&1
import json, sys
def derive(c):
    if c["interface"] == "programmatic" and c["autonomy"] == "none":
        return "programmatic-contractual"
    if c["human_presence"] == "required":
        return "interactive-synchronous"
    return "autonomous-asynchronous"
doc = json.load(open(sys.argv[1]))
bad = 0
for s in doc["surfaces"]:
    if derive(s["capability"]) != s["regime"]: bad += 1
    if s["confidence"] == "verified" and not s["sources"]: bad += 1
sys.exit(1 if bad else 0)
PY
  plant_rejected $bad $? "registry consistency gate"

  # schema-check.py validates every registry vendor file against
  # surface-descriptor.schema.json. The plant breaks a vendor file's shape
  # (sources as a string, not an array), not the schema.
  for d in sc-bad sc-ok; do
    mkdir -p "$tmp/$d/orchestration/registry" "$tmp/$d/orchestration/schemas" "$tmp/$d/scripts"
    cp orchestration/registry/surface-descriptor.schema.json "$tmp/$d/orchestration/registry/"
    cp orchestration/schemas/event-base.json "$tmp/$d/orchestration/schemas/"
    cp scripts/schema-check.py "$tmp/$d/scripts/"
  done
  cat > "$tmp/sc-bad/orchestration/registry/acme.json" <<'JSON'
{"vendor":"acme","surfaces":[{"id":"acme:x","display_name":"X",
 "capability":{"interface":"programmatic","autonomy":"none","human_presence":"optional",
 "workspace":"none","tool_execution":"none","egress":"local","audit":"unknown"},
 "regime":"programmatic-contractual","confidence":"derived","verified_on":"2026-10-27",
 "sources":"not-an-array"}]}
JSON
  cat > "$tmp/sc-ok/orchestration/registry/acme.json" <<'JSON'
{"vendor":"acme","surfaces":[{"id":"acme:x","display_name":"X",
 "capability":{"interface":"programmatic","autonomy":"none","human_presence":"optional",
 "workspace":"none","tool_execution":"none","egress":"local","audit":"unknown"},
 "regime":"programmatic-contractual","confidence":"derived","verified_on":"2026-10-27",
 "sources":[]}]}
JSON
  ( cd "$tmp/sc-bad" && python3 scripts/schema-check.py ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/sc-ok" && python3 scripts/schema-check.py ) >/dev/null 2>&1
  plant_rejected $bad $? "schema-check gate"

  # More schema-check plants, one per rule it applies, each with a clean
  # fixture of its own: the keyword walk in every place a schema nests, each
  # keyword and format value, type lists, pointer escapes, relative $refs
  # inside the referenced file, every registry file read, and the no-argument
  # rule. A case that edits the schema keeps the edit in its clean fixture too,
  # so the clean copy shows the edit alone is accepted. The registry and
  # schemas in the tree are not touched; these are copies under $tmp.
  python3 - "$tmp/scx" <<'PY'
import copy, json, os, shutil, sys
root = sys.argv[1]
SC = json.load(open("orchestration/registry/surface-descriptor.schema.json"))
EB = json.load(open("orchestration/schemas/event-base.json"))
OK = {"vendor": "acme", "surfaces": [{"id": "acme:x", "display_name": "X",
      "capability": {"interface": "programmatic", "autonomy": "none",
                     "human_presence": "optional", "workspace": "none",
                     "tool_execution": "none", "egress": "local", "audit": "unknown"},
      "regime": "programmatic-contractual", "confidence": "derived",
      "verified_on": "2026-10-27", "sources": []}]}
def sd(s): return s["definitions"]["surface_descriptor"]
def sp(s): return sd(s)["properties"]
def doc(**kw):
    d = copy.deepcopy(OK); d["surfaces"][0].update(kw); return d
def typed(s):
    sp(s).update({"n_int": {"type": "integer"}, "n_bool": {"type": "boolean"},
                  "n_null": {"type": ["string", "null"]}})
TYPED_OK = doc(n_int=3, n_bool=True, n_null=None)
def renamed(s):
    sd_ = s["definitions"].pop("surface_descriptor")
    s["definitions"]["surface/descriptor"] = sd_
    s["properties"]["surfaces"]["items"]["$ref"] = "#/definitions/surface~1descriptor"
def hop(s, e):
    e["definitions"]["cp_hop"] = {"$ref": "event-base.json#/definitions/capability_profile"}
    sp(s)["capability"]["$ref"] = "../schemas/event-base.json#/definitions/cp_hop"
def fmt(f):
    def edit(s): sp(s)["verified_on"]["format"] = f
    return edit
def unanchored(s): s["properties"]["vendor"]["pattern"] = "cm"
# name: (schema edit, event-base edit, bad files, clean files); files map name -> doc
CASES = {
  "kw-top": (lambda s: s.update(minProperties=1), None, None, None),
  "kw-properties": (lambda s: s["properties"]["vendor"].update(maxLength=9), None, None, None),
  "kw-definitions": (lambda s: sd(s).update(additionalProperties=False), None, None, None),
  "kw-items": (lambda s: sp(s)["sources"]["items"].update(minLength=1), None, None, None),
  "kw-event-base": (None, lambda e: e["definitions"]["capability_profile"].update(additionalProperties=False), None, None),
  "enum": (None, None, {"acme.json": doc(regime="bogus")}, None),
  "type-string": (None, None, {"acme.json": doc(display_name=5)}, None),
  "type-object": (None, None, {"acme.json": doc(capability="none")}, None),
  "type-integer": (typed, None, {"acme.json": doc(n_int=True)}, {"acme.json": TYPED_OK}),
  "type-boolean": (typed, None, {"acme.json": doc(n_bool=1)}, {"acme.json": TYPED_OK}),
  "pattern": (None, None, {"acme.json": doc(id="Acme:x")}, None),
  "pattern-unanchored": (unanchored, None, {"acme.json": dict(OK, vendor="xyz")}, {"acme.json": OK}),
  "format-date": (None, None, {"acme.json": doc(verified_on="2026-13-01")}, None),
  "format-date-suffix": (None, None, {"acme.json": doc(verified_on="2026-10-27 05")}, None),
  "format-date-time": (fmt("date-time"), None, {"acme.json": doc(verified_on="2026-10-27 noon")},
                       {"acme.json": doc(verified_on="2026-10-27T00:00:00Z")}),
  "format-unknown": (fmt("email"), None, None, {}),
  "format-uri-no-netloc": (None, None, {"acme.json": doc(sources=["https:example.com"])}, None),
  "format-uri-no-scheme": (None, None, {"acme.json": doc(sources=["//example.com/doc"])}, None),
  "required": (None, None, {"acme.json": {"vendor": "acme", "surfaces": [
      {k: v for k, v in OK["surfaces"][0].items() if k != "display_name"}]}}, None),
  "items-second": (None, None, {"acme.json": doc(sources=["https://example.com/a", "bad"])}, None),
  "pointer-escape": (renamed, None, {"acme.json": doc(sources="bad")}, {"acme.json": OK}),
  "ref-in-event-base": (hop, hop, {"acme.json": doc(sources="bad")}, {"acme.json": OK}),
  "files-last": (None, None, {"aaa.json": OK, "zzz.json": doc(regime="bogus")}, {"aaa.json": OK, "zzz.json": OK}),
}
for name, (se, ee, bad, ok) in CASES.items():
    for kind, files in (("bad", bad), ("ok", ok)):
        s, e = copy.deepcopy(SC), copy.deepcopy(EB)
        # A schema edit always goes to the bad copy, and to the clean copy only
        # when the case names clean files: a keyword plant (clean None) or
        # format-unknown (clean {}) needs the untouched schema there.
        if kind == "bad" or ok:
            if se and ee and se is ee: se(s, e)
            else:
                if se: se(s)
                if ee: ee(e)
        files = files if files else {"acme.json": OK}
        d = os.path.join(root, name, kind)
        os.makedirs(d + "/orchestration/registry"); os.makedirs(d + "/orchestration/schemas")
        os.makedirs(d + "/scripts")
        shutil.copy("scripts/schema-check.py", d + "/scripts/")
        json.dump(s, open(d + "/orchestration/registry/surface-descriptor.schema.json", "w"))
        json.dump(e, open(d + "/orchestration/schemas/event-base.json", "w"))
        for fn, body in files.items():
            json.dump(body, open(d + "/orchestration/registry/" + fn, "w"))
    print(name)
PY
  [ $? -eq 0 ] || { echo "PLANT FAIL  schema-check fixtures could not be built"; plant_fail=1; }
  for c in "$tmp"/scx/*/; do
    c=${c%/}
    ( cd "$c/bad" && python3 scripts/schema-check.py ) >/dev/null 2>&1
    bad=$?
    ( cd "$c/ok" && python3 scripts/schema-check.py ) >"$tmp/gate.out" 2>&1
    plant_rejected $bad $? "schema-check gate (${c##*/})"
  done
  ( cd "$tmp/sc-ok" && python3 scripts/schema-check.py --verbose ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/sc-ok" && python3 scripts/schema-check.py ) >/dev/null 2>&1
  plant_rejected $bad $? "schema-check gate (an argument)"
  # scripts/compliance.sh with its tool not installed: it fails without
  # --allow-missing and exits 0 with it, so a check that could not run is
  # never read as a pass. Nothing needs installing for this, as for any gate.
  COMPLIANCE_REUSE=gates-selftest-not-installed sh scripts/compliance.sh >/dev/null 2>&1
  bad=$?
  COMPLIANCE_REUSE=gates-selftest-not-installed sh scripts/compliance.sh --allow-missing >/dev/null 2>&1
  plant_rejected $bad $? "compliance.sh, a missing tool without --allow-missing"

  mkdir -p "$tmp/skills/nofm" "$tmp/skills/withfm"
  printf -- '---\ndescription: has no name\n---\n' > "$tmp/skills/nofm/SKILL.md"
  head -6 "$tmp/skills/nofm/SKILL.md" | grep -q '^name:'
  bad=$?
  printf -- '---\nname: withfm\ndescription: has one\n---\n' > "$tmp/skills/withfm/SKILL.md"
  head -6 "$tmp/skills/withfm/SKILL.md" | grep -q '^name:'
  plant_rejected $bad $? "frontmatter gate"

  # One plant per description rule, each against the same clean fixture, which
  # holds one passing case per allowed form. A rule that stopped firing fails
  # its own line here rather than hiding behind another rule's plant.
  fm() { printf -- '---\nname: x\ndescription: %s\n---\n' "$2" > "$tmp/$1.md"; }
  {
    printf -- '---\nname: ok\ndescription: plain text, a:b and a#b, see sibling\n'
    printf 'description: "quoted: with \\" escaped # inside" # and a comment\n'
    printf "description: 'single: it''s fine'\n"
    printf 'description: -leading dash word\n'
    printf 'description: %0250d\n---\n' 0
  } > "$tmp/fm-ok.md"
  check_descriptions "$tmp/fm-ok.md" >/dev/null; good=$?
  fm long "$(printf '%0251d' 0)"
  fm colon 'index of things: with a colon'
  fm colonend 'ends with a colon:'
  fm hash 'text # then a comment'
  fm indicator '&anchor-looking start'
  fm dquote '"never closed'
  fm squote "'it's not doubled'"
  printf -- '---\nname: x\ndescription: first line\n  second line\n---\n' > "$tmp/multi.md"
  printf -- '---\nname: x\ndescription: first line\n\n  after a blank line\n---\n' > "$tmp/multiblank.md"
  for p in long colon colonend hash indicator dquote squote multi multiblank; do
    check_descriptions "$tmp/$p.md" >/dev/null; bad=$?
    plant_rejected $bad $good "frontmatter description: $p"
  done
  # The rules above, through the gate as installed, so a gate that stopped
  # calling check_descriptions is caught too. The plant is the orient case.
  mkdir -p "$tmp/fg-bad/skills/a" "$tmp/fg-ok/skills/a"
  printf -- '---\nname: a\ndescription: Orient first: then act\n---\n' > "$tmp/fg-bad/skills/a/SKILL.md"
  printf -- '---\nname: a\ndescription: Orient first; then act\n---\n' > "$tmp/fg-ok/skills/a/SKILL.md"
  run_gate "$tmp/fg-bad" gate_frontmatter; bad=$?
  run_gate "$tmp/fg-ok" gate_frontmatter
  plant_rejected $bad $? "frontmatter gate, description as installed"

  # A stub the document does not describe, against a stub it does.
  # The script's default paths are relative to the working directory, so each
  # planted tree has the repository's layout.
  stubs="$PWD/scripts/check-workspace-stubs.py"
  for t in st-bad st-ok; do
    mkdir -p "$tmp/$t/docs" "$tmp/$t/examples/workspace/.agents"
    printf '## The document set\n\n| Document | Role |\n|---|---|\n| `index.md` | Manifest |\n| `notes.md` | Notes |\n' > "$tmp/$t/docs/standing-documents.md"
    printf -- '- `.agents/notes.md`\n' > "$tmp/$t/examples/workspace/index.md"
    : > "$tmp/$t/examples/workspace/.agents/notes.md"
  done
  : > "$tmp/st-bad/examples/workspace/.agents/undescribed.md"
  ( cd "$tmp/st-bad" && python3 "$stubs" ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/st-ok" && python3 "$stubs" ) >/dev/null 2>&1
  plant_rejected $bad $? "workspace stub gate"

  # Each plant is a copy of the real hooks with one fault, so only the check
  # aimed at that fault can reject it: an uncompilable pattern added, then a
  # blocking rule weakened so one of its planted cases no longer fires.
  hk="$PWD/scripts/check-hooks.py"
  for d in hk-bad hk-case hk-ok; do mkdir -p "$tmp/$d" && cp -R hooks "$tmp/$d/hooks"; done
  printf -- '---\nname: broken\nevent: bash\naction: block\nconditions:\n  - field: command\n    operator: regex_match\n    pattern: (unclosed\n---\n' > "$tmp/hk-bad/hooks/hookify.broken.local.md"
  nogi=hooks/hookify.repomix-no-gitignore.local.md
  sed 's/pattern: --no-gitignore/pattern: --never-given/' "$nogi" > "$tmp/hk-case/$nogi"
  ( cd "$tmp/hk-bad" && python3 "$hk" ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/hk-ok" && python3 "$hk" ) >/dev/null 2>&1
  plant_rejected $bad $? "hooks gate, pattern"
  ( cd "$tmp/hk-case" && python3 "$hk" ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/hk-ok" && python3 "$hk" ) >/dev/null 2>&1
  plant_rejected $bad $? "hooks gate, planted case"

  # Gate 19: a copy of hooks/python/ with one added hook whose selftest fails.
  for d in hs-bad hs-ok; do mkdir -p "$tmp/$d" && cp hooks/python/*.py "$tmp/$d/"; done
  printf 'import sys\nsys.exit(1)\n' > "$tmp/hs-bad/planted.py"
  hook_selftests "$tmp/hs-bad" >/dev/null 2>&1
  bad=$?
  hook_selftests "$tmp/hs-ok" >/dev/null 2>&1
  plant_rejected $bad $? "python hook selftests"

  # Gate 13: the rule's own selftest must fail when the ruleset's prefix list
  # drifts from the script's. The copy drops one prefix from the ruleset.
  for d in bn-bad bn-ok; do
    mkdir -p "$tmp/$d/scripts" "$tmp/$d/.github/rulesets" && cp scripts/check-branch-name "$tmp/$d/scripts/"
  done
  cp .github/rulesets/branch-names.json "$tmp/bn-ok/.github/rulesets/"
  grep -v 'refs/heads/licence/' .github/rulesets/branch-names.json > "$tmp/bn-bad/.github/rulesets/branch-names.json"
  sh "$tmp/bn-bad/scripts/check-branch-name" --selftest >/dev/null 2>&1
  bad=$?
  sh "$tmp/bn-ok/scripts/check-branch-name" --selftest >/dev/null 2>&1
  plant_rejected $bad $? "branch name gate, prefix drift"
  # And when --tag-new no longer compares a tag with the existing ones.
  sed 's/    if ! version_gt /    if false \&\& version_gt /' scripts/check-branch-name > "$tmp/bn-bad/scripts/check-branch-name"
  cp .github/rulesets/branch-names.json "$tmp/bn-bad/.github/rulesets/"
  if cmp -s scripts/check-branch-name "$tmp/bn-bad/scripts/check-branch-name"; then
    echo "PLANT FAIL  branch name gate, tag comparison removed: the plant did not apply"; plant_fail=1
  else
    sh "$tmp/bn-bad/scripts/check-branch-name" --selftest >/dev/null 2>&1
    bad=$?
    sh "$tmp/bn-ok/scripts/check-branch-name" --selftest >/dev/null 2>&1
    plant_rejected $bad $? "branch name gate, tag comparison removed"
  fi
  # And when the ruleset excludes more than main and <prefix>/*, with the
  # prefix list unchanged.
  sed 's|"refs/heads/main",|"refs/heads/main", "refs/heads/*",|' .github/rulesets/branch-names.json > "$tmp/bn-bad/.github/rulesets/branch-names.json"
  cp scripts/check-branch-name "$tmp/bn-bad/scripts/"
  sh "$tmp/bn-bad/scripts/check-branch-name" --selftest >/dev/null 2>&1
  bad=$?
  sh "$tmp/bn-ok/scripts/check-branch-name" --selftest >/dev/null 2>&1
  plant_rejected $bad $? "branch name gate, ruleset widened"
  # And when the ruleset is missing, so the lists cannot be compared.
  rm "$tmp/bn-bad/.github/rulesets/branch-names.json"
  sh "$tmp/bn-bad/scripts/check-branch-name" --selftest >/dev/null 2>&1
  bad=$?
  sh "$tmp/bn-ok/scripts/check-branch-name" --selftest >/dev/null 2>&1
  plant_rejected $bad $? "branch name gate, ruleset missing"
  # .githooks/pre-push, in a scratch repository holding the hook and the
  # script. Each line is fed to it on its own stdin and must give its exit;
  # nothing is pushed.
  mkdir -p "$tmp/pp/scripts" "$tmp/pp/.githooks" && cp scripts/check-branch-name "$tmp/pp/scripts/" &&
    cp .githooks/pre-push "$tmp/pp/.githooks/" && ( cd "$tmp/pp" && git init -q )
  pp_sha=1111111111111111111111111111111111111111
  pp_zero=0000000000000000000000000000000000000000
  pp_bad=0
  for pp_c in "1 refs/heads/x $pp_sha refs/heads/wip/x $pp_zero" \
              "0 refs/heads/x $pp_sha refs/heads/docs/a $pp_zero" \
              "1 refs/tags/v1.2 $pp_sha refs/tags/v1.2 $pp_zero" \
              "0 (delete) $pp_zero refs/heads/wip/x $pp_sha"; do
    pp_want=${pp_c%% *}
    printf '%s\n' "${pp_c#* }" | ( cd "$tmp/pp" && sh .githooks/pre-push origin /nonexistent ) >/dev/null 2>&1
    pp_got=$?
    if [ "$pp_got" -ne "$pp_want" ]; then
      echo "PLANT FAIL  pre-push hook, '${pp_c#* }': wanted exit $pp_want, got $pp_got"; pp_bad=1; plant_fail=1
    fi
  done
  plant_n=$((plant_n + 1))
  [ "$pp_bad" -eq 0 ] && echo "PLANT ok    pre-push hook gives each planted line its wanted exit"

  # Gate 14: a copy of the hook missing one trailer must fail its cases.
  sed 's/Assisted-by/Assisted-xx/' .githooks/commit-msg > "$tmp/commit-msg-weak"
  ( fail=0; ATTR_HOOK="$tmp/commit-msg-weak" gate_attribution >/dev/null 2>&1; exit "$fail" )
  bad=$?
  ( fail=0; gate_attribution >/dev/null 2>&1; exit "$fail" )
  plant_rejected $bad $? "attribution gate, weakened hook"

  # Gate 14 again: a tree with the hook and no cases file must fail, and the
  # same tree with the cases file must pass.
  mkdir -p "$tmp/attr-none/.githooks" "$tmp/attr-ok/.githooks" "$tmp/attr-ok/tests" \
    && cp .githooks/commit-msg "$tmp/attr-none/.githooks/" && cp .githooks/commit-msg "$tmp/attr-ok/.githooks/" \
    && cp tests/attribution-cases.tsv "$tmp/attr-ok/tests/"
  run_gate "$tmp/attr-none" gate_attribution; bad=$?
  run_gate "$tmp/attr-ok" gate_attribution
  plant_rejected $bad $? "attribution gate, cases file missing"

  # The hooks checker's own selftest, on a copy that no longer counts a
  # missing event as a finding: its "no event" plant must then fail.
  mkdir -p "$tmp/hk-weak/scripts" "$tmp/hk-weak/tests" && cp -R hooks "$tmp/hk-weak/hooks" && cp tests/branch-guard-cases.tsv "$tmp/hk-weak/tests/"
  python3 - "$hk" "$tmp/hk-weak/scripts/check-hooks.py" <<'PY2'
import sys
t = open(sys.argv[1]).read()
a = 'print(f"::error file={path}::no event")\n            bad += 1\n'
assert t.count(a) == 1
open(sys.argv[2], "w").write(t.replace(a, 'print(f"::error file={path}::no event")\n'))
PY2
  ( cd "$tmp/hk-weak" && python3 scripts/check-hooks.py --selftest ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/hk-ok" && python3 "$hk" --selftest ) >/dev/null 2>&1
  plant_rejected $bad $? "hooks checker selftest, a check weakened"

  # Gate 16: a copy of the checker without its heading rule, beside a copy of
  # the template, must fail its own selftest. The rule's line becomes pass, so
  # the copy still parses and fails on the heading cases only.
  mkdir -p "$tmp/pb/scripts" "$tmp/pb/.github" && cp .github/pull_request_template.md "$tmp/pb/.github/" \
    && sed 's/^\( *\)found\.append(f"heading: .*$/\1pass/' scripts/check-pr-body > "$tmp/pb/scripts/check-pr-body"
  python3 "$tmp/pb/scripts/check-pr-body" --selftest >/dev/null 2>&1
  bad=$?
  python3 scripts/check-pr-body --selftest >/dev/null 2>&1
  plant_rejected $bad $? "pull request body gate, rule removed"

  # Gate 18: a round directory whose verifier has the reviewer's role must
  # fail the gate, and the same directory with the roles apart must pass. Both
  # trees get the validator and schemas as installed. Without the validator
  # there is nothing to plant against, and the gate itself fails if any
  # review-round file is present without it.
  # The other half: review-round files without the validator must fail, and
  # a tree with none of them must pass. This one needs nothing installed, so
  # it runs in every tree.
  mkdir -p "$tmp/rr-novalidator/examples/review-round" "$tmp/rr-none/examples"
  run_gate "$tmp/rr-novalidator" gate_review_rounds; bad=$?
  run_gate "$tmp/rr-none" gate_review_rounds
  plant_rejected $bad $? "review-round gate, records without a validator"
  if [ -f scripts/round-check.py ] && [ -d examples/review-round/schema-cases/valid/valid-complete-round ]; then
    for t in rr-bad rr-ok; do
      mkdir -p "$tmp/$t/scripts" "$tmp/$t/orchestration/schemas" "$tmp/$t/examples"
      cp scripts/round-check.py "$tmp/$t/scripts/"
      cp orchestration/roles.md "$tmp/$t/orchestration/"
      cp -R orchestration/schemas/round "$tmp/$t/orchestration/schemas/"
      cp -R examples/review-round/schema-cases/valid/valid-complete-round "$tmp/$t/examples/r"
    done
    # The plant is about independence only, so both copies drop the packet's
    # answer key, which names a file outside the copy.
    python3 - "$tmp/rr-bad/examples/r" "$tmp/rr-ok/examples/r" <<'PY'
import json, sys
for d in sys.argv[1:]:
    rnd = json.load(open(d + "/review-round.json"))
    rnd.pop("fixture", None)
    json.dump(rnd, open(d + "/review-round.json", "w"), indent=2)
d = sys.argv[1]
rep = json.load(open(d + "/review-report.json"))
dec = json.load(open(d + "/operator-decision.json"))
dec["verification"]["performedBy"]["role"] = rep["reviewer"]["role"]
json.dump(dec, open(d + "/operator-decision.json", "w"), indent=2)
PY
    run_gate "$tmp/rr-bad" gate_review_rounds; bad=$?
    run_gate "$tmp/rr-ok" gate_review_rounds
    plant_rejected $bad $? "review-round gate, self-verified finding"

    # A schema case that drifts from its recorded expect must fail the gate:
    # both trees get the kit's schema cases, and the bad one records an
    # invalid case as expected to pass.
    for t in rc-bad rc-ok; do
      mkdir -p "$tmp/$t/scripts" "$tmp/$t/orchestration/schemas" "$tmp/$t/examples"
      cp scripts/round-check.py "$tmp/$t/scripts/"
      cp orchestration/roles.md "$tmp/$t/orchestration/"
      cp -R orchestration/schemas/round "$tmp/$t/orchestration/schemas/"
      cp -R examples/review-round/schema-cases "$tmp/$t/examples/cases"
    done
    # The valid rounds' answer keys name files outside the copy, so both
    # copies drop them, as above.
    python3 - "$tmp/rc-bad/examples/cases/cases.json" "$tmp/rc-ok" "$tmp/rc-bad" <<'PY'
import glob, json, sys
for root in sys.argv[2:]:
    for f in glob.glob(root + "/examples/cases/**/review-round.json", recursive=True):
        rnd = json.load(open(f))
        if rnd.pop("fixture", None) is not None:
            json.dump(rnd, open(f, "w"), indent=2)
p = sys.argv[1]
d = json.load(open(p))
next(c for c in d["cases"] if c["expect"] == "fail")["expect"] = "pass"
json.dump(d, open(p, "w"), indent=2)
PY
    run_gate "$tmp/rc-bad" gate_review_rounds; bad=$?
    run_gate "$tmp/rc-ok" gate_review_rounds
    plant_rejected $bad $? "review-round gate, schema case drifted from its expect"
  else
    echo "PLANT skip  review-round gate: no round-check.py or valid-complete-round in this tree"
  fi

  # Gate 19: a copy of the pin check that no longer checks action pins must
  # fail its own selftest.
  mkdir -p "$tmp/sb/scripts" && sed 's/if not ok and uses not in KNOWN_TAG_PINS:/if False:/' scripts/sbom.py > "$tmp/sb/scripts/sbom.py"
  python3 "$tmp/sb/scripts/sbom.py" --selftest >/dev/null 2>&1
  bad=$?
  python3 scripts/sbom.py --selftest >/dev/null 2>&1
  plant_rejected $bad $? "sbom gate, action pin check removed"

  # Gate 20: a copy of the blog builder whose bad-character pattern matches
  # nothing must fail its own selftest.
  mkdir -p "$tmp/bl/scripts" && sed "s/^XML_BAD_CHAR = re.compile(.*/XML_BAD_CHAR = re.compile(r'(?!)')/" scripts/blog.py > "$tmp/bl/scripts/blog.py"
  python3 "$tmp/bl/scripts/blog.py" --selftest >/dev/null 2>&1
  bad=$?
  python3 scripts/blog.py --selftest >/dev/null 2>&1
  plant_rejected $bad $? "blog gate, bad-character check matches nothing"

  # Gate 20: a tree whose 0.6.0 post has the autolink that failed pages.yml
  # on main at #119 and #120 must fail the gate's build of its posts.
  mkdir -p "$tmp/bp/scripts" && cp scripts/blog.py "$tmp/bp/scripts/" && cp -r blog "$tmp/bp/"
  post="$tmp/bp/blog/posts/2026-11-10-v0.6.0.md"
  sed 's|\[kit.bridleworks.org\](https://kit.bridleworks.org/)|<https://kit.bridleworks.org/>|' blog/posts/2026-11-10-v0.6.0.md > "$post"
  # A plant that changed nothing would be a clean tree, which proves nothing.
  if grep -q '<https://kit.bridleworks.org/>' "$post"; then
    (cd "$tmp/bp" && blog_check >/dev/null 2>&1)
    bad=$?
  else
    bad=0
  fi
  blog_check >/dev/null 2>&1
  plant_rejected $bad $? "blog gate, a post the builder refuses"

  # Gate 20: on a copy of the tree, release-post refuses a version whose post
  # exists and drafts one whose post does not, and the script with no
  # subcommand prints its usage and exits 2, not 0 and not a traceback's 1.
  mkdir -p "$tmp/rp/scripts" && cp scripts/blog.py "$tmp/rp/scripts/" && cp CHANGELOG.md "$tmp/rp/" && cp -r blog "$tmp/rp/"
  rp_out=$(cd "$tmp/rp" && python3 scripts/blog.py release-post 0.6.0 2>&1)
  bad=$?
  case $rp_out in *'already exists'*) ;; *) bad=0 ;; esac
  (cd "$tmp/rp" && python3 scripts/blog.py release-post 0.2.0 >/dev/null 2>&1 && test -f blog/posts/2026-09-26-v0.2.0.md)
  plant_rejected $bad $? "blog release-post, a version whose post exists"
  (cd "$tmp/rp" && python3 scripts/blog.py >/dev/null 2>&1)
  bad=$?
  [ "$bad" -eq 2 ] || bad=0
  (cd "$tmp/rp" && python3 scripts/blog.py --help >/dev/null 2>&1)
  plant_rejected $bad $? "blog with no subcommand"

  # gates.sh from another directory: one copy of the kit holding two copies
  # of gates.sh cut down to gate 8, which reads scripts/ from the kit root,
  # both run from a third directory. The one whose cd to the kit root is
  # removed must fail, and the one with it must pass. One gate is enough to
  # show the cd works; the real run below covers every gate from the root.
  mkdir -p "$tmp/cwd-elsewhere" "$tmp/cwd"
  cp -R . "$tmp/cwd/"
  sed 's/^run_all() {$/run_all() { gate_stubs; [ "$fail" -eq 0 ]; return; }; run_all_full() {/' \
    scripts/gates.sh > "$tmp/cwd/scripts/gates-probe.sh"
  sed '/^cd "$(dirname "$0")\/\.\." || exit 2$/d' "$tmp/cwd/scripts/gates-probe.sh" > "$tmp/cwd/scripts/gates-nocd.sh"
  if cmp -s scripts/gates.sh "$tmp/cwd/scripts/gates-probe.sh" ||
     cmp -s "$tmp/cwd/scripts/gates-probe.sh" "$tmp/cwd/scripts/gates-nocd.sh"; then
    echo "PLANT FAIL  gates.sh from another directory, cd removed: the plant did not apply"; plant_fail=1
  else
    ( cd "$tmp/cwd-elsewhere" && sh "$tmp/cwd/scripts/gates-nocd.sh" ) >"$tmp/gate.out" 2>&1
    bad=$?
    ( cd "$tmp/cwd-elsewhere" && sh "$tmp/cwd/scripts/gates-probe.sh" ) >"$tmp/gate.out" 2>&1
    plant_rejected $bad $? "gates.sh from another directory, cd removed"
  fi

  # Gate 7's selftest step: a copy of mdlint that crashes in its selftest must
  # be rejected and the real one accepted. Each runs in its own directory, so
  # the lint that follows its plants reads nothing of this tree.
  mkdir -p "$tmp/md-crash" "$tmp/md-ok" "$tmp/md-exempt" "$tmp/md-control" \
    && cp scripts/mdlint.py "$tmp/md-ok/mdlint.py" || return 1
  python3 - "$tmp/md-ok/mdlint.py" "$tmp" <<'PY3' || return 1
import sys
t = open(sys.argv[1]).read()
d = sys.argv[2]
for name, a, b in (("md-crash", "def selftest():\n", "def selftest():\n    raise RuntimeError('planted')\n"),
                   ("md-exempt", "if not fm_hits and ", "if fm_hits and "),
                   ("md-control", "hits = check('<control>', clean)", "hits = ['planted']")):
    assert t.count(a) == 1, name
    open(f"{d}/{name}/mdlint.py", "w").write(t.replace(a, b))
PY3
  ( cd "$tmp/md-crash" && mdlint_selftest ./mdlint.py ) >/dev/null 2>&1
  bad=$?
  ( cd "$tmp/md-ok" && mdlint_selftest ./mdlint.py ) >/dev/null 2>&1
  plant_rejected $bad $? "mdlint selftest step, mdlint crashed"
  # mdlint's selftest says its failures print as PLANT FAIL, since that is
  # what gate 7 reads; a broken exemption and a dirty control must too.
  ( cd "$tmp/md-exempt" && python3 ./mdlint.py --selftest 2>&1 ) | grep -q '^PLANT FAIL'
  plant_found $? "mdlint selftest, a broken exemption printed as PLANT FAIL"
  ( cd "$tmp/md-control" && python3 ./mdlint.py --selftest 2>&1 ) | grep -q '^PLANT FAIL'
  plant_found $? "mdlint selftest, a dirty control printed as PLANT FAIL"

  printf '\n'
  [ "$plant_fail" -eq 0 ] || { echo "selftest: a gate could not be shown to fail. Do not trust a clean run."; return 1; }
  echo "selftest: all $plant_n planted positives fired."
  echo
  echo "== gate 7 plants its own positives, one per rule =="
  # exit 1 here means findings in the tree, which run_all reports properly.
  # Only a plant failure is fatal to the selftest itself.
  if ! mdlint_selftest scripts/mdlint.py; then
    echo "selftest: an mdlint rule could not be shown to fire."
    return 1
  fi
  echo "mdlint: every rule fired on its plant."
  echo
  echo "Now the real run."
  run_all
}

case "${1:-}" in
  --selftest) run_selftest ;;
  '')         run_all ;;
  *)          echo "usage: scripts/gates.sh [--selftest]" >&2; exit 2 ;;
esac
