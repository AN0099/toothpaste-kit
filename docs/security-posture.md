# Security posture

What this project has, what it does not, and how each claim was checked.

**Read the evidence column, not the status column.** A posture document whose
rows say "yes" with nothing behind them is the same unverifiable clean result
this project's own conventions reject. Every row below either names a file that
exists or says plainly that the thing is absent.

## 1. How to re-check this document

```sh
./scripts/gates.sh --selftest
```

covers the mechanical repository rules. Everything else in the tables below is a
file's existence or a host setting, and the Evidence column names which.

**What nothing here checks:** whether a document's content is adequate, only
that it exists. A `SECURITY.md` that says nothing useful passes an existence
check. Judgment of adequacy is a reader's, and the point of naming the file is
that a reader can go and form one.

## 2. Documentation and process

| Control | State | Evidence |
|---|---|---|
| 2.1 Licence, OSI approved | Present | `LICENSE`, Apache 2.0 from release 0.5.0; releases 0.1.0 to 0.4.0 stay MIT. `CITATION.cff` and `README.md` name the individual holder |
| 2.2 Security policy | Present | `SECURITY.md`. Defines a vulnerability for a repository that ships no service, names private GitHub reporting as primary with an email fallback, and commits to an initial response within seven days |
| 2.3 Code of conduct | Present | `CODE_OF_CONDUCT.md`, with a real reporting address. States plainly that there is one maintainer and no independent escalation body, and asks a reporter to name an acceptable third party if the report concerns the maintainer |
| 2.4 Contribution guide | Present | `CONTRIBUTING.md`, which names the script that enforces its own mechanical rules |
| 2.5 Governance, decision process, roles | Present | `GOVERNANCE.md`. One maintainer, bus factor one stated as a known risk, merges and tags and pushes not delegated |
| 2.6 Citation metadata | Present, validated | `CITATION.cff`, with `version` and `date-released` set in each release's tagged tree by `docs/releasing.md` step 3. `scripts/schemas.sh` validates it against the Citation File Format 1.2.0 schema, pinned by digest in the verification image, on every pull request (`.github/workflows/containers.yml`) |
| 2.7 Issue templates | Present | Four files under `.github/ISSUE_TEMPLATE/` |
| 2.8 Project state, current | Present | `docs/project-state.md`, which carries its own last-updated date so a reader can judge staleness |
| 2.9 Security Insights file | Present, validated against the schema | `security-insights.yml` at the repository root, following OpenSSF Security Insights schema version 2.2.0. Every value is taken from a file in this tree or is a link to a file in it, except the header dates and schema version, which describe the file, and `bug-bounty-available: false`, which the maintainer states; an optional field with nothing behind it is left out. `scripts/schemas.sh` validates it against the published 2.2.0 schema (CUE, pinned by digest in the verification image) on every pull request, closed, so an undefined field fails. That checks structure and patterns, not that a value is true |

## 3. Build, release and provenance

