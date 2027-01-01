"""B8 — The Docker image: four stages, one image, and how a tag becomes a published image.

The home of ADR 20, drawn whole: every section, its table, its bullets and its command. Beside the record, as
checks read when this is built and compared both ways with the literals below: the Dockerfile (its stages, base
images, versions, environment, user and labels), `.dockerignore` (whole), `compose.yaml`, the three scripts in
`docker/`, the backend lines for `ACE_HOST`, `ACE_PORT`, the allowed callers and Stockfish's places, the tests of
`backend/tests/test_start.py`, the workflows `image.yml` and `image-trial.yml`, the `image` job of `checks.yml`,
`.github/dependabot.yml`, the two tag rulesets, the version in `pyproject.toml` and `package.json`, and what
PLAN.md (phase 16, requirement 19, Testing, the Status line) and README.md say.

The diagram builds no image, runs no container and reads nothing on GitHub or in a registry. What is tried is what
PLAN.md's phase 16 says was tried; its open box is drawn as not done.

Amended 2026.12.18 for ADR 21 (phase 17): the tree's version is 0.3.0, published as PLAN.md's phase 17 says
(PUBLISHED is 0.2.0, the version of ADR 20's command and of the first release); `ACE_REVISION`; the trial's hosted
step.

Amended 2026.12.21 for the third release: the tree's version, 0.4.1, is published as PLAN.md's phase 18 says
(SECOND is 0.3.0, phase 17's; LATEST is 0.4.1, which `compose.yaml` and the README name). `app-v0.4.0` has no image,
in that box's words.

Amended 2026.12.21 again: the tree's version is 0.4.2, raised for the next release. VERSION may now be LATEST or
newer; when it is newer the diagram draws it as not yet published.

Amended 2026.12.22 for the fourth release: 0.4.2 is published as PLAN.md's phase 17 says in its `app-v0.4.2` box (THIRD
is 0.4.1, phase 18's; LATEST is 0.4.2).

Amended 2026.12.22 again for the third apply: ADR 21 now says "deployed three times", and the `app-v0.4.2` box is no
longer phase 17's last, so it is named by its version.

Amended 2026.12.23: the tree's version is 0.5.0, raised for the next release, with the board colours and the page
for laptops and phones. It is drawn as not yet published; LATEST stays 0.4.2.

Amended 2026.12.23 again: the tree's version is 0.5.1. The tag `app-v0.5.0` was pushed on the commit before the
version was raised, so its image run stopped at the first job and it has no image; a tag is never moved. No record
says so yet, and the diagram does not draw the tag: it reads no GitHub.

Amended 2026.12.23 for ADR 23's last step: `image.yml` has a fifth job, `deploy`, which needs `tag` and `publish` and
calls `deploy.yml`. B8 holds the job, the two lines and the plan's unticked box on a deploy started by a tag, and
says under picture 3 that it is built and untested. The job is not drawn as a card.

Amended 2026.12.23 again: the tree's version is 0.5.2, raised for a release whose app is 0.5.1's. It is the first
tag since `image.yml` gained its `deploy` job. It is drawn as not yet published; LATEST stays 0.4.2.

Amended 2026.12.23 again: `image.yml`'s `deploy` job has the line `secrets: inherit`, and the plan's unticked box
says `app-v0.5.2` was published and its deploy stopped at the sign-in. B8 holds both. The job stays built and
untested: its one try failed. B8 still draws no publishing after 0.4.2; the plan's phases 16 to 18 state none.

Amended 2026.12.23 again: the tree's version is 0.5.3, raised for a release whose app is still 0.5.1's. Its tag is
the second try of a deploy started by a tag. It is drawn as not yet published; LATEST stays 0.4.2.

Amended 2026.12.23 again: the plan ticks its last box of phase 19: `app-v0.5.3` was published and deployed by its
tag. B8 holds the box, and says under picture 3 that the `deploy` job is tried, as the plan's record, and that 0.5.2
and 0.5.3 are published though this diagram still draws four publishings and 0.5.3 as the tree's version.

Amended 2026.12.23 for the 0.5 releases: PLAN.md's phase 19 has a box for `app-v0.5.3`, which also says 0.5.1 and
0.5.2 were published that day with the same app and that `app-v0.5.0` has no image. `compose.yaml` and the README
name 0.5.3. LATEST is 0.5.3, the tree's version, FOURTH is 0.4.2, and SAME_APP holds 0.5.1 and 0.5.2. The strip has
one entry for the three, and the third picture says seven publishings.

Amended 2026.12.24: the tree's version is 0.5.4, raised for the first release with the checks on what chat says
(ADR 24, phase 20). It is drawn as the tree's version and not yet published; LATEST stays 0.5.3.

Amended 2026.12.24 again: the tree's version is 0.5.5, raised for a release that gives chat the panels that are
shown. `app-v0.5.4` was published and deployed by its tag (run 51517503238); no record of the plan states it yet, so
LATEST stays 0.5.3 and 0.5.5 is drawn as the tree's version, not yet published.

Amended 2026.12.24 a third time: PLAN.md's phase 20 has a box for `app-v0.5.5`, published and deployed by its tag,
which also says `app-v0.5.4` was published and deployed that day. `compose.yaml` and the README name 0.5.5. LATEST
is 0.5.5, the tree's version, FIFTH is 0.5.3, and BEFORE_SEVENTH is 0.5.4. The strip has one entry for the two, and
the third picture says nine publishings. The diagram read no registry: the box's words are the operator's record of
the provenance check and of the image run here.

Amended 2026.12.25: the tree's version is 0.6.0, raised for a release that shows attacks and control on the board
(ADR 25, phase 21). It is drawn as the tree's version and not yet published; LATEST stays 0.5.5.

Amended 2026.12.27: the tree's version is 0.7.0, raised for a release with the page as wide as the window, one menu
in the header, and Settings on a page with tabs (ADR 11). It is drawn as the tree's version and not yet published.
`app-v0.6.0` was tagged on 2026.12.25 and every job of its image run, 51705973915, passed, the deploy included.
PLAN.md does not record that release, its provenance was not checked and its image was not pulled here, so it is
not drawn; LATEST stays 0.5.5, which `compose.yaml` and the README still name.

Amended 2026.12.27 again: PLAN.md's phase 21 has a box for `app-v0.7.0`, published, and deployed by hand after its
tag's deploy stopped, which also says `app-v0.6.0` was published and deployed by its tag on 2026.12.25.
`compose.yaml` and the README name 0.7.0. LATEST is 0.7.0, the tree's version, BEFORE_SEVENTH is 0.6.0, and SIXTH and
BEFORE_SIXTH hold 0.5.5 and 0.5.4. The strip has one entry for the two, and the third picture says eleven
publishings. The diagram read no registry: the box's words are the operator's record of the provenance check and of
the image run here.

Amended 2026.12.31: the tree's version is 0.8.0, raised for a release with marks coloured by side (ADR 10), three
evaluation bars beside the board (ADR 26, phase 22) and the promotion choices in a ring. It is drawn as the tree's
version and not yet published; LATEST stays 0.7.0, which `compose.yaml` and the README still name.

Amended 2026.12.31 again: PLAN.md's phase 22 has a box for `app-v0.8.0`, published and deployed by its tag's own run.
`compose.yaml` and the README name 0.8.0. LATEST is 0.8.0, the tree's version; SEVENTH and BEFORE_SEVENTH hold 0.7.0
and 0.6.0. The strip has an entry for it, and the third picture says twelve publishings. The diagram read no
registry: the box's words are the operator's record of the provenance check and of the image run here."""
import json
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width

ID, SLUG = "B8", "docker-image"
RECORDS = ("ADR-20",)                 # drawn in full here

W = 2800
S = 14

