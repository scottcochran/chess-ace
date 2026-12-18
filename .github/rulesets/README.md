# Rulesets

The repository's branch and tag rules, as GitHub ruleset JSON. GitHub holds the copy in force; the files here are the
reviewable text. They follow TOPAK's rulesets (at TOPAK commit 5f7fc2b), as [ADR 16](../../docs/adr/0016-public-repository-and-ci.md)
records. Each file imports through **Settings → Rules → Rulesets → New ruleset → Import a ruleset**.

When a ruleset is changed on GitHub, export it again and replace its file here, so the two do not drift.

| File | Applies to | Rules | Enforcement | Bypass |
|---|---|---|---|---|
| `01-main-integrity.json` | the default branch | no deletion; no force push; signed commits; a pull request for every change, merged by merge commit only, with every review thread resolved | active | repository admins |
| `02-main-custodian-review.json` | the default branch | one approving review, from a code owner (`CODEOWNERS` names the custodian for everything), on the last push | active | repository admins, so the custodian can merge their own pull requests and push merges made on their own computer |
| `03-main-required-checks.json` | the default branch | the status checks `backend`, `frontend` and `regenerate`, and the branch up to date with the base | **disabled** | nobody |
| `04-tags-immutable.json` | every tag | no update, no deletion | active | nobody |
| `05-tags-custodian-creates.json` | every tag | no creation | active | repository admins. Only the custodian cuts tags |

Two rulesets on the same branch are both enforced. A bypass is recorded on the push or the merged pull request.

The repository settings these assume: squash and rebase merging are off, head branches are deleted on merge, and
private vulnerability reporting, which `SECURITY.md` promises, is on. Actions are limited to GitHub-owned ones, each
at a full commit, with a read-only token by default.

## The required checks (`03`)

| Context | Workflow | What it runs |
|---|---|---|
| `backend` | `.github/workflows/checks.yml` | the policies' tests and build, the backend's tests, the linter and the format check |
| `frontend` | `.github/workflows/checks.yml` | the page's tests, type check and build |
| `regenerate` | `.github/workflows/diagrams.yml` | the diagrams regenerated and compared with the committed files, and every link |

`03` is disabled, as TOPAK's is. It has no bypass, so once it is active nothing reaches `main` except through a pull
request whose three checks passed on the current `main`: a merge made on the custodian's computer could no longer be
pushed. Enable it when work moves to pull requests.