| Control | State | Evidence |
|---|---|---|
| 3.1 Versioning scheme | Defined, applied and checked at the forge | `docs/releasing.md`: repo-wide semver, annotated tags. First application is `v0.1.0`, 2026-09-19. `.github/workflows/tags.yml` runs `scripts/check-branch-name --tag-new` on every newly created tag: the full `v1.2.3` shape with no leading zeros (Semantic Versioning 2.0.0 item 2), and greater than every other `v` tag. It runs after the tag exists, so it reports rather than refuses: a failing or moved tag fails the run, and it never deletes a tag, so no run or re-run can remove a release; the maintainer removes a refused tag (`docs/releasing.md`). `.github/rulesets/release-tags.json` refuses moving or deleting a `v` tag, binding once applied (row 4.11). Not checked: a tag on a commit older than the workflow, or on one that changes the workflow or the script, runs that commit's version or none; more than three tags in one push create no event; two tags pushed together each see the other, so the lower fails. A patch on an older line, `v0.4.1` once `v0.5.0` exists, fails (`docs/releasing.md`) |
| 3.2 Tagged release | Present | `v0.1.0`, tag object `af16f7f`, annotated and signed, pointing at merge commit `91959631`. It points at the release merge rather than at the tip of `main`, because the `actions/checkout` bump in row 3.7 landed afterwards and row 3.7 would otherwise be false inside its own release |
| 3.2a The tagged tree differs from `main`, deliberately | Known and bounded | Three files diverge and each divergence is a correction made after the tag: `CHANGELOG.md` and `CITATION.cff` carry `2026-09-18` in the tag and `2026-09-19` on `main`, the real release date, having been written the day before a release that slipped; and the tag's `CHANGELOG.md` `Known` section describes a `README.md` sentence ending mid-clause that commit `56609d8` had already fixed, verified by searching the tagged tree and finding zero hits with a control proving the search works. The tag was not moved, because rewriting a published tag to correct a date is a worse trade than recording the difference. Named here rather than left for a reader to discover |
| 3.2b The DOI's date matches neither document | Measured, not predicted | This row previously predicted the DOI would inherit `2026-09-18` from the tagged `CITATION.cff`. **That prediction was wrong and is corrected here rather than removed.** Zenodo records `publication_date: 2026-09-20`, which is neither the date in the tag nor the date on `main`. The record was created at `2026-09-19T22:16:18Z`, so the most likely cause is that Zenodo stamps in its own timezone rather than UTC, which puts it past midnight. **Not confirmed**, since one observation cannot distinguish that from any other rule Zenodo applies, and the next release is the trial that would settle it. The practical consequence is that `date-released` in this repository does not drive the DOI's date at all, so keeping the two in agreement is a matter of this project's own consistency and not of controlling the citation record |
| 3.3 Release notes | Present | `CHANGELOG.md` at repository level, plus one per skill. `docs/releasing.md` "Where releases stand" lists each release |
| 3.4 Signed releases | Present, and signed by two parties | SSH commit and tag signing, with a signing key held separately from the authentication key. `commit.gpgsign` and `tag.gpgsign` are both true. The default branch ruleset carries `required_signatures`, so an unsigned commit is rejected at the remote rather than merely discouraged; twelve commits were rejected on the first push attempt for exactly this reason. The `v0.1.0` tag verifies locally as a good ED25519 signature and the API reports `verified=true, reason=valid`. **Every authored commit in the 0.1.0 set verifies locally. The merge commit does not, and this row previously claimed otherwise.** `91959631` was produced by merging through the web interface, so it carries GitHub's signature rather than the maintainer's: `git log --format=%G?` reports `E`, cannot check, because that key is not in the local allowed signers file, while the API reports `verified=true`. Both statements are correct and they are about different signers. `E` here means an unknown signer and not a bad signature, which is the same distinction `docs/releasing.md` step 5 draws for tags. The trust anchor for that one commit is the forge, not the maintainer |
| 3.5 Reproducible build | Not applicable | The kit ships documents and the scripts in `scripts/`, all shell or Python, with their test fixtures and data. There is no build |
| 3.6 Dependency declaration | Present, and small by nature | `.github/dependabot.yml`, github-actions only. The repository's only package manifests are `containers/verify/requirements.txt` and `build-requirements.txt`, each version pinned with its sha256 for pip's `--require-hashes`, and both Containerfiles pin their `python` base image by digest; Dependabot tracks none of these, so they change only by hand |
| 3.7 Actions pinned by digest | Present | Every workflow that checks out the tree pins `actions/checkout` by the full commit SHA of its v7.0.1 tag, `3d3c42e5aac5ba805825da76410c181273ba90b1`, read from the upstream repository, with the version as a comment that Dependabot updates with the SHA. `scorecard.yml` pins `ossf/scorecard-action` and `github/codeql-action/upload-sarif` the same way, and `compliance.yml` pins `actions/setup-python` by the commit of its v7.1.0 tag, `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`. Gate 19 fails any action not pinned by a full commit SHA, and `KNOWN_TAG_PINS` in `scripts/sbom.py` is empty. **`v0.1.0` shipped with `actions/checkout@v4`** and releases up to this change with `@v7`, both tags The one exception to section 7's rule against a third party action is `scorecard.yml`, which runs `ossf/scorecard-action` v2.6.0 and `github/codeql-action/upload-sarif` v4.39.4, each pinned by the commit SHA of its tag, because the OpenSSF score it publishes has no first party equivalent. |