# ------------------------------------------------------------------------------------------------ expectations
ADR20 = "docs/adr/0020-docker-image.md"
ADR20_EXPECTED = (20, "Offer the app as a Docker image", "Accepted", "2026-12-18")
# (section, paragraphs, bullets, rows of each table), in the record's order
ADR20_SHAPE = (
    ("Context", 4, 3, ()), ("Decision", 1, 0, ()), ("What is in the image", 1, 5, (4,)), ("How it runs", 0, 10, ()),
    ("Keys", 0, 2, ()), ("Ollama and tablebases", 0, 3, ()), ("Stockfish", 0, 4, ()), ("Publishing", 0, 9, ()),
    ("Checks on GitHub", 1, 6, ()), ("Consequences", 0, 9, ()), ("Alternatives", 0, 9, ()), ("Sources", 0, 4, ()),
)
ADR20_STAGES_HEAD = ["Stage", "Starts from", "Does", "Kept in the image"]
ADR20_RUN = ("docker run --rm -p 127.0.0.1:8000:8000 -v ace-data:/data ghcr.io/scottcochran/chess-ace:0.2.0",)
ADR21_STATUS = "Accepted"             # ADR 20's Context names it; B9 draws it
PUBLISHED = "0.2.0"                   # ADR 20's command, and the release PLAN.md's phase 16 records
VERSION = "0.8.0"                     # backend/pyproject.toml, frontend/package.json: the tree's
SECOND = "0.3.0"                      # the second release, the first with the hosted mode (PLAN.md, phase 17)
THIRD = "0.4.1"                       # the third release, the first with the Piece panel (PLAN.md, phase 18)
FOURTH = "0.4.2"                      # the fourth release, with the higher ceiling and the page's wait (phase 17)
FIFTH = "0.5.3"                       # the release with the board's colours and the page for phones (phase 19)
SAME_APP = ("0.5.1", "0.5.2")         # published before FIFTH on the same day, with the same app (phase 19)
SIXTH = "0.5.5"                       # the release with the checks on what chat says (phase 20)
BEFORE_SIXTH = "0.5.4"                # published before SIXTH on the same day, without its fix (phase 20)
SEVENTH = "0.7.0"                     # the release with the wider page, the menu and Settings on a page (phase 21)
BEFORE_SEVENTH = "0.6.0"              # published two days before SEVENTH, the first with attacks and control (phase 21)
LATEST = "0.8.0"                      # compose.yaml and the README: the newest release PLAN.md records (phase 22)
# PLAN.md, phase 17: the second release
PLAN_PUBLISHED_2 = ("- [x] Publish `app-v0.3.0`, the first image with the hosted mode: published on 2026.12.18 for both "
                    "processor kinds, its provenance verified, and the published image pulled and tried here on "
                    "`linux/arm64`, as the local app and as a hosted copy that lets nobody in")
# PLAN.md, phase 18: the third release
PLAN_PUBLISHED_3 = ("- [x] Publish `app-v0.4.1`, the first image with the Piece panel: published on 2026.12.21 for both "
                    "processor kinds, its provenance verified, and the published image pulled and tried here on "
                    "`linux/arm64`, where it gave a piece's facts. `app-v0.4.0` was tagged before the version was "
                    "raised, so it has no image")
# PLAN.md, phase 17, its `app-v0.4.2` box: the fourth release
PLAN_PUBLISHED_4 = ("- [x] Publish `app-v0.4.2`, with a ceiling of 360 requests a minute and a page that waits when it "
                    "is over a limit: published on 2026.12.21 for both processor kinds, its provenance verified, and "
                    "the published image pulled and tried here on `linux/arm64` as the local app. The wait is not yet "
                    "tried on a hosted copy")
# PLAN.md, phase 19, its `app-v0.5.3` box, and the two published before it that day
PLAN_PUBLISHED_5 = ("- [x] Publish `app-v0.5.3`, with the board's colours and the page laid out for laptops and "
                    "phones: published on 2026.12.23 for both processor kinds, its provenance verified, and the "
                    "published image pulled and tried here on `linux/arm64` as the local app. `app-v0.5.1` and "
                    "`app-v0.5.2`, published the same day with their provenance verified, hold the same app. "
                    "`app-v0.5.0` was tagged before the version was raised, so it has no image")
# PLAN.md, phase 20, its `app-v0.5.5` box, and the one published before it that day
PLAN_PUBLISHED_6 = ('- [x] Publish `app-v0.5.5`, with the checks on what chat says and chat given the panels that are'
                    ' shown: published on 2026.12.24 for both processor kinds, its provenance verified, deployed to '
                    'the hosted copy by its tag (run 51524418827), and the published image pulled and run here on '
                    '`linux/arm64`, where it answered its health check, served the page and gave facts with '
                    'Stockfish; AI analysis and chat were not tried in it. `app-v0.5.4`, published and deployed by '
                    'its tag the same day (run 51517503238) with its provenance verified, has the checks without that'
                    ' fix')
# PLAN.md, phase 21, its `app-v0.7.0` box, and the one published two days before it
PLAN_PUBLISHED_7 = ('- [x] Publish `app-v0.7.0`, with the page as wide as the window, one menu in the header and '
                    'Settings on a page with tabs (ADR 11): published on 2026.12.27 for both processor kinds, its '
                    'provenance verified, and the published image pulled and run here on `linux/arm64`, where it '
                    'answered its health check, served the page, whose script holds the menu and the Settings page, '
                    'and gave the visual aids and the facts with Stockfish; AI analysis and chat were not tried in '
                    "it. Its tag's deploy stopped when AWS refused to start the new server, by a rule of the "
                    'organization (run 52188171549); it was deployed by hand after that (run 52191191524), where the '
                    'app answered as 0.7.0. `app-v0.6.0`, published and deployed by its tag on 2026.12.25 (run '
                    '51705973915) with its provenance verified, was the first image with attacks and control, and has '
                    'the page as it was; its image was not pulled here')
# PLAN.md, phase 22, its `app-v0.8.0` box: the newest release
PLAN_PUBLISHED_8 = ('- [x] Publish `app-v0.8.0`, with marks coloured by side (ADR 10), the three evaluation bars and the '
                    'promotion choices in a ring: published on 2026.12.31 for both processor kinds, its provenance '
                    'verified, and the published image pulled and run here on `linux/arm64`, where it answered its health'
                    " check, served the page, whose script holds the **Evaluation** switch, the marks' three brushes by "
                    'side and the promotion ring, and gave three lines for the start, the result of a checkmate, and the '
                    'facts with Stockfish; AI analysis and chat were not tried in it, and the page was not opened in a '
                    "browser. Its tag's run deployed it (run 53085727373), where the app answered as the new version and "
                    'the alarm read OK')
A21_NEEDS = "Hosted mode needs 0.3.0 or later."                                                # ADR 21, A deploy
REVISION_LINES = ("ARG REVISION=unknown", "ENV ACE_REVISION=${REVISION}")                      # Dockerfile
IMAGE_NAME = "ghcr.io/scottcochran/chess-ace"

# the Dockerfile
STAGES = (("page", "${NODE}"), ("backend", "${PYTHON}"), ("policies", "backend"), ("run", "${PYTHON}"))
BASES = (("NODE", "node:24-trixie-slim"), ("PYTHON", "python:3.13-slim-trixie"))      # each followed by @sha256:…
TOOL_VERSIONS = (("UV_VERSION", "0.9.5"), ("OPA_VERSION", "1.10.1"))                  # the same in checks.yml
IMAGE_ENV = (("ACE_HOST", "0.0.0.0"), ("ACE_PORT", "8000"), ("ACE_IN_CONTAINER", "1"), ("ACE_DATA_DIR", "/data"),
             ("ACE_STOCKFISH", "/usr/games/stockfish"), ("PYTHONDONTWRITEBYTECODE", "1"), ("PYTHONUNBUFFERED", "1"),
             ("PATH", "/app/backend/.venv/bin:$PATH"))
IMAGE_LABELS = ("org.opencontainers.image.title", "org.opencontainers.image.description",
                "org.opencontainers.image.licenses", "org.opencontainers.image.source",
                "org.opencontainers.image.url", "org.opencontainers.image.revision",
                "org.opencontainers.image.version", "ace.stockfish.licence", "ace.stockfish.source")
