# Versioning and releases

**One version for the whole kit, semantic versioning, cut as
an annotated git tag.** This unblocks three things that were all waiting on the
same absence: an OpenSSF Best Practices Badge, which requires unique version
numbering and per-release notes; a Zenodo DOI, which needs a tagged release; and
a vulnerability report, which needs a version to be reported against.

## The scheme

`MAJOR.MINOR.PATCH`, applied to the repository as a whole.

- **MAJOR**: a breaking change to something another project can depend on. The
  orchestration message schema, a skill's frontmatter `name`, or the removal of
  a skill.
- **MINOR**: a new skill, a new orchestration field that is optional, a new
  gate, or any addition that leaves existing usage working.
- **PATCH**: corrections, wording, and fixes that change no interface.

**Skills keep their own `CHANGELOG.md`.** Those stay the place design reasoning
lives, and they are the detail behind a release rather than a competing version
number. A skill does not carry its own version string. The reason is that skills
here reference each other by name and are loaded as a set, so a reader needs to
know which set they have, not a list of independent numbers.

**Pre-1.0 means the interfaces still move.** While MAJOR is 0, a MINOR bump may
break something, which is what 0.x is for. `README.md` says alpha and that
stays true until the schema stops changing.

## Skill revisions

**A skill's revision is a label in its own `CHANGELOG.md`, and nowhere else.**
Each entry there is headed `## vN`, optionally followed by a short title in
parentheses: an integer, one per entry, unique in the file, newest first. The
label is not in the frontmatter, not in the skill's name and not a second
version number. It says the skill changed, and nothing about compatibility; the
kit version and the BREAKING label below carry that. The reasoning above holds:
a reader needs to know which set they have, and the revision only lets the
release notes say which members of the set moved.

**Each release section names the skills whose revision moved**, as
`name vA to vB`, with BREAKING where it applies. That list is how a reader
answers "which revision of this skill shipped in that release" without opening
every skill.

## A skill's interface

A skill's interface is whatever a person, another skill or an adopter's
`CLAUDE.md` can rely on without reading the procedure:

1. **Identity.** The frontmatter `name`, the directory path, and the skill
   existing at all.
2. **Selection.** When the skill fires: the trigger conditions in its
   `description`, and `disable-model-invocation`, which decides who may
   invoke it.
3. **Files.** Every path, filename and format the skill reads or writes,
   including where it looks for its configuration.
4. **Vocabulary.** Codes, commands and question formats a person types or
   reads.
5. **Cross-references.** Skill names and section names that other skills
   point at, such as `# Scope Pointer`.
6. **Stated guarantees.** What the skill promises to do or not to do.

**A breaking change removes, renames, narrows or reverses any of the six.** A
narrowed `description` and a flipped `disable-model-invocation` both count,
since either one stops the skill firing for someone who relied on it.
Weakening a guarantee is breaking; restoring one that was lost is a fix.
Adding to the interface, rewording, reordering the procedure, new examples, and
a different model output that keeps every stated guarantee are not breaking.

**Pre-1.0, a break may ship in a MINOR release, labeled.** The entry in the
skill's `CHANGELOG.md` and the line in the release section both carry
**BREAKING** and a one-line migration: what to do instead.

## Deprecation

Before a breaking change to anything a published release shipped:

- **Announce it in a release.** A `Deprecated` entry in the release section and
  in the skill's `CHANGELOG.md`, and a notice in `SKILL.md` beside the affected
  element and above the procedure, naming the replacement and the earliest
  release that may remove the old form. The notice goes in `SKILL.md` because
  that is what an agent reads; a changelog alone is never seen at the moment it
  matters.
- **Keep the old form working through the next release.** It may be removed no
  earlier than the second release after the one that announced it: announced in
  A, still working in B, removable in C. Releases count, not review dates, since
  a review may defer.
- **Never give a retired element a new meaning in the release that retires
  it.** Retire it first, and reassign it no earlier than a later release. A
  reader acting on an old name or code with a new meaning does the wrong thing
  without any sign of it.
- **A safety or data-loss fix may skip the window**, with the reason recorded
  in both changelogs. Anything never released needs no window.