### The action pin check

`scripts/sbom.py` reads every workflow in `.github/workflows/` and fails on
any action not pinned by a full commit SHA, or a `docker://` action not pinned
by a sha256 digest, standard library only and fetching nothing. Gate 19 runs
it on the tree, so such a pin fails CI. `KNOWN_TAG_PINS` in the script is
where a recorded exception would go, and it is empty since row 3.7 closed, so
the gate fails any tag pin. Licence and copyright coverage is checked by
`scripts/compliance.sh`, which runs REUSE.

## 4. Automated checks

| Control | State | Evidence |
|---|---|---|
| 4.1 Mechanical gates in CI | Present | `.github/workflows/gates.yml`, calling `scripts/gates.sh`. The gates it runs are the ones its `run_all` function calls, and its header comment states what each covers |
| 4.2 Those gates proved able to fail | Yes | `scripts/gates.sh --selftest` runs gates against planted positives, or runs a gate tool's own planted selftest, before the real run; the comment above `run_selftest` names which gates take which. The `gates` check runs that command on every pull request and push to `main`, so the latest run on `main` is the record of the result. This row held a dated count until 0.7.0, and the count went stale as the gates grew from seven to more than twenty, before 0.7.0 cut them to eighteen |
| 4.3 Commit hygiene check | Present | `.github/workflows/commit-attribution.yml` rejects AI attribution trailers. `.github/workflows/dco.yml` fails a pull request containing a commit with no `Signed-off-by:` line for its author; bot accounts are exempt |
| 4.4 Least-privilege workflow tokens | Present | Every workflow declares its own `permissions`: read-only, plus the writes a job needs, which are `pages.yml` deploying the site (`pages: write`, `id-token: write`) and `scorecard.yml`, read-all at the workflow level, uploading and publishing its results (`security-events: write`, `id-token: write`). `commit-attribution.yml` declared none until 2026-09-18, when CodeQL's `actions/missing-workflow-permissions` found it. The gap had been recorded in this table before the scanner found it, and the record alone did not close it |
| 4.5 Static analysis | Present for Python and Actions, absent for shell | CodeQL default setup, languages `python` and `actions`, threat model remote and local. First analysis 2026-09-18. The shell scripts in `scripts/` are unanalysed, which is the remaining gap in this row |
| 4.6 Checks actually binding | **Measured twice on 2026-09-19 and again on 2026-10-30. The answer was no, and is now yes** | A workflow gates nothing until it is a required status check in the ruleset on the default branch. The first measurement found no `required_status_checks` rule, so `gates`, `markdownlint` and `check` ran on every push and bound nothing. The ruleset was changed twenty minutes after the commit carrying that finding merged, which is the only order available: a check cannot be required before it exists and has reported. Read back from the rulesets API after the change, rather than inferred from the request succeeding: ruleset `23662331` then carried `required_status_checks` binding five contexts, `gates`, `markdownlint`, `check`, `Analyze (python)` and `Analyze (actions)`, with `strict_required_status_checks_policy` false. Read again from the same API on 2026-10-30, it binds seven: `gates`, `markdownlint`, `Analyze (python)`, `Analyze (actions)`, `dco`, `pr-body` and `commit-attribution`, with the policy still false. **None is named `check`.** The `commit-attribution`, `dco` and `pr-body` workflows each had a job `check` with no `name`, until pull request #72 named each job after its workflow so that each could be bound on its own. Read again on 2026-11-17, it binds six: `compliance` added, `markdownlint` and `pr-body` dropped. The `containers.yml` builds, one per architecture, join before 0.7.0: eight. A job outside the bound list, `branch-name` among them, reports and blocks nothing. The `CodeQL` status is deliberately not among the bound contexts, because the `code_scanning` rule in the same ruleset already produces it and one rule waiting on another rule's output is a deadlock waiting for a rename. The bound names are **job** names rather than workflow names. This row stood unverified from the day it was written until a badge questionnaire forced the question, which is the argument for stating a check's coverage rather than its result |
| 4.7 Second party check on the markdown gate | **Removed before 0.7.0**, after catching two defects | `markdownlint-cli2` runs the real tool against the same rule IDs as `scripts/mdlint.py`. On its first run, 2026-09-18, it found `MD034` at `CODE_OF_CONDUCT.md` line 52 where `mdlint.py` reported the file clean: our rule fired on a whitespace delimited bare URL and not on one inside parentheses, and its only planted positive used the delimited shape, so the selftest proved the rule could fire rather than that it covered its field. Both are fixed, and MD034 now carries two differently shaped plants. The second defect is in the row below. The job was removed before 0.7.0: it fetched `markdownlint-cli2` at a version never checked against markdownlint 0.41.1, and `scripts/mdlint.py` is now the one Markdown linter, with nothing outside it checking its results |
| 4.8 The second party check on `skills/` | **Never ran, from the day it was added until 2026-09-18; removed before 0.7.0 with row 4.7's job** | The job's second step passed `--config .markdownlint-cli2-skills.jsonc`, a filename `markdownlint-cli2` 0.14.0 refuses, so the step failed before reading any markdown. Correcting the name was not sufficient, because `--config` carries rules and not globs: the file's own `skills/**/*.md` was discarded and the root options file's `!skills/**` then excluded every file the step existed to check. Both were invisible because the step above it was failing on the bare URL in the row above. Now a directory-level options file run with `skills/` as the working directory, verified at the desk on the pinned version: 28 files linted, a planted bare URL reported, and a second top level heading correctly not reported |
| 4.9 Code scanning alerts triaged with a recorded reason | Present | First CodeQL analysis, 2026-09-18, returned three alerts on the default branch. `actions/missing-workflow-permissions` was fixed. Two `py/path-injection` alerts in `scripts/reflow-md.py`, on the two `open()` calls in its `main()` function, were dismissed as false positives: the flagged flow is an argparse positional reaching `open()`, so the path is operator input rather than untrusted data, and no containment check exists that would not also break the intended use |
| 4.11 Branch and tag names refused at the forge | Defined in the repository, binding once applied | `.github/rulesets/branch-names.json` and `tag-names.json` refuse to create a branch outside the allowed prefixes in `scripts/check-branch-name`, or a tag not starting `v`; case, characters and length are left to the hook and the job. The Dependabot app (app id 29110) bypasses the branch ruleset for any name. They bind only once the maintainer applies them to the repository, a setting outside the tree. Before the forge, `.githooks/pre-push` runs the same script, and after it the `branch-name` job in `gates.yml` reports a bad name; it blocks a merge only once it is a required status check, and row 4.6 records that it is not one. Gate 13 fails if the ruleset's prefix list drifts from the script's. For tags, `.github/workflows/tags.yml` also runs the full rule after the push and fails the run on a tag that fails, and `release-tags.json` refuses moving or deleting a `v` tag, binding once applied (row 3.1) |
| 4.10 Alerts outstanding on the release branch | **Nine dismissed with a recorded reason, one fixed by the commit carrying this row** | Ten high security severity alerts in `scripts/mdlint.py`, from the first analysis to run against the release commits. The three `py/path-injection` alerts were dismissed as false positives on 2026-09-18, on the same reasoning as the `reflow-md.py` pair: `sys.argv` paths reach `os.walk` and `open`, so the path is operator input rather than untrusted data. Of the seven `py/polynomial-redos`, six were dismissed as `won't fix` on 2026-09-19 and the seventh is fixed by this commit. The reason string is deliberate and is not interchangeable with the one above: these six are real quadratic patterns rather than false positives. Four of them were independently reproduced on a second host at 15x to 16x scaling when the input quadruples, against a known-quadratic control at 11x and a known-linear control at 2.8x, on inputs no more exotic than a long run of `[` characters. What bounds them is `MAX_LINE`, a 2000 character limit whose guard precedes every affected call site and which reports `MDLINT001` rather than skipping a long line silently. **That bound is per line and not per file.** A worst case line costs roughly 29 ms, and nothing limits how many such lines one contributed file may hold, so the residual is a required check made slow by hostile input rather than one that hangs. Recorded here because the dismissals do not state it and a reader checking them would otherwise have to derive it |