DOCKERFILE_LINES = (
    "RUN npm ci --no-audit --no-fund",
    "RUN npm run build",
    "RUN uv sync --frozen --no-dev",
    "RUN /app/backend/.venv/bin/ace-policies",
    "    && apt-get install -y -qq --no-install-recommends stockfish \\",
    "    && useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin ace \\",
    "COPY --from=backend /app/backend /app/backend",
    "COPY --from=policies /app/build/bundle.tar.gz /app/build/bundle.tar.gz",
    "COPY --from=page /app/frontend/dist /app/frontend/dist",
    "USER 10001:10001",
    "VOLUME /data",
    "EXPOSE 8000",
    '    CMD ["python", "-I", "/app/docker/healthcheck.py"]',
    'ENTRYPOINT ["ace"]',
    '      org.opencontainers.image.licenses="GPL-3.0-or-later" \\',
    '      ace.stockfish.source="https://sources.debian.org/src/stockfish/"',
)
# .dockerignore, whole: its lines that are neither blank nor comments
DOCKERIGNORE = (
    "*", "!Dockerfile", "!LICENSE", "!docker/fetch_opa.py", "!docker/healthcheck.py", "!backend/pyproject.toml",
    "!backend/uv.lock", "!backend/ace/", "!frontend/package.json", "!frontend/package-lock.json",
    "!frontend/index.html", "!frontend/tsconfig.json", "!frontend/vite.config.ts", "!frontend/src/", "!policies/",
    "**/__pycache__", "**/*.pyc", "**/.env", "**/.env.*", "**/*.key", "**/.DS_Store", "**/node_modules",
)
COMPOSE_LINES = (
    "    image: ghcr.io/scottcochran/chess-ace:0.8.0",
    "    build: .",
    '      - "127.0.0.1:8000:8000"',
    "      - path: .env",
    "        required: false",
    "      - ace-data:/data",
    "    read_only: true",
    "      - /tmp",
    "      - ALL",
    "      - no-new-privileges:true",
)
# the backend and the scripts: (file, a line it must hold once)
CODE_LINES = (
    ("backend/ace/__main__.py", 'HOST, PORT = "127.0.0.1", 8000'),
    ("backend/ace/__main__.py", '    if not is_loopback(listen) and not os.environ.get("ACE_IN_CONTAINER"):'),
    ("backend/ace/__main__.py", "        log.warning(EXPOSED, listen)"),
    ("backend/ace/api/security.py", '    return f"127.0.0.1:{port},localhost:{port}"'),
    ("backend/ace/engine.py", 'USUAL_PLACES = ("/opt/homebrew/bin/stockfish", "/usr/games/stockfish")'),
    ("backend/ace/engine.py",
     'MISSING = f"Stockfish was not found. {how_to_install()}. Or name the program with ACE_STOCKFISH."'),
    ("backend/ace/providers/settings.py", '        if env.get("ACE_OLLAMA_URL"):'),
    ("docker/healthcheck.py",
     'request = urllib.request.Request(f"http://127.0.0.1:{port}/api/v1/health", headers={"Host": host})'),
    ("docker/fetch_opa.py", '        raise SystemExit(f"fetch_opa: {url} has sha256 {found}, not {expected}")'),
)
START_TESTS = (
    "test_the_backend_listens_on_this_computer_alone_unless_told", "test_the_address_and_port_can_be_set",
    "test_a_port_that_is_not_one_stops_the_start", "test_only_a_loopback_address_is_private",
    "test_a_plain_start_listens_locally_and_warns_of_nothing", "test_listening_to_every_address_is_warned_of",
    "test_a_container_is_not_warned_about_its_own_network", "test_the_allowed_callers_follow_the_port",
    "test_without_a_port_setting_the_callers_are_as_before", "test_a_stated_list_of_hosts_is_used_as_it_is",
    "test_listening_to_every_address_does_not_let_other_hosts_in", "test_ollama_is_on_this_computer_unless_told",
    "test_ollama_can_be_reached_from_a_container", "test_the_ollama_address_changes_no_other_provider",
    "test_a_bad_ollama_address_is_ignored_with_a_warning",
    "test_the_page_still_cannot_send_a_key_over_http_to_another_machine",
    "test_ollama_from_a_container_is_still_treated_as_this_computers_model",
    "test_the_install_advice_fits_the_system", "test_the_missing_message_names_the_setting",
    "test_stockfish_is_found_where_debian_puts_it",
)
# docker/try_image.py: what each `expect(` is called, in order, and the bots it asks
TRIAL_CHECKS = (
    "health answers", "Stockfish is in the image, for analysis", "Stockfish is in the image, for the bot",
    "the policy bundle is in the image", "the page is served", "another website is refused", "the facts arrive",
    "the facts hold Stockfish's lines", "a policy allows: the rules bot moves", "the rules bot says why",
    "a policy denies: no such level", "{opponent} level {level} moves ({played})",
    "{opponent} level {level} is itself", "{opponent} level {level} mates in one",
)
TRIAL_BOTS = ('    for opponent, level in (("rules", 0), ("search", 2), ("stockfish", 1), ("stockfish", 8)):',
              '    for opponent, level in (("rules", 0), ("search", 1), ("stockfish", 8)):')
# the workflows: jobs in the file's order, the steps of the trial, and every action or workflow they use
WF = ".github/workflows/"
JOBS = (("checks.yml", ("backend", "frontend", "image", "deploy")), ("image-trial.yml", ("trial",)),
        ("image.yml", ("tag", "amd64", "arm64", "publish", "deploy")))
TRIAL_STEPS = ("Build the image", "No key and no build tool is in the image",
               "Start a container as compose.yaml does, and try it", "The container is healthy, and stops when asked",
               "As a hosted copy, the image lets nobody in without a sign-in, and does not start without its settings",
               "The backend's log, if anything failed", "Push the image that passed")
# image-trial.yml: the line that starts a container, twice: as compose.yaml does, and as a hosted copy
TRIAL_RUN = ("          docker run -d --name ace --read-only --tmpfs /tmp --cap-drop ALL --security-opt "
             "no-new-privileges:true \\")
# image-trial.yml, the hosted step (ADR 21): lines of the file
HOSTED_STEP = (
    "            -p 127.0.0.1:8000:8000 -e ACE_MODE=hosted -e ACE_OIDC_ISSUER=https://idp.invalid -e ACE_OIDC_CLIENT_ID=trial \\",
    """          echo "$session" | grep -q '"mode":"hosted"' || { echo "::error::image: not in hosted mode"; exit 1; }""",
    """          echo "$session" | grep -q '"signed_in":false' || { echo "::error::image: someone is signed in"; exit 1; }""",
    "          for path in settings logs; do",
    "          if docker run --rm -e ACE_MODE=hosted ace:trial >/dev/null 2>&1; then",
)
IMAGE_STEPS = ("The tag is the custodian's, annotated, on main, and the version the app states",
               "Join the two images under the version and the commit", "State what built it",
               "Sign out of the registry")
USES = ("./.github/workflows/deploy.yml", "./.github/workflows/image-trial.yml", "actions/attest-build-provenance", "actions/checkout")
# PLAN.md, phase 19: its last box. image.yml's fifth job, `deploy`, calls deploy.yml (ADR 23).
PLAN_TAG_DEPLOY = ("- [x] Push a tag, and see it deployed after one approval: `app-v0.5.2` was published on 2026.12.23 "
                   "and its deploy stopped at the sign-in, before a plan, because `image.yml` did not pass the "
                   "environments' secrets on. `app-v0.5.3`, the same day, was published and deployed by run "
                   "51498865801 after one approval: the app answered as that version four minutes after the apply, "
                   "and the alarm read OK")