**An experimental skill is exempt from the window while the kit is alpha.**
It says so in the first line of its `SKILL.md` body, and the entry that
introduces it or marks it says so in its `CHANGELOG.md`. Removing the mark is a
change to the skill and gets its own revision. The exemption ends when
`README.md` stops saying alpha.

## What a release is

A tag, release notes, and nothing else. There is no build artifact, no package
and no installer, because the kit is documents and the scripts in `scripts/`. `scripts/link-skills.sh`
is how it gets used, and it reads the tree it sits in.

## Cadence

**A release review every two weeks, on a Tuesday, and a release only when the
review admits one.** Counted from 0.3.0 on Tuesday 2026-09-29, so a review
falls on every second Tuesday from that date.

- **The Friday before is the cutoff.** No new scope enters the release. The
  release notes, citation fields and redaction result are assembled, and the
  maintainer decides to go to Monday's review, defer, split the scope, or
  abandon it. That decision comes before the release's pull request is opened,
  because opening it says the release is going. Between the cutoff and the tag,
  branches and pull requests may proceed; nothing merges into `main` except the
  release itself. The weekend is buffer, never planned work.
- **Monday is the final review** of the exact commit that will be tagged.
- **Tuesday, late morning, is the release**: tag, GitHub release, Zenodo.
  Wednesday to Friday are for watching it and correcting it.
- **Nothing for the next release merges into `main` until the watch ends**
  on Friday. Until then `main` holds only the release and its corrections, so
  a PATCH correcting it can be cut from `main` as it stands. Work for the next
  release waits on its own branch. Merged earlier, it would ride along in any
  patch, or the patch would have to start from the tag instead.
- **At the cutoff, the release moves into a patch file.** Once the release
  edits are staged and have passed the gates and the redaction pass, save them
  with `git diff --cached --binary > release-X.Y.Z.patch`. Apply the patch in
  a scratch worktree at the same base, check that `git write-tree` there gives
  the same tree as the staged index, and record the patch's sha256. The
  working checkout is then free for the next release's work. On review day the
  patch goes back onto `release/X.Y.Z` with `git apply --index`, before the
  release commit.
- **The next release's shared branch opens at the cutoff.**
  `sync/staging-X.Y.0` is cut from `main` and pushed the same day. Each change
  for the next release goes on its own small branch and merges into the shared
  branch by pull request. When the watch ends, `main` is merged into the shared
  branch, and one pull request takes it to `main`.
- **After the watch, work comes off `main`.** Once that pull request merges,
  the shared branch has no further use and is deleted, so a contributor who
  looks for the newest `sync/staging-*` branch finds none and bases work on
  `main`, as `CONTRIBUTING.md` says. Each change until the next cutoff goes on
  its own small branch cut from `main` and merges into `main` by pull request.

**A release is not owed because the date arrived.** Each published release mints
a permanent Zenodo version DOI, so a review that finds nothing coherent to
archive defers. **A PATCH release may land between reviews** only for a
material defect in a published release: a broken primary workflow, a security
or safety correction, or wrong citation, licence or DOI metadata. It is a
patch on the newest line only: a tag must be greater than every other tag
(`.github/workflows/tags.yml`), so once `v0.5.0` exists a `v0.4.1` is refused.

Two weeks suits an alpha project with one maintainer, where momentum
matters more than ceremony. The cadence is itself reviewed as the project
matures; a four-week cycle is the expected next step once there are more
contributors to coordinate.

## Cutting one

Every step below is the maintainer's. An agent may prepare the edits and stage
them; it does not commit, tag or push, and `GOVERNANCE.md` says why.

The steps start after the cutoff decision in "Cadence" above. The release
branch may be prepared earlier, but its pull request opens only once that
decision is go.

1. **Gates pass on the commit being tagged.**

   ```sh
   ./scripts/gates.sh --selftest
   ```