## 5. What the README's badges claim

A badge is an assertion with a click-through. It says a thing exists and lets a
reader verify it in one action. **A badge may point at evidence and never
substitute for it**, so every badge in `README.md` has a row in this document
that says more than the badge does.

| Badge | What it asserts | What it does not |
|---|---|---|
| 5.1 `gates` workflow status | The workflow ran on the default branch and its result | Whether it is a required check, which is the row above |
| 5.2 Licence | The licence is Apache 2.0 | Anything about the copyright holder, which `CITATION.cff` names, or about releases before 0.5.0, which are MIT |
| 5.3 Concept DOI | A Zenodo record exists for this project and resolves to its newest version, `10.5281/zenodo.22850481` | That the archived snapshot matches any particular commit, and that its recorded date matches this repository's. Rows 3.2a and 3.2b say where they differ and why |
| 5.4 Latest tagged release | The newest tag with a published GitHub release | Whether that release is the tip of the default branch. It is not, deliberately, per row 3.2 |
| 5.5 Software Heritage archive | That an archived snapshot of this origin exists | Which commit was archived, and when. The badge tracks the origin rather than any tag, so it can be green while the archived snapshot predates the newest release |
| 5.6 OpenSSF Best Practices | That the questionnaire has been answered and what level those answers reach | That the answers were checked by anyone other than this project. The questionnaire is self assessed, and the rows in section 3 of this document are where a reader can disagree with it |
| 5.7 REUSE status | That the REUSE service found a copyright and a licence declared for every file when it last checked this repository | That the current tree still passes, which `.github/workflows/compliance.yml` checks with `reuse lint` on every pull request and every push to `main`, or anything about who holds the copyright, which `CITATION.cff` names |
| 5.8 OpenSSF Scorecard | The score Scorecard last published for the default branch, from `.github/workflows/scorecard.yml` | That the checks behind it are the ones a reader cares about, or that a low check is a defect: Code-Review, for one, scores a single-maintainer project low by design (row 6.2). The per-check results are in the linked viewer and in code scanning |