WORKFLOW_LINES = (
    ("image.yml", "    uses: ./.github/workflows/deploy.yml"),
    ("image.yml", "    needs: [tag, publish]"),
    ("image.yml", "    secrets: inherit"),
    ("checks.yml", "    uses: ./.github/workflows/image-trial.yml"),
    ("image.yml", '    tags: ["app-v*"]'),
    ("image.yml", "      runner: ubuntu-24.04"),
    ("image.yml", "      runner: ubuntu-24.04-arm"),
    ("image.yml", '          [[ "$tag" =~ ^app-v[0-9]+\\.[0-9]+\\.[0-9]+$ ]] || { echo "image: $tag is not '
                  'app-vMAJOR.MINOR.PATCH"; exit 1; }'),
    ("image.yml", '          [ "$stated" = "$version" ] || { echo "image: $tag, but backend/pyproject.toml says '
                  '$stated"; exit 1; }'),
    ("image.yml", '            echo "::error::image: $IMAGE:$VERSION is already published; a version is never '
                  'published twice"'),
    ("image.yml", '          docker buildx imagetools create -t "$IMAGE:$VERSION" -t "$IMAGE:sha-$GITHUB_SHA" \\'),
    ("image-trial.yml", "          for tool in uv opa node npm; do"),
    ("image-trial.yml", "            -p 127.0.0.1:8000:8000 -v ace-data:/data ace:trial"),
    ("image-trial.yml", "          python3 -I docker/try_image.py http://127.0.0.1:8000"),
    ("image-trial.yml", '          [ "$code" = 0 ] || { echo "::error::image: the backend left with status $code when '
                        'stopped"; exit 1; }'),
)
DEPENDABOT_LINES = ("  - package-ecosystem: docker", "      interval: monthly")
# .github/rulesets: the two that cover tags: (file, target, the refs it includes, its rules)
TAG_RULESETS = (("04-tags-immutable.json", "tag", ["~ALL"], ["update", "deletion"]),
                ("05-tags-custodian-creates.json", "tag", ["~ALL"], ["creation"]))
# PLAN.md
PLAN_REQ19 = "| 19 | Docker containerization | [ADR 20](docs/adr/0020-docker-image.md) | 16 |"
PLAN_PHASE16 = (True,) * 10 + (False,)
PLAN_TRIED = "Built and tried here on `linux/arm64`: 544 MB, Stockfish 17.1, every check passed"
PLAN_GITHUB = "The `image` job passes on GitHub: it passed on its first run, on 2026.12.18"
PLAN_PUBLISHED = ("Publish `app-v0.2.0`: published on 2026.12.18 for both processor kinds, its provenance verified, "
                  "and the published image pulled and tried here on `linux/arm64`")
PLAN_OPEN = ("Try AI analysis and Ollama from inside a container with a real key",)
PLAN_STATUS_16 = "Phase 16 adds a Docker image, first published as `app-v0.2.0`."
PLAN_TESTING = ("- **The image:** GitHub builds it on every push, starts a container and asks it for the page, the "
                "facts, policy decisions and bot moves. It also checks that no key and no build tool is inside.")
# README.md: sentences quoted here
README_SAID = (
    "With Docker, nothing else needs installing",
    "One image holds the backend, the page, the policy bundle and Stockfish:",
    "The port is published on this computer alone.",
    "Without it, `docker compose up` fetches the published image, `ghcr.io/scottcochran/chess-ace:0.8.0`, and then "
    "needs only `compose.yaml` from this repository.",
    "`--env-file` keeps any quotes around a value as part of it, so write `MAMMOUTH_API_KEY=your-key` without "
    "quotes, or leave the option out and type the key into Settings.",
)
# ADR 20's measurements, each a sentence of the record
ADR20_MEASURED = ("Measured: it stops in half a second with status 0.",
                  "On 2026-12-18 that is Stockfish 17.1.",
                  "The image is large: 544 MB unpacked for `linux/arm64`, measured on 2026-12-18.")


# ---------------------------------------------------------------------------------------------- reading
def sections(rel):
    """A record's sections in order: (heading, [("p", text) | ("li", text) | ("table", head, rows)])."""
    lines = records.read(rel).split("\n")
    out, i = [], 0
    while i < len(lines) and not lines[i].startswith("## "):
        i += 1
    if i == len(lines):
        raise records.RecordError(f"{rel}: no section")
    while i < len(lines):
        ln = lines[i]
        if re.fullmatch(r"#{2,3} .+", ln):
            out.append((ln.lstrip("# "), []))
        elif ln.startswith("- "):
            out[-1][1].append(("li", records.plain(ln[2:])))
        elif ln.lstrip().startswith("```"):
            body, i = [], i + 1
            while not lines[i].lstrip().startswith("```"):
                body.append(lines[i].strip())
                i += 1
            out[-1][1].append(("code", ln.strip()[3:], tuple(body)))
        elif ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([records.plain(x.strip()) for x in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) < 3 or not set("".join(rows[1])) <= set("-: "):
                raise records.RecordError(f"{rel}: a table under {out[-1][0]!r} is not a header, a rule and rows")
            out[-1][1].append(("table", rows[0], rows[2:]))
            continue
        elif ln.strip():
            if ln[0] in " \t#>":
                raise records.RecordError(f"{rel}: a line this diagram cannot place: {ln!r}")
            out[-1][1].append(("p", records.plain(ln)))
        i += 1
    return out


def shape(secs):
    return tuple((h, sum(1 for b in bl if b[0] == "p"), sum(1 for b in bl if b[0] == "li"),
                  tuple(len(b[2]) for b in bl if b[0] == "table")) for h, bl in secs)


class Record:
    def __init__(self, rel, expected):
        self.rel = rel
        self.secs = sections(rel)
        records.expect(f"{rel}: its sections, paragraphs, bullets and table rows", shape(self.secs), expected)
        self.by = dict(self.secs)

    def li(self, heading):
        return [b[1] for b in self.by[heading] if b[0] == "li"]

    def p(self, heading):
        return [b[1] for b in self.by[heading] if b[0] == "p"]

    def table(self, heading, n=0):
        t = [b for b in self.by[heading] if b[0] == "table"][n]
        return t[1], t[2]

    def blocks(self):
        return tuple((h, b[1], b[2]) for h, bl in self.secs for b in bl if b[0] == "code")


def phase(n, title):
    """PLAN.md: a phase's items as (ticked, text) and its "Done when" sentence."""
    lines = records.read("PLAN.md").split("\n")
    head = f"### {n}. {title}"
    if head not in lines:
        raise records.RecordError(f"PLAN.md: no heading {head!r}")
    items, done = [], None
    for ln in lines[lines.index(head) + 1:]:
        if ln.startswith("#"):
            break
        m = re.fullmatch(r"- \[([ x])\] (.+)", ln)
        if m:
            items.append((m.group(1) == "x", records.plain(m.group(2))))
        elif ln.startswith("**Done when**"):
            done = records.plain(ln)
        elif ln.strip():
            raise records.RecordError(f"PLAN.md, phase {n}: a line this diagram cannot place: {ln!r}")
    if not items or done is None:
        raise records.RecordError(f"PLAN.md, phase {n}: no items, or no Done when")
    return items, done


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S, widths=None):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    ws = widths or [(w - (n - 1) * gap) / n] * n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{k_: v for k_, v in k.items() if k_ != "dash"})
            for cw, (t, b, _, k) in zip(ws, specs))
    cx = x
    for cw, (t, b, acc, k) in zip(ws, specs):
        c.card(cx, y, cw, t, b, accent=acc, h=h, size=size, **k)
        cx += cw + gap
    return h


def stack(c, x, y, w, specs, gap=16, size=S):
    """Cards one under another. specs: (title, body, accent, kwargs). Returns the bottom."""
    for t, b, acc, k in specs:
        y += c.card(x, y, w, t, b, accent=acc, size=size, **k) + gap
    return y - gap


def band(c, x, y, title, accent="ink", status=None, extra=""):
    """A section heading with an optional status pill. Returns the y where content starts."""
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def status_strip(c, x0, x1, y, items):
    """items: (label, key, extra). key is a lib STATUS key, or ("Custom label", accent, dash). Wraps at x1."""
    c.text(x0, y + 15, "Status", 15, "faint", bold=True)
    px0 = x0 + 80
    px = px0
    for lab, key, extra in items:
        lw = text_width(lab, 13.5, True) + 8
        if isinstance(key, tuple):
            plab, acc, dash = key
            pw = text_width(plab, 11.5, True) + 18
        else:
            pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        if isinstance(key, tuple):
            px += c.pill(px, y, plab, acc, 11.5, dash=dash) + 26
        else:
            px += c.status(px, y, key, extra) + 26
    return y + 42


def code_list(names):
    return ", ".join(f"`{n}`" for n in names)


def once(rel, line):
    if records.read(rel).split("\n").count(line) != 1:
        raise records.RecordError(f"{rel}: not one line {line!r}")
    return line