2. **Write the release notes** as a dated section at the top of the repository
   `CHANGELOG.md`, under the version number. Added, Changed, Deprecated, Fixed,
   Removed. Draw on the per-skill `CHANGELOG.md` files for detail rather than
   repeating them wholesale. Name every skill whose revision moved, as "Skill
   revisions" above says.

   **Close the notes with the release's known accessibility limitations.**
   Review what the release changes against `docs/accessibility.md` and
   `docs/document-accessibility.md`, then end the section with a
   `### Known accessibility limitations` subsection, after the others. Each
   line states one limitation the repository records or the review found: a
   draft that is not a deployed configuration, a kind of produced artifact no
   check covers, a generated page with no separate check. The last line says
   whether the release makes any accessibility conformance or certification
   claim. The subsection reaches the GitHub release body in step 6 with the
   rest of the section.

3. **Set `version` and `date-released` in `CITATION.cff` in the tree that gets
   tagged.** They go in on the release branch before the merge, so the merge
   commit the tag points at carries them. For example:

   ```yaml
   version: 0.2.0
   date-released: 2026-09-26
   ```

   The date also heads the release's `CHANGELOG.md` section. If the tag is cut
   on a different day, change both before the release commit.

   `identifiers` lists only the concept DOI and does not change per release.
   Add the previous release's version DOI to "Where releases stand" below, in
   this same release branch (step 7 says why it waits until now).

4. **Check `SECURITY.md`'s "Supported versions".** Since 0.1.0 it says the
   latest release and `main`, which is the honest answer for a one-maintainer
   project. Change it only if that stops being true.

5. **Tag, annotated and signed.** A signing SSH key is registered on the
   account, so the tag is signed rather than merely annotated:

   ```sh
   git tag -s v0.2.0 -m "toothpaste-kit 0.2.0"
   git push origin v0.2.0
   ```

   GitHub marks the tag Verified when the key is registered as a **signing**
   key, which is a separate setting from the same key as an authentication key.
   Local verification of a signed tag needs an allowed signers file:

   ```sh
   git config gpg.format ssh
   git config user.signingkey ~/.ssh/<key>.pub
   git config gpg.ssh.allowedSignersFile ~/.ssh/allowed_signers
   git tag -v v0.2.0
   ```

   Without `allowedSignersFile`, `git tag -v` reports that it cannot check the
   signature, which is not the same as a bad signature.

   **Check the `tags` workflow run on the tag.** It fails the run on a tag
   that breaks the rule and deletes nothing, so a refused tag stays public
   until you remove it. The `release-tags` ruleset refuses deleting a `v` tag,
   and it has no bypass list, so removing one takes three steps: set the
   ruleset's enforcement to Disabled in the repository settings, run
   `git push origin :refs/tags/<tag>`, and set it back to Active. Remove only
   a tag no release was made from; its name stays in public push records.

   **Expect exactly one commit per release that does not verify locally, and
   expect it to be the merge.** Merging through the web interface produces a
   merge commit carrying GitHub's signature rather than the maintainer's, which
   is what satisfies `required_signatures` without a signing key configured on
   the merge step. `git log --format=%G?` reports `E` on it, meaning an unknown
   signer, while the API reports `verified=true`. Both are correct and they are
   about different signers: the maintainer's authorship survives in the signed
   commits inside the merge, and the merge commit attests only that an
   authenticated account with permission performed it. The trust anchor for that
   one commit is the forge. This is written down so the result is expected
   rather than rediscovered, the same reason a check states its coverage before
   its clean result is trusted.

6. **Create the GitHub release** from that tag, pasting the `CHANGELOG.md`
   section as the body. Publish it rather than saving a draft: the Zenodo
   webhook fires on a published release. GitHub shows each newline in a
   release body as a line break, so the section goes in unwrapped: save it to
   a file, run `scripts/reflow-md.py` on that file, and paste it only once
   `scripts/reflow-md.py --check` on it exits 0. `CHANGELOG.md` itself keeps
   its wrap.

7. **Record the version DOI in the next release, not in a pull request of its
   own.** The Zenodo integration is enabled, and it mints from the GitHub
   release webhook in step 6, so the DOI does not exist until that step
   completes. It issues a concept DOI covering every version, which always
   resolves to the newest, and a per-version DOI. Cite the concept DOI: it is
   the only DOI in `CITATION.cff`, so that file is right the moment the tag is
   cut and needs no change after it. The version DOI is found on the Zenodo
   record until the next release branch writes it under
   "Where releases stand" (step 3). The release branch also adds its own line
   there, since it merges on the day the tag is cut.