Alt text on a status badge names the indicator rather than its value, because
the image is served by a third party and changes while the text in the
repository does not. A badge reading "passing" in alt text would report a clean
result to a reader who cannot see the image, on every future failure.

**The Software Heritage badge carries its origin percent encoded**, in both the
image URL and the link. The plain form nests one URL inside another, which
`scripts/mdlint.py` reports as `MD034` twice on that line. Both forms were
checked and resolve to the same badge and the same browse page. This is
written down because an encoded URL reads as a mistake, and the obvious
correction reintroduces the finding. The rule over firing on a URL nested in a
link destination is a defect in `mdlint.py` and is not fixed here.

**Badges not shown:**

- **A coverage badge.** The test suite is `scripts/gates.sh --selftest`, per
  `tests/README.md`. It shows each gate able to fire rather than measuring the
  lines it reaches, so there is no coverage figure for a badge to report.
- **A maintenance or activity badge.** `GOVERNANCE.md` states one maintainer
  and a bus factor of one, which is the same fact without the implication that
  a project's health is a colour.

## 6. Access control

| Control | State | Evidence |
|---|---|---|
| 6.1 Branch protection on the default branch | Present, as a ruleset | Not verifiable from the tree, and verifiable from the API, which is the distinction this row previously missed. Measured 2026-09-19: ruleset `23662331`, named `Default`, active, targeting `~DEFAULT_BRANCH`, carrying six rules: `deletion`, `non_fast_forward`, `code_scanning`, `code_quality`, `required_signatures` and `required_status_checks`. Branch deletion and force push are both blocked and `bypass_actors` is empty. **A direct push to the default branch cannot succeed at all**, established by attempting one: the `code_scanning` rule requires CodeQL results for the commit being pushed, and CodeQL cannot produce results for a commit the remote has refused to accept. Every change therefore arrives through a pull request, although no `pull_request` rule is present to say so, which is why nobody had written this down. It is a ruleset rather than a classic branch protection object, so a reader looking at the protection endpoint alone will find nothing and conclude wrongly |
| 6.2 Required review before merge | Not applicable as written | One maintainer. `GOVERNANCE.md` states why a self-merge ban would stop work rather than add review |
| 6.3 Signed commits required | Required | `required_signatures` in the ruleset named in 6.1, which is also what row 3.4 has said all along. **This row previously read "Not configured" and contradicted 3.4 inside this same document.** Corrected 2026-09-19. It cannot be set from the tree, which is why it was missed twice |
| 6.4 Two-factor authentication on the account | **Not verifiable from the tree** | Account setting |
| 6.5 Least-privilege collaborator access | Not applicable | No collaborators |