def jobs_of(rel):
    """The names of a workflow's jobs: the keys two spaces in, after its `jobs:` line."""
    lines = records.read(rel).split("\n")
    if lines.count("jobs:") != 1:
        raise records.RecordError(f"{rel}: not one 'jobs:' line")
    return tuple(m.group(1) for m in (re.fullmatch(r"  ([\w-]+):", ln) for ln in lines[lines.index("jobs:") + 1:])
                 if m)


def read():
    adrs = {a["n"]: a for a in records.adrs()}
    a = adrs[20]
    records.expect("ADR 20", (a["n"], a["title"], a["status"], a["date"]), ADR20_EXPECTED)
    records.expect("ADR 21: its status", adrs[21]["status"], ADR21_STATUS)
    rec = Record(ADR20, ADR20_SHAPE)
    head, stages = rec.table("What is in the image")
    records.expect("ADR 20, What is in the image: the table's columns", head, ADR20_STAGES_HEAD)
    records.expect("ADR 20, What is in the image: the stages", tuple(r[0].strip("`") for r in stages),
                   tuple(n for n, _ in STAGES))
    records.expect("ADR 20: its command", rec.blocks(), (("How it runs", "sh", ADR20_RUN),))
    if not ADR20_RUN[0].endswith(f"{IMAGE_NAME}:{PUBLISHED}"):
        raise records.RecordError("ADR 20's command no longer names the image at the published version")
    if PLAN_PUBLISHED_2 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 17: no longer has the line {PLAN_PUBLISHED_2!r}")
    if A21_NEEDS not in records.read("docs/adr/0021-multi-user-cloud-deployment.md"):
        raise records.RecordError(f"ADR 21: no longer says {A21_NEEDS!r}")
    if PLAN_PUBLISHED_3 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 18: no longer has the line {PLAN_PUBLISHED_3!r}")
    if (f"`app-v{PUBLISHED}`" not in PLAN_PUBLISHED or f"`app-v{SECOND}`" not in PLAN_PUBLISHED_2
            or f"- [x] Publish `app-v{THIRD}`" not in PLAN_PUBLISHED_3
            or f"- [x] Publish `app-v{FOURTH}`" not in PLAN_PUBLISHED_4
            or f"- [x] Publish `app-v{FIFTH}`" not in PLAN_PUBLISHED_5
            or any(f"`app-v{v}`" not in PLAN_PUBLISHED_5 for v in SAME_APP)
            or f"- [x] Publish `app-v{SIXTH}`" not in PLAN_PUBLISHED_6
            or f"`app-v{BEFORE_SIXTH}`" not in PLAN_PUBLISHED_6
            or f"- [x] Publish `app-v{SEVENTH}`" not in PLAN_PUBLISHED_7
            or f"`app-v{BEFORE_SEVENTH}`" not in PLAN_PUBLISHED_7
            or f"- [x] Publish `app-v{LATEST}`" not in PLAN_PUBLISHED_8):
        raise records.RecordError("B8: the published versions are not the plan's")
    if PLAN_PUBLISHED_8 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 22: no longer has the line {PLAN_PUBLISHED_8!r}")
    if PLAN_PUBLISHED_7 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 21: no longer has the line {PLAN_PUBLISHED_7!r}")
    if PLAN_PUBLISHED_6 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 20: no longer has the line {PLAN_PUBLISHED_6!r}")
    if PLAN_PUBLISHED_5 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 19: no longer has the line {PLAN_PUBLISHED_5!r}")
    if PLAN_PUBLISHED_4 not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 17: no longer has the line {PLAN_PUBLISHED_4!r}")
    raw20 = records.read(ADR20)
    for said in ADR20_MEASURED:
        if said not in raw20:
            raise records.RecordError(f"ADR 20: no longer says {said!r}")

    # ---- the Dockerfile
    df = records.read("Dockerfile")
    records.expect("Dockerfile: its stages and what each starts from",
                   tuple((n, f) for f, n in re.findall(r"^FROM (\S+) AS (\w+)$", df, re.M)), STAGES)
    records.expect("Dockerfile: its base images, each by digest",
                   tuple(re.findall(r"^ARG (NODE|PYTHON)=([\w:.-]+)@sha256:[0-9a-f]{64}$", df, re.M)), BASES)
    records.expect("Dockerfile: the versions of uv and OPA",
                   tuple(re.findall(r"^ARG (UV_VERSION|OPA_VERSION)=(\S+)$", df, re.M)), TOOL_VERSIONS)
    records.expect(f"{WF}checks.yml: the versions of uv and OPA",
                   tuple(re.findall(r'^  (UV_VERSION|OPA_VERSION): "([^"]+)"$', records.read(WF + "checks.yml"), re.M)),
                   TOOL_VERSIONS)
    records.expect("Dockerfile: OPA's checksums, one for each processor",
                   tuple(re.findall(r"^ARG OPA_SHA256_(\w+)=[0-9a-f]{64}$", df, re.M)), ("AMD64", "ARM64"))
    m = re.search(r"^ENV ACE_HOST(?:.*\\\n)+.*$", df, re.M)
    if not m:
        raise records.RecordError("Dockerfile: no ENV block that starts with ACE_HOST")
    records.expect("Dockerfile: the environment the image sets", tuple(re.findall(r"([A-Z_]+)=(\S+)", m.group(0))),
                   IMAGE_ENV)
    m = re.search(r"^LABEL (?:.*\n?)+", df, re.M)
    records.expect("Dockerfile: its labels", tuple(re.findall(r'([\w.]+)="', m.group(0) if m else "")), IMAGE_LABELS)
    for line in DOCKERFILE_LINES + REVISION_LINES:
        once("Dockerfile", line)
    for line in HOSTED_STEP:
        once(WF + "image-trial.yml", line)
    records.expect(f"{WF}image-trial.yml: the lines that start a container read-only, with no capabilities",
                   records.read(WF + "image-trial.yml").split("\n").count(TRIAL_RUN), 2)
    records.expect(".dockerignore: its rules, whole",
                   tuple(ln for ln in records.read(".dockerignore").split("\n") if ln.strip() and ln[0] != "#"),
                   DOCKERIGNORE)
    for line in COMPOSE_LINES:
        once("compose.yaml", line)
    once("backend/pyproject.toml", f'version = "{VERSION}"')
    once("frontend/package.json", f'  "version": "{VERSION}",')
    if COMPOSE_LINES[0] != f"    image: {IMAGE_NAME}:{LATEST}":
        raise records.RecordError("B8: compose.yaml's image is not the app's version")

    # ---- the backend, the scripts and the tests
    for rel, line in CODE_LINES:
        once(rel, line)
    records.expect("backend/tests/test_start.py: its tests",
                   tuple(re.findall(r"^def (test_\w+)\(", records.read("backend/tests/test_start.py"), re.M)),
                   START_TESTS)
    trial = records.read("docker/try_image.py")
    records.expect("docker/try_image.py: what it checks, in order",
                   tuple(re.findall(r'^\s+expect\(f?"([^"]+)"', trial, re.M)), TRIAL_CHECKS)
    for line in TRIAL_BOTS:
        once("docker/try_image.py", line)

    # ---- the workflows
    for f, jobs in JOBS:
        records.expect(f"{WF}{f}: its jobs", jobs_of(WF + f), jobs)
    steps = {f: tuple(re.findall(r"^      - name: (.+)$", records.read(WF + f), re.M))
             for f in ("image-trial.yml", "image.yml")}
    records.expect(f"{WF}image-trial.yml: its named steps", steps["image-trial.yml"], TRIAL_STEPS)
    records.expect(f"{WF}image.yml: its named steps", steps["image.yml"], IMAGE_STEPS)
    uses = sorted({u.split("@")[0] for f in ("image-trial.yml", "image.yml")
                   for u in re.findall(r"^\s+(?:- )?uses: (\S+)", records.read(WF + f), re.M)})
    records.expect("image.yml and image-trial.yml: what they use", tuple(uses), USES)
    if any(not u.startswith(("actions/", "./")) for u in uses):
        raise records.RecordError("image.yml or image-trial.yml uses an action that is not GitHub's own")
    for f, line in WORKFLOW_LINES:
        once(WF + f, line)
    if PLAN_TAG_DEPLOY not in records.read("PLAN.md").split("\n"):
        raise records.RecordError(f"PLAN.md, phase 19: no longer has the line {PLAN_TAG_DEPLOY!r}")
    for line in DEPENDABOT_LINES:
        once(".github/dependabot.yml", line)
    for f, target, include, rules in TAG_RULESETS:
        js = json.loads(records.read(f".github/rulesets/{f}"))
        records.expect(f".github/rulesets/{f}: its target, the refs it includes and its rules",
                       (js["target"], js["conditions"]["ref_name"]["include"], [x["type"] for x in js["rules"]]),
                       (target, include, rules))

    # ---- the plan and the README
    plan = records.read("PLAN.md").split("\n")
    for line in (PLAN_REQ19, PLAN_TESTING):
        if line not in plan:
            raise records.RecordError(f"PLAN.md: no longer has the line {line!r}")
    items, done = phase(16, "Docker image")
    records.expect("PLAN.md, phase 16: its boxes", tuple(t for t, _ in items), PLAN_PHASE16)
    records.expect("PLAN.md, phase 16: the three boxes that say what was run, and the open box",
                   (items[6][1], items[8][1], items[9][1]) + tuple(x for t, x in items if not t),
                   (PLAN_TRIED, PLAN_GITHUB, PLAN_PUBLISHED) + PLAN_OPEN)
    status = [ln for ln in plan if ln.startswith("**Status:**")]
    records.expect("PLAN.md: its Status line says " + repr(PLAN_STATUS_16),
                   len(status) == 1 and PLAN_STATUS_16 in status[0], True)
    readme = records.read("README.md")
    for said in README_SAID:
        if said not in readme:
            raise records.RecordError(f"README.md: no longer says {said!r}")
    return {"adr": a, "rec": rec, "stages": stages, "items": items, "done": done}