8. **Release badges in `README.md`.** Added at 0.1.0; a later release leaves
   them as they are. Four, on the badge line after the `gates` and licence
   badges:

   - the Zenodo concept DOI badge, linking to the concept DOI
   - the Software Heritage archive badge, linking to the archived origin
   - the OpenSSF Best Practices badge, once the questionnaire is submitted
   - the latest release badge, linking to the releases page

   Each badge is wrapped in a link, and each carries alt text that names what
   it indicates rather than its current value, because the image is served by
   a third party and its value changes while the alt text does not. A badge
   whose subject has no row in `docs/security-posture.md` does not belong in
   the README.

9. **Delete the release branch** once the release is published and your local
   `main` has been pulled. Its commits are in `main` through the merge and in
   the tag, so the branch holds nothing either of them lacks, and a stale
   branch reads as work still in flight:

   ```sh
   git push origin --delete release/0.2.0
   git branch -d release/0.2.0
   ```

   `git branch -d` refuses a branch that is not merged into the current branch
   once its remote copy is gone, which is the check that nothing is lost. Run
   `git fetch --prune` in other clones, since a plain fetch keeps a deleted
   branch's remote-tracking reference.

## Where releases stand

- **0.1.0, cut 2026-09-19.** The first release: a signed tag, a GitHub
  release, a Zenodo concept DOI and a version DOI. The concept DOI is in
  `CITATION.cff`; the 0.1.0 version DOI is `10.5281/zenodo.22850482`.
  `0.1.0` rather than `0.0.1` because the kit was already a working set of
  eleven skills and a protocol, not a sketch.
- **0.2.0, cut 2026-09-26.** MINOR, because it adds three skills and changes
  the question format in `working-preferences`, a change a MINOR bump may make
  while MAJOR is 0. The 0.2.0 version DOI is `10.5281/zenodo.22978591`. From
  0.3.0 on, `CITATION.cff` lists only the concept DOI, and each version DOI is
  recorded here by the release after it.
- **0.3.0, cut 2026-09-29.** MINOR, because it adds one skill, `daily-review`.
  It also starts the two-week cadence above, which replaces releasing whenever
  something outside the kit came to depend on a change, and moves version DOIs
  out of `CITATION.cff`. The 0.3.0 version DOI is `10.5281/zenodo.23045704`.
- **0.4.0, cut 2026-10-13.** MINOR, because it adds three skills,
  `merge-proxy`, `weekly-review` and `monthly-review`, and three scripts,
  `scripts/check-workspace-stubs.py`, `scripts/remote-level.sh` and
  `scripts/reorient`.
  `session-close` v5 is BREAKING, which a MINOR bump may carry while MAJOR is 0.
  The 0.4.0 version DOI is `10.5281/zenodo.23354409`.
- **0.5.0, cut 2026-10-27.** MINOR, because it adds gates, scripts and
  workflows and changes no interface. It is the first release under Apache 2.0;
  0.1.0 to 0.4.0 stay MIT. The 0.5.0 version DOI is `10.5281/zenodo.23716901`.
- **0.6.0, cut 2026-11-10.** MINOR, because it adds gates, scripts, workflows
  and two containers, and no skill revision is BREAKING. The 0.6.0 version DOI
  is `10.5281/zenodo.24122898`.
- **0.7.0, cut 2026-11-24.** MINOR, because it adds one skill,
  `house-preferences`, and removes gates, scripts and workflows.
  `working-preferences` v8 is BREAKING, which a MINOR bump may carry while
  MAJOR is 0. The 0.7.0 version DOI is `10.5281/zenodo.24513882`.
- **0.8.0, cut 2026-12-08.** MINOR, because it adds hooks, a gate and a
  workflow, and no skill revision is BREAKING. The 0.8.0 version DOI is
  `10.5281/zenodo.24993651`.
- **0.9.0, cut 2026-12-22.** MINOR, because it adds a document and changes
  gates and documents, and no skill revision moved.

<!--
SPDX-FileCopyrightText: 2026 Aidan Naveja

SPDX-License-Identifier: Apache-2.0
-->