## 7. Where a dependency is allowed to come from

There are two zones, and the same package can be correct in one and wrong in
the other. Keywords below are BCP 14, per `docs/document-layers.md`.

**The local core** is everything a contributor executes at their own desk:
`scripts/`, `hooks/`, `skills/`.

- Code in the local core MUST be this project's own, already present on a plain
  system, or an implementation of a published standard.
- A local core dependency MUST NOT be fetched from a package registry at run
  time.
- W3C, IETF, ANSI and ISO are the standards bodies this project borrows from.
  Others MAY be used.

**The runner** is CI.

- A pinned package MAY be invoked in a workflow step.
- A third party action MUST NOT be used. An action runs inside the workflow with
  the workflow's token; a package invoked in a step does not. The one recorded
  exception is `scorecard.yml`, row 3.7.
- A version pinned in a workflow MUST be exact.

The test for the local core is not whether a package is popular. It is whether
the thing being trusted is a specification anyone can read. A runner is a
throwaway container that already fetches and executes third party code before
any of this repository's code runs, so a pinned package there does not widen a
surface that was already open.

| Zone | Example | Allowed | Why |
|---|---|---|---|
| 7.1 Local core | `scripts/mdlint.py` | Yes, it is this project's code | Standard library only, nothing installed |
| 7.2 Local core | `markdownlint-cli2` at the desk | No | Fetches from a registry at run time, and adds an npm package manifest to a repository that ships none |
| 7.3 Local core | WCAG technique IDs, RFC keyword usage | Yes | Published standards, readable at the source |
| 7.4 Runner | `reuse` and its dependencies pinned by hash in a workflow step | Yes | Disposable container, no token, exact version and hash |
| 7.5 Runner | A third party marketplace action | No | Runs with the workflow's token |
| 7.6 Runner | `actions/checkout`, `actions/setup-python` | Yes, with the pins recorded in row 3.7 | First party; checkout is unavoidable, and setup-python gives `compliance.yml` the Python the image's hashes are resolved for |

**Scope.** These rules govern this repository. Material held at higher
sensitivity is governed elsewhere by a stricter rule that is not published
here, and this document does not describe it.

## 8. Criterion IDs

The two targets' published criteria, mapped onto this document. Each table is keyed
by criterion so that one with no evidence shows as a row saying so; a column on the
tables above could not show it. A script compared both tables' IDs with the published
lists on 2026-11-09, and nothing in CI repeats that; the script is not in this tree.
States are this project's own reading, checked by nobody outside it.

### OpenSSF Project Security Baseline

Target: **Level 2**, from release v2026.08.28 of `ossf/security-baseline`, commit
`a26a7963f6fd098c1e82829322ec9e1196a4f294`. Level 3 is out of reach as governed:
OSPS-QA-07.01 requires a non-author human's approval before a commit reaches the
primary branch, and `GOVERNANCE.md` states one maintainer. The table holds every
requirement that applies at Level 1 or Level 2: 24 at Level 1 and 19 added at Level 2.
OSPS-BR-07.01 and OSPS-VM-02.01 list Level 1 only upstream and are kept as standing at Level 2.
OSPS-BR-01.02, retired upstream, is left out. Settings were read from the API on
2026-11-08. The questionnaire's own Baseline series on bestpractices.dev is unanswered,
so its Baseline figure stays 0 percent.