def body(rec, heading):
    """A section's paragraphs, bullets and commands, in the record's order."""
    out = []
    for b in rec.by[heading]:
        if b[0] in ("p", "li"):
            out.append(b[1])
        elif b[0] == "code":
            out += [f"`{ln}`" for ln in b[2]]
    return out


def build():
    r = read()
    rec, a = r["rec"], r["adr"]
    c = Canvas(ID, "The Docker image: four stages, one image, and how a tag becomes a published image",
               "A second way to run the same code (ADR 20). One image holds the backend, the built page, the policy "
               "bundle and Stockfish; running from the tree stays as it is. **The image is built, was tried on one "
               "computer and on GitHub, and is published, first as `app-v0.2.0`, then as `app-v0.3.0`, `app-v0.4.1` and `app-v0.4.2`**, as PLAN.md's phases 16, 17 and 18 "
               "say. Its one open "
               "box, AI analysis from inside a container, is drawn as not done. The record is drawn in full, in its own words; the lines "
               "marked as the files' are read when this is built.",
               W, "docs/adr/0020-docker-image.md (every section, its table, bullets and command); docs/adr/0021 (its "
               "Status line only); PLAN.md (the Status line's sentence on phase 16, Requirements row 19, phase 16, "
               "Testing: The image); README.md, Run with Docker (five sentences). Read as a check: Dockerfile, "
               ".dockerignore, compose.yaml, docker/fetch_opa.py, docker/healthcheck.py, docker/try_image.py, "
               "backend/ace/__main__.py, backend/ace/api/security.py, backend/ace/engine.py, "
               "backend/ace/providers/settings.py, backend/tests/test_start.py (test names), "
               ".github/workflows/checks.yml, image.yml and image-trial.yml, .github/dependabot.yml, "
               ".github/rulesets/04 and 05, backend/pyproject.toml and frontend/package.json (the version)")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    G = 40
    y = c.y

    def q(s):
        return "\"" + records.plain(s) + "\""

    def on(pid):
        return linked(poster_link(pid), pid)

    y = status_strip(c, X0, X1, y, [
        ("ADR 20", a["status"].lower(), a["date"].replace("-", ".")),
        ("The Dockerfile, `compose.yaml`, the settings and the workflows (PLAN.md, phase 16)", "built", ""),
        ("The start, the callers, Ollama's address and Stockfish's places (test_start.py)", "tested", ""),
        ("Built and tried on one computer, `linux/arm64` (PLAN.md, phase 16)", "tried", ""),
        ("The `image` job on GitHub (PLAN.md, phase 16)", "tried", "2026.12.18"),
        ("Published as `app-v" + PUBLISHED + "`, both processor kinds (PLAN.md, phase 16)", "tried", "2026.12.18"),
        ("Published again as `app-v" + SECOND + "`, the first with the hosted mode (PLAN.md, phase 17)", "tried",
         "2026.12.18"),
        ("Published a third time as `app-v" + THIRD + "`, the first with the Piece panel (PLAN.md, phase 18)",
         "tried", "2026.12.21"),
        ("Published a fourth time as `app-v" + FOURTH + "`, with the higher ceiling and the page's wait (PLAN.md, "
         "phase 17)", "tried", "2026.12.21"),
        ("Published as `app-v" + "`, `app-v".join(SAME_APP) + "` and `app-v" + FIFTH + "`, one app, with the board's "
         "colours and the page for laptops and phones (PLAN.md, phase 19)", "tried", "2026.12.23"),
        ("Published as `app-v" + BEFORE_SIXTH + "` and `app-v" + SIXTH + "`, with the checks on what chat says "
         "(PLAN.md, phase 20)", "tried", "2026.12.24"),
        ("Published as `app-v" + BEFORE_SEVENTH + "`, with attacks and control on the board, and `app-v" + SEVENTH
         + "`, with the wider page, the menu and Settings on a page (PLAN.md, phase 21)", "tried", "2026.12.27"),
        ("Published as `app-v" + LATEST + "`, with marks by side, the evaluation bars and the promotion ring "
         "(PLAN.md, phase 22)", "tried", "2026.12.31"),
    ] + ([("The tree states `" + VERSION + "` (`backend/pyproject.toml`). No record says it is published", "open", "")]
         if VERSION != LATEST else []) + [
        ("AI analysis and Ollama from inside a container (PLAN.md, phase 16)", "untested", ""),
        ("ADR 21, a hosted copy", ADR21_STATUS.lower(), ""),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided.** What is built is what PLAN.md ticks in phase 16. **Tested** is the "
                f"{len(START_TESTS)} tests of `backend/tests/test_start.py`, which need no Docker. **Tried** is three "
                "boxes of the plan, and no more: " + q(PLAN_TRIED) + "; " + q(PLAN_GITHUB) + "; " + q(PLAN_PUBLISHED)
                + ". The second box names `linux/arm64` for the image pulled and tried here; no box says the "
                "`linux/amd64` image was run outside the workflow. The open box is " + q(PLAN_OPEN[0])
                + ", drawn untested. PLAN.md's Status line: "
                + q(PLAN_STATUS_16) + " The measurements are ADR 20's and the plan's; the diagram builds no image, "
                "runs no container and reads nothing on GitHub or in a registry.", 14.5, "muted") + 30

    # ================================================================================== picture 1: the stages
    y = band(c, X0, y, "What is built into the image: four stages, and only the last is the image (ADR 20, What is "
             "in the image)", status="built")
    y += c.para(X0, y, WW, "Each card is a row of ADR 20's table, whole, with the line of the `Dockerfile` that "
                "opens the stage. An arrow is what the last stage copies out of an earlier one.", 14, "muted") + 14
    LW = 1900
    cw = (LW - 2 * G) / 3
    base = dict(BASES)
    accents = {"page": "brown", "backend": "teal", "policies": "violet", "run": "blue"}
    specs = []
    for (name, start), row in zip(STAGES, r["stages"]):
        frm = f"`FROM {start} AS {name}`"
        if start.startswith("${"):
            frm += f", and `{start[2:-1]}` is `{base[start[2:-1]]}` by digest"
        specs.append((f"{name}", [f"**Starts from:** {row[1]}", f"**Does:** {row[2]}",
                                  f"**Kept in the image:** {row[3]}", "The `Dockerfile`, read at build: " + frm + "."],
                      accents[name]))
    top = y
    h1 = max(c.card(0, 0, cw, t, b, draw=False, size=S) for t, b, _ in specs[:3])
    xs = [X0 + i * (cw + G) for i in range(3)]
    for x, (t, b, acc) in zip(xs, specs[:3]):
        c.card(x, top, cw, "Stage `" + t + "`", b, accent=acc, h=h1, size=S, anchor=f"stage-{t}")
    c.arrow([(xs[1] + cw, top + 30), (xs[2], top + 30)], "violet")
    ry = top + h1 + 84
    t, b, acc = specs[3]
    hr = c.card(X0, ry, LW, "Stage `run`: the image", b + [
        "The `Dockerfile`, read at build: it sets " + ", ".join(f"`{k}={v}`" for k, v in IMAGE_ENV[:5])
        + "; `USER 10001:10001`; `VOLUME /data`; `EXPOSE 8000`; `ENTRYPOINT [\"ace\"]`; and "
        f"{len(IMAGE_LABELS)} labels, among them `org.opencontainers.image.licenses=\"GPL-3.0-or-later\"` and "
        "`ace.stockfish.source`.",
        "Before the labels, `ENV ACE_REVISION=${REVISION}`: the commit the image was built from, so that the page of "
        "a hosted copy can link to the source at it (the `Dockerfile`'s comment; ADR 21, which " + on("B9")
        + " draws)."], accent=acc, size=S, status="built", anchor="stage-run")
    kept = ("`frontend/dist`", "`backend/ace`, `backend/.venv`", "`build/bundle.tar.gz`")
    for x, lab, (n, _) in zip(xs, kept, STAGES):
        c.arrow([(x + cw / 2, top + h1), (x + cw / 2, ry)], accents[n], label=lab)
    RX = X0 + LW + G
    RW = X1 - RX
    li = rec.li("What is in the image")
    rb = stack(c, RX, top, RW, [
        ("Left behind, and why the folders match (ADR 20)", li[:2], "red", {"dash": "2 3"}),
        ("Pinned, and what is let in (ADR 20)", li[2:] + [
            "Read at build: uv " + TOOL_VERSIONS[0][1] + " and OPA " + TOOL_VERSIONS[1][1] + ", the same versions "
            "`checks.yml` states; one OPA checksum for each processor; `docker/fetch_opa.py` stops when the "
            "download's SHA-256 is not the one stated.",
            f"`.dockerignore`, whole, is {len(DOCKERIGNORE)} rules: `*`, then {sum(1 for x in DOCKERIGNORE if x[0] == '!')} "
            "names let back in, then " + code_list(x for x in DOCKERIGNORE if x.startswith("**")) + " left out "
            "inside them."], "grey", {}),
    ], size=S)
    y = max(ry + hr, rb) + 20
    y += c.para(X0, y, WW, rec.p("What is in the image")[0] + " (ADR 20, What is in the image, its first line.) "
                "**Decision (ADR 20):** " + rec.p("Decision")[0], 14.5, "ink") + 40

    # ================================================================================== picture 2: how it runs
    y = band(c, X0, y, "How the container runs: still local only (ADR 20, How it runs)", status="built")
    run = rec.li("How it runs")
    top = y + 26
    bw, cwid, vw = 480, 1460, 480
    gap = (WW - bw - cwid - vw) / 2
    cx = X0 + bw + gap
    inner = (cwid - 3 * 30) / 2
    backend_b = [run[0], run[4], run[7],
                 "Read at build: the image sets `ACE_HOST=0.0.0.0` and `ACE_IN_CONTAINER=1`; `__main__.py` has "
                 "`HOST, PORT = \"127.0.0.1\", 8000` and warns only when the address is not a loopback one and "
                 "`ACE_IN_CONTAINER` is not set."]
    sf = rec.li("Stockfish")
    sf_b = [sf[0], sf[1], "Read at build: `ACE_STOCKFISH=/usr/games/stockfish` in the image, and `engine.py` has "
            "`USUAL_PLACES = (\"/opt/homebrew/bin/stockfish\", \"/usr/games/stockfish\")`."]
    browser_b = [run[1], "`" + ADR20_RUN[0] + "`", run[2]]
    vol_b = [run[5], rec.li("Keys")[1],
             "Read at build: `compose.yaml` has `ace-data:/data`, `read_only: true`, a `tmpfs` at `/tmp`, "
             "`cap_drop: ALL` and reads `.env` with `required: false`."]
    hin = max(c.card(0, 0, inner, "x", backend_b, draw=False, size=S, status="built"),
              c.card(0, 0, inner, "x", sf_b, draw=False, size=S, status="built"))
    hout = max(hin + 70, c.card(0, 0, bw, "x", browser_b, draw=False, size=S),
               c.card(0, 0, vw, "x", vol_b, draw=False, size=S, status="built"))
    c.region(cx, top - 10, cwid, hout + 20, "The container: user 10001, no login, its own files read-only", "teal")
    c.card(X0, top + 30, bw, "The browser, on this computer", browser_b, accent="brown", h=hout - 40, size=S)
    c.card(cx + 30, top + 30, inner, "The backend, the container's first process", backend_b, accent="teal",
           h=hout - 40, size=S, status="built", anchor="container")
    c.card(cx + 60 + inner, top + 30, inner, "Stockfish, Debian's package", sf_b, accent="blue", h=hout - 40,
           size=S, status="built")
    c.card(X1 - vw, top + 30, vw, "Outside the container: the volume, the keys", vol_b, accent="grey",
           h=hout - 40, size=S, status="built")
    ay = top + 30 + 18
    c.arrow([(X0 + bw, ay), (cx + 30, ay)], "brown", label="127.0.0.1:8000", both=True)
    c.arrow([(cx + 30 + inner, ay), (cx + 60 + inner, ay)], "blue", both=True)
    c.arrow([(cx + cwid, ay + 60), (X1 - vw, ay + 60)], "grey", label="/data", both=True)
    y = top + hout + 34
    y += row_cards(c, X0, y, WW, G, [
        ("How it runs, the other points (ADR 20)", [run[3], run[6], run[8], run[9]], "teal", {"status": "built"}),
        ("Keys (ADR 20)", rec.li("Keys") + [
            "Read at build: `.dockerignore` has `**/.env`, `**/.env.*` and `**/*.key`; the `trial` job's second "
            "step is \"" + TRIAL_STEPS[1] + "\". PLAN.md, phase 16: " + q(PLAN_GITHUB) + "."], "red",
         {"status": "built"}),
        ("Ollama and tablebases (ADR 20)", rec.li("Ollama and tablebases") + [
            on("B5") + " draws `ACE_OLLAMA_URL` beside the other provider settings."], "green", {"status": "built"}),
        ("Stockfish, the other points (ADR 20)", sf[2:] + [
            "ADR 8 and its amendment are drawn whole on " + on("H3") + "."], "blue", {"status": "built"}),
    ]) + 40

    # ================================================================================== picture 3: publishing
    y = band(c, X0, y, "From a tag to a published image (ADR 20, Publishing): run for `app-v" + PUBLISHED + "`, `app-v"
             + SECOND + "`, `app-v" + THIRD + "`, `app-v" + FOURTH + "`, `app-v" + "`, `app-v".join(SAME_APP)
             + "`, `app-v" + FIFTH + "`, `app-v" + BEFORE_SIXTH + "`, `app-v" + SIXTH + "`, `app-v" + BEFORE_SEVENTH
             + "`, `app-v" + SEVENTH + "` and `app-v" + LATEST + "`",
             status="tried", extra="2026.12.31")
    y += c.para(X0, y, WW, "The jobs and steps are read from `.github/workflows/image.yml` and `image-trial.yml` "
                "when this is built. **It has published twelve times**, as the plan says: PLAN.md, phase 16, ticks "
                + q(PLAN_PUBLISHED) + "; phase 17 ticks " + q(records.plain(PLAN_PUBLISHED_2[6:])) + "; phase 18 ticks "
                + q(records.plain(PLAN_PUBLISHED_3[6:])) + "; phase 17 also ticks "
                + q(records.plain(PLAN_PUBLISHED_4[6:])) + "; phase 19 ticks " + q(records.plain(PLAN_PUBLISHED_5[6:]))
                + "; phase 20 ticks " + q(records.plain(PLAN_PUBLISHED_6[6:]))
                + "; phase 21 ticks " + q(records.plain(PLAN_PUBLISHED_7[6:]))
                + "; phase 22 ticks " + q(records.plain(PLAN_PUBLISHED_8[6:]))
                + ". The diagram reads no tag, no run and no registry; **tried** on each card is that box's word. "
                "**Since ADR 23 a fifth job, `deploy`, follows `publish`** and calls `deploy.yml` (read at build), "
                "which deploys the published version to the hosted copy after an approval. The first five tags "
                "did not have it. It is **tried**, as the plan's record: PLAN.md, phase 19, ticks "
                + q(records.plain(PLAN_TAG_DEPLOY[6:])) + ". The job is not drawn below, and no diagram draws "
                "ADR 23 whole.",
                14, "muted") + 14
    pub = rec.li("Publishing")
    pspecs = [
        ("1 · The custodian pushes a tag", [pub[1], pub[7]], "grey", {"status": "tried"}),
        ("2 · `tag`: the tag is checked", [
            "Read at build: the step \"" + IMAGE_STEPS[0] + "\". It stops unless the tag is `app-vMAJOR.MINOR.PATCH`, "
            "annotated, with a message, on `main`, pushed by the custodian, and the version `backend/pyproject.toml` "
            f"states, now `{VERSION}`.",
            "Rulesets 04 and 05, read at build: each targets tags and includes `~ALL`; 04 forbids `update` and "
            "`deletion`, 05 limits `creation`."], "violet", {"status": "tried"}),
        ("3 · `amd64`, `arm64`: built and tried", [pub[3],
            "Read at build: both jobs call `image-trial.yml`, on `ubuntu-24.04` and `ubuntu-24.04-arm`, with "
            "`push: true`. Its last step is \"" + TRIAL_STEPS[-1] + "\".", pub[2]], "teal", {"status": "tried"}),
        ("4 · `publish`: one name, and a statement", [pub[4], pub[6],
            "Read at build: the steps \"" + IMAGE_STEPS[1] + "\" and \"" + IMAGE_STEPS[2] + "\"; the names are "
            "`$IMAGE:$VERSION` and `$IMAGE:sha-$GITHUB_SHA`."], "blue", {"status": "tried"}),
        ("5 · The package is public", [pub[8], pub[0]], "grey", {"status": "tried"}),
    ]
    pw = (WW - 4 * 56) / 5
    ph = max(c.card(0, 0, pw, t, b, draw=False, size=S, status=k["status"]) for t, b, _, k in pspecs)
    for i, (t, b, acc, k) in enumerate(pspecs):
        x = X0 + i * (pw + 56)
        c.card(x, y, pw, t, b, accent=acc, h=ph, size=S, **k)
        if i:
            c.arrow([(x - 56, y + 30), (x, y + 30)], "grey")
    y += ph + 16
    y += c.para(X0, y, WW, pub[5] + " (ADR 20, Publishing: This is the app's first release.) ADR 16 and its "
                "amendment are drawn whole on " + on("H3") + ". Read at build: `backend/pyproject.toml` and "
                f"`frontend/package.json` both say `{VERSION}`, and `compose.yaml` names `{IMAGE_NAME}:{LATEST}`. "
                f"**`{LATEST}` is published**, by the last of the plan's eight boxes quoted above, "
                + ("**and it is the tree's version**. " if VERSION == LATEST else
                   f"**and `{VERSION}` is the tree's version, which no record says is published**. ")
                + "README.md: " + q(README_SAID[3])
                + " ADR 21, A deploy: " + q(A21_NEEDS) + f" ADR 20's own command still names `{PUBLISHED}`, the "
                "first release.",
                14.5, "ink") + 40

    # ================================================================================== the checks
    y = band(c, X0, y, "What the trial checks (ADR 20, Checks on GitHub)", status="tried",
             extra="here and on GitHub")
    chk = rec.li("Checks on GitHub")
    y += row_cards(c, X0, y, WW, G, [
        ("Checks on GitHub (ADR 20), and its amendment", chk + rec.p("Checks on GitHub") + ["PLAN.md, Testing: " + q(PLAN_TESTING[2:])], "violet",
         {"status": "tried", "status_extra": "on GitHub, 2026.12.18"}),
        ("The `trial` job's steps (image-trial.yml, read at build)",
         [f"{i}. {s}" for i, s in enumerate(TRIAL_STEPS, 1)] + [
             "`checks.yml` has the jobs " + code_list(JOBS[0][1]) + "; `image` calls this workflow, and so do "
             "`amd64` and `arm64` of `image.yml`.",
             "The second step looks for `uv`, `opa`, `node` and `npm`; the third starts the container with "
             "`--read-only`, `--cap-drop ALL` and `no-new-privileges`; the fourth stops unless the backend left "
             "with status 0.",
             "The fifth is ADR 21's: it starts the image with `ACE_MODE=hosted` and a sign-in service that does not "
             "exist. `/api/v1/session` must say hosted, signed out, and the source at this commit; `settings`, "
             "`logs` and `facts` must answer 401; and a hosted copy with no sign-in settings must not start. "
             "PLAN.md, phase 17, says the published `0.3.0` was tried here \"as a hosted copy that lets nobody "
             "in\"; `image.yml` pushes only what this trial passed (read at build). No record names a run of this "
             "step by itself.",
             "They use " + code_list(USES) + " and no other action: GitHub's own, or this repository's."],
         "teal", {"status": "built", "bullets": False}),
        ("`docker/try_image.py`: what it asks, in order (read at build)",
         [f"{i}. {s}" for i, s in enumerate(TRIAL_CHECKS, 1)] + [
             "The last three run once for each bot: to move, " + code_list(("rules 0", "search 2", "stockfish 1",
                                                                             "stockfish 8"))
             + "; to mate in one, " + code_list(("rules 0", "search 1", "stockfish 8")) + ".",
             "PLAN.md, phase 16: " + q(PLAN_TRIED) + "; " + q(PLAN_GITHUB) + ". " + on("B7") + " draws the bots."],
         "blue", {"status": "tried", "status_extra": "here and on GitHub", "bullets": False}),
        (f"`backend/tests/test_start.py`: {len(START_TESTS)} tests (names read at build)",
         [code_list(START_TESTS), "They need no Docker: they test the address and port, the warning, the allowed "
          "callers, Ollama's address and Stockfish's places. The diagram did not read what they assert."], "green",
         {"status": "tested"}),
    ], widths=None) + 40

    # ================================================================================== the record, the rest
    y = band(c, X0, y, "ADR 20. " + a["title"] + ": the rest of the record, whole", status=a["status"].lower(),
             extra=a["date"].replace("-", "."))
    y += row_cards(c, X0, y, WW, G, [
        ("Context (ADR 20)", body(rec, "Context") + [
            "ADR 21 is now **" + ADR21_STATUS + "**, built, and deployed three times: " + on("B9") + " draws it. Its "
            "hosted copy runs this image, \"named by digest\" (ADR 21, The server)."], "grey", {}),
        ("Consequences (ADR 20)", rec.li("Consequences"), "blue", {}),
        ("Alternatives (ADR 20)", rec.li("Alternatives"), "grey", {"dash": "4 3"}),
    ]) + 30
    items = r["items"]
    y += row_cards(c, X0, y, WW, G, [
        (f"PLAN.md, phase 16: Docker image ({sum(t for t, _ in items)} of {len(items)} boxes ticked)",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + x for t, x in items] + [r["done"]], "amber",
         {"dash": "7 4"}),
        ("What the plan and the README say (PLAN.md; README.md, Run with Docker)",
         ["PLAN.md, Requirements, row 19: \"" + PLAN_REQ19.split(" | ")[1] + "\", ADR 20, phase 16."]
         + [q(s) for s in README_SAID] + [on("B1") + " draws the system and the ways to run it; " + on("H2")
                                          + " draws the plan."], "brown", {}),
        ("Measured, as ADR 20 states it", [q(s) for s in ADR20_MEASURED] + [
            "Each is the record's own sentence. The diagram measured nothing."], "green",
         {"status": "tried", "status_extra": "once, on this computer"}),
        ("Sources (ADR 20)", rec.li("Sources"), "grey", {}),
    ]) + 30
    return c
