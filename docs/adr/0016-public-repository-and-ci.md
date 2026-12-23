# 16. Publish the repository on GitHub, with checks on every change

- **Status:** Accepted (2026-12-17)
- **Date:** 2026-12-17

## Context

The repository was on one computer, with no remote. Every check was run by hand: the backend's tests, the linter, the page's tests and build, and the diagrams' regeneration.

[ADR 15](0015-generated-diagrams.md) left four parts of TOPAK's diagram pattern "until there is a GitHub remote": the workflow that regenerates on every push, `check-links.py`, signed releases with a Pages site, and `proof-posters.toml`.

The TOPAK repository (`../TOPAK`, read at commit `5f7fc2b`, and its settings on GitHub read on 2026-12-17) has settings, rulesets and workflows for a public repository kept by one person.

## Decision

**Publish the repository as `scottcochran/chess-ace`, public, with TOPAK's settings and rulesets, and run the checks on GitHub on every push to `main` and every pull request.**

### Settings

The same as TOPAK's:

| Setting | Value |
|---|---|
| Visibility | Public |
| Issues, wiki, projects, discussions | Off |
| Merging | Merge commits only; squash and rebase off; the head branch is deleted on merge |
| Actions | GitHub-owned actions only, each at a full commit; the workflow token is read-only by default and can't approve pull requests |
| Private vulnerability reporting | On, as `SECURITY.md` promises |
| Dependabot alerts | On |
| Pages | Built by a workflow; the `github-pages` environment allows `main` and tags matching `diagrams-v*` |
| Code owner | `CODEOWNERS` names the custodian for everything |

### Rulesets

Five, kept as JSON in [`.github/rulesets`](../../.github/rulesets/README.md):

| Ruleset | Rules | Enforcement |
|---|---|---|
| 01, `main`: integrity | No deletion, no force push, signed commits, a pull request for every change | Active; admins bypass |
| 02, `main`: custodian review | One approving review from the code owner | Active; admins bypass |
| 03, `main`: required checks | `backend`, `frontend` and `regenerate` must pass on the current `main` | Disabled, as in TOPAK |
| 04, tags: immutable | No update, no deletion | Active; nobody bypasses |
| 05, tags: custodian creates | No creation | Active; admins bypass |

The admin bypass on 01 and 02 lets the custodian go on merging on their own computer and pushing `main`. Ruleset 03 has no bypass, so enabling it ends that: every change would need a pull request with green checks.

### Workflows

| Workflow | Runs on | Does |
|---|---|---|
| `checks.yml` | Every push to `main` and every pull request | `backend`: the policies' tests and build, `pytest`, the linter and the format check. `frontend`: the tests, type check and build |
| `diagrams.yml` | The same, and on a release tag | Regenerates the diagrams under Python 3.13, fails on a warning, an error or any changed file, and runs `check-links.py` |
| `release.yml` | A pushed tag `diagrams-vMAJOR.MINOR.PATCH` | Checks the tag is annotated, on `main` and the custodian's; runs `diagrams.yml`; creates a release with the SVGs, `pins.json` and `SHA256SUMS`; then calls `pages.yml` |
| `pages.yml` | Called by `release.yml`, or by hand | Publishes that release's diagrams to GitHub Pages, checked against the release's checksums |

- **No key in CI.** The tests use a pretend model and refuse the network. No secret is stored on GitHub.
- **No skipped tests.** Tests that need OPA or Stockfish skip themselves when it is missing. The `backend` job installs both and fails if any test is skipped.
- **Tools without third-party actions.** uv comes from PyPI at a stated version. OPA comes from its release page and is checked against a recorded SHA-256. Stockfish comes from Ubuntu's archive, so its version follows the runner's.
- **Only the diagrams are released.** The app has no release: it is run from the tree. A tag is prefixed `diagrams-` so that it can't be read as a version of the app.
- **Amended by [ADR 20](0020-docker-image.md):** the app is now released too, as a Docker image, under tags prefixed `app-`. `checks.yml` gained a third job, `image`, and `image.yml` publishes on such a tag.
- **Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** `checks.yml` gained a fourth job, `deploy`, which checks the OpenTofu description of the hosted copy without touching an AWS account. OpenTofu and Trivy come from their release pages, each checked against a recorded SHA-256.
- **Amended by [ADR 23](0023-deploy-from-github.md):** a fifth workflow, `deploy.yml`, deploys a published release to the hosted copy after the custodian approves it. GitHub signs in to AWS with a short-lived token and no stored key. "No secret is stored on GitHub" now reads: no credential is. Two environments each hold a role's name and a region as secrets, because a role's name holds the account's number.
- **`proof-posters.toml`** is in `diagrams/`, and tells `check-links.py` and the other proof-posters scripts where the family's parts are.

### First release

The first release, `diagrams-v0.1.0`, was cut on 2026-12-17. The [Pages site](https://scottcochran.github.io/chess-ace/) serves the latest release.

### Still left

- Links from a diagram to its sources at a pinned commit. Every link still stays inside the family.

## Consequences

- The history is public, with the author's name and email address on each commit.
- A push that breaks a test, the build or a diagram shows a red mark on GitHub. Nothing blocks it while ruleset 03 is disabled.
- The `backend` job runs the diagram test too, so a stale diagram fails two jobs.
- CI's Stockfish is older than the one installed here by Homebrew. A test that depends on the engine's exact output could pass here and fail there. On the first run all 801 tests passed with none skipped.
- `diagrams.yml` fetches `check-links.py` from the `riemann-diagrams` repository at a pinned commit, checked by SHA-256. If that repository goes away, the step fails.
- The pinned versions of the actions, uv and OPA need moving by hand.
- Anyone can read, fork and open pull requests. Issues are off, so a report comes as a pull request or a private vulnerability report.

## Alternatives

- **A private repository:** rulesets and Pages on a private repository need a paid plan, and the diagrams' site would not be public.
- **Enable ruleset 03 now:** the strongest check. It would end merging on this computer, which is how every phase so far was merged.
- **Third-party setup actions for uv and OPA:** shorter workflows. TOPAK allows GitHub-owned actions only, and each added action is one more thing to trust.
- **Run the checks without Stockfish and OPA:** simpler, and the tests that need them would silently skip.