| Requirement | Level | State | Evidence |
|---|---|---|---|
| OSPS-AC-01.01 | 1 | Not verifiable from the tree | Row 6.4, an account setting |
| OSPS-AC-02.01 | 1 | Not applicable today | Row 6.5, no collaborators. What the forge gives a new collaborator by default was not checked |
| OSPS-AC-03.01 | 1 | Met, by reading | Row 6.1, from one refused push of a commit with no CodeQL results. A push of a commit already holding passing checks was not tried, and the ruleset has no `pull_request` rule |
| OSPS-AC-03.02 | 1 | Met | Row 6.1: the ruleset carries a `deletion` rule, read from the API |
| OSPS-AC-04.01 | 2 | Met | Row 4.4; the repository's default workflow permission reads `read`, from the API |
| OSPS-BR-01.01 | 1 | Met, by reading | Workflows pass event fields through `env:`, never into a `run:` line; `scripts/check-branch-name` checks the head ref in `gates.yml` |
| OSPS-BR-01.03 | 1 | Met, by reading | No workflow runs on `pull_request_target` |
| OSPS-BR-02.01 | 2 | Met | Row 3.1 |
| OSPS-BR-03.01 | 1 | Met | Every channel `security-insights.yml` lists is `https` |
| OSPS-BR-03.02 | 1 | Met | Git and releases over GitHub's TLS and SSH; row 3.4 for signatures |
| OSPS-BR-04.01 | 2 | Met | Row 3.3 |
| OSPS-BR-05.01 | 2 | Met | `pip --require-hashes` in `containers/verify/` and, from the same files, in `compliance.yml`; actions pinned by digest, row 3.7 |
| OSPS-BR-06.01 | 2 | Met | Row 3.4: the release is a signed tag and carries no separate assets |
| OSPS-BR-07.01 | 1 | Met | Secret scanning and push protection read enabled from the API |
| OSPS-DO-01.01 | 1 | Met | `docs/quickstart.md`, `docs/installing.md` |
| OSPS-DO-02.01 | 1 | Met | Row 2.7, `CONTRIBUTING.md` |
| OSPS-DO-06.01 | 2 | Met, by reading | `containers/verify/README.md` and section 7. `scorecard.yml`'s two actions are section 7's one recorded exception, row 3.7 |
| OSPS-DO-07.01 | 2 | Not applicable | Row 3.5, there is no build; `docs/installing.md` covers setup |
| OSPS-GV-01.01 | 2 | Met | Row 2.5, one maintainer |
| OSPS-GV-01.02 | 2 | Met | Row 2.5 |
| OSPS-GV-02.01 | 1 | Met | Issues and discussions read enabled from the API |
| OSPS-GV-03.01 | 1 | Met | Row 2.4 |
| OSPS-GV-03.02 | 2 | Met | Row 2.4 |
| OSPS-LE-01.01 | 2 | Met | Rows 4.3 and 4.6: `dco` is a required check; bot accounts are exempt |
| OSPS-LE-02.01 | 1 | Met | Row 2.1 |
| OSPS-LE-02.02 | 1 | Met | Row 2.1 |
| OSPS-LE-03.01 | 1 | Met | Row 2.1, `LICENSES/` |
| OSPS-LE-03.02 | 1 | Met | Row 2.1: a release is the source tree |
| OSPS-QA-01.01 | 1 | Met | The repository is public at a static URL |
| OSPS-QA-01.02 | 1 | Met | The public git history |
| OSPS-QA-02.01 | 1 | Met, by reading | `containers/verify/requirements.txt` for the image's Python tools; `.github/dependabot.yml` tracks the actions only. `compliance.yml` installs `reuse` from that same file |
| OSPS-QA-03.01 | 2 | Met, by reading | Row 4.6 for the required contexts, eight as read from the API. A job outside them can fail and block nothing; merging past it is read as the manual bypass the text allows |
| OSPS-QA-04.01 | 1 | Not applicable | One repository |
| OSPS-QA-05.01 | 1 | Met | All 279 tracked files at `2398909` read as text or JSON by `file --mime-type`, which reads a planted binary as binary |
| OSPS-QA-05.02 | 1 | Met | As OSPS-QA-05.01 |
| OSPS-QA-06.01 | 2 | Met | Rows 4.1 and 4.6 |
| OSPS-SA-01.01 | 2 | **Not met** | `docs/control-layers.md`, a working draft, and `orchestration/` describe actors; nothing demonstrates all actions and actors |
| OSPS-SA-02.01 | 2 | **Not met** | `docs/interface-contract.md` covers three surfaces, states it is not normative and describes nothing in `scripts/` |
| OSPS-SA-03.01 | 2 | **Not met** | The tree records no assessment of the most likely and impactful problems. `security-insights.yml` lists this document under `security.assessments.self`; a table of controls is not that assessment |
| OSPS-VM-01.01 | 2 | Met | Row 2.2, seven days |
| OSPS-VM-02.01 | 1 | Met | Row 2.2 |
| OSPS-VM-03.01 | 2 | Met | Row 2.2; private reporting reads enabled from the API |
| OSPS-VM-04.01 | 2 | Met as a commitment | `SECURITY.md`: an accepted report goes into the affected `CHANGELOG.md`. None has yet; `skills/redaction-gate/CHANGELOG.md` records the v3 fix `SECURITY.md` names as its worked example |

**OSPS-SA-01.01, OSPS-SA-02.01 and OSPS-SA-03.01 are why the target is not reached.**
OSPS-AC-01.01 is a Level 1 requirement whose state the tree cannot show, so Level 1 is
not shown met either.

### OpenSSF Best Practices Badge

Project 14726, passing level, the 67 criteria of `criteria/criteria.yml` at
`coreinfrastructure/best-practices-badge` commit `868e1677339a3fdb48851b0c2ae8862c553115eb`.
The questionnaire, last updated 2026-09-20 and read 2026-11-08, answers 46 Met,
16 N/A and 5 Unmet. Those answers are the maintainer's own, per row 5.6.
They describe the tree of that date and predate 0.5.0: `floss_license` still answers MIT,
where row 2.1 says Apache 2.0.
The table names the row holding each criterion's evidence, in whole or in part, and `No row` means the
questionnaire's justification is the only record.

| Posture row | Criteria |
|---|---|
| 2.1 | `floss_license`, `floss_license_osi`, `license_location` |
| 2.2 | `vulnerability_report_process`, `vulnerability_report_private`, `vulnerability_report_response` |
| 2.4 | `contribution`, `contribution_requirements` |
| 2.7 | `report_process`, `report_tracker` |
| 2.8 | `maintained` |
| 3.1 | `version_unique`, `version_semver`, `version_tags` |
| 3.3 | `release_notes`, `release_notes_vulns` |
| 3.5 | `build`, `build_common_tools`, `build_floss_tools` |
| 4.1 | `test`, `test_invocation`, `test_continuous_integration`, `warnings`, `warnings_fixed`, `warnings_strict` |
| 4.2 | `tests_are_added` |
| 4.5 | `static_analysis`, `static_analysis_common_vulnerabilities`, `static_analysis_often` |
| 4.9 | `static_analysis_fixed` |
| 4.10 | `vulnerabilities_fixed_60_days` |
| 6.1 | `repo_interim` |
| No row | `report_responses`, `enhancement_responses`, `report_archive`, `delivery_mitm`, `delivery_unsigned`, `description_good`, `interact`, `documentation_basics`, `documentation_interface`, `sites_https`, `discussion`, `english`, `repo_public`, `repo_track`, `repo_distributed`, `test_most`, `test_policy`, `tests_documented_added`, `know_secure_design`, `know_common_errors`, `crypto_published`, `crypto_call`, `crypto_floss`, `crypto_keylength`, `crypto_working`, `crypto_weaknesses`, `crypto_pfs`, `crypto_password_storage`, `crypto_random`, `vulnerabilities_critical_fixed`, `no_leaked_credentials`, `dynamic_analysis`, `dynamic_analysis_unsafe`, `dynamic_analysis_enable_assertions`, `dynamic_analysis_fixed` |

Unmet: `know_secure_design` and `know_common_errors`, both required, are the two criteria
short of passing, recorded in [project state](project-state.md) as TK-071; `test_most`,
`dynamic_analysis` and `dynamic_analysis_enable_assertions` are suggested only.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
