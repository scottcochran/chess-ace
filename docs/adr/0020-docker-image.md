# 20. Offer the app as a Docker image

- **Status:** Accepted (2026-12-18)
- **Date:** 2026-12-18

## Context

Running the app from the tree takes five installs: Python 3.13 with uv, Node with npm, Stockfish, OPA to build the policy bundle, and the repository itself. [ADR 1](0001-local-web-app.md) accepted that for one person on one machine.

Three things were fixed to that machine:

- **The address.** The backend listened on `127.0.0.1`, written into `ace/__main__.py`. A container's published port can't reach a program that listens only on the container's own loopback address.
- **Stockfish.** The backend looked on the `PATH` and in Homebrew's folder, and its message said `brew install stockfish`. GitHub's checks already run an older Stockfish from Ubuntu, so two versions are in use.
- **Ollama.** Its preset points at `http://127.0.0.1:11434`. Inside a container that is the container, not the computer.

[ADR 8](0008-licensing.md) said: "The Stockfish and OPA programs are not bundled." An image that holds Stockfish changes that.

A hosted copy ([ADR 21](0021-multi-user-cloud-deployment.md)) needs one thing to deploy. This image is that thing.

## Decision

**Build one image that holds the backend, the built page, the policy bundle and Stockfish. Running from the tree stays as it is; the image is a second way to run the same code.**

### What is in the image

The [`Dockerfile`](../../Dockerfile) has four stages. Only the last is the image.

| Stage | Starts from | Does | Kept in the image |
|---|---|---|---|
| `page` | Node 24 on Debian, slim | `npm ci`, `npm run build` | `frontend/dist` |
| `backend` | Python 3.13 on Debian, slim, with uv from PyPI at a stated version | `uv sync --frozen --no-dev` | `backend/ace` and its libraries, in `backend/.venv` |
| `policies` | The `backend` stage, plus the OPA program at the pinned version | `ace-policies`, which runs the policy tests and then compiles | `build/bundle.tar.gz` |
| `run` | Python 3.13 on Debian, slim | Installs Debian's `stockfish` package; adds a user with no login | Stockfish, and what the other stages kept |

- **Node, npm, uv, OPA, the policies' sources, the tests and the diagrams are not in the image.** OPA is still not needed while the app runs ([ADR 5](0005-opa-policy-per-agent.md)).
- **The folders keep the tree's layout** under `/app`, because the backend finds the page and the bundle by their place beside it.
- **Both base images are named by digest.** OPA is downloaded by [`docker/fetch_opa.py`](../../docker/fetch_opa.py) and refused unless it matches the SHA-256 the Dockerfile states for the processor.
- **The build context is a list of what is let in.** [`.dockerignore`](../../.dockerignore) leaves everything out and then names the files the image is built from, so a new file stays out until it is named.
- **Two processor kinds:** `linux/amd64` and `linux/arm64`, so the image runs on an Apple silicon Mac and on either kind of server.

### How it runs

- **Two new settings, `ACE_HOST` and `ACE_PORT`.** The defaults stay `127.0.0.1` and `8000`. The image sets `ACE_HOST=0.0.0.0`, the only address a published port can reach.
- **Still local only.** The documented commands publish the port on the computer's loopback address alone, and the check of the `Host` and `Origin` headers ([ADR 1](0001-local-web-app.md)) is unchanged:

  ```sh
  docker run --rm -p 127.0.0.1:8000:8000 -v ace-data:/data ghcr.io/scottcochran/chess-ace:0.2.0
  ```

- **The allowed callers follow the port.** Without `ACE_ALLOWED_HOSTS`, the backend answers to `127.0.0.1` and `localhost` at `ACE_PORT`. Publishing the container on another port of the computer needs `ACE_ALLOWED_HOSTS` and `ACE_ALLOWED_ORIGINS` to name it, because the browser sends the computer's port, not the container's.
- **[`compose.yaml`](../../compose.yaml)** holds the same settings, so `docker compose up` is enough.
- **Not root.** The backend runs as user 10001, which has no login. Under `compose.yaml` the image's own files are read-only, every capability is dropped, and only `/data` and `/tmp` can be written.
- **Data** is in `/data` (`ACE_DATA_DIR`): the cache of [ADR 6](0006-analysis-trigger-and-cache.md). Without a volume the cache is lost with the container, and nothing else is.
- **Health:** the image's health check, [`docker/healthcheck.py`](../../docker/healthcheck.py), asks `/api/v1/health` on the container's own port, under a name on the allowed list.
- **Stopping:** the backend is the container's first process, so `docker stop` reaches it and it lets its log readers go ([ADR 18](0018-log-in-the-browser-console.md)). Measured: it stops in half a second with status 0.
- **The log** goes to the container's output, as [ADR 17](0017-console-logging.md) already sends it. `docker logs` shows it.
- **A warning when the backend can be reached from elsewhere.** Run from the tree with `ACE_HOST` set to anything but a loopback address, the backend logs a warning at start. The image sets `ACE_IN_CONTAINER`, which leaves the warning out: there, how the port is published decides who can reach it.

### Keys

- **No key is ever in the image.** `.dockerignore` never lets in `.env` or `*.key`, and GitHub's check looks through the built image for both and for a key in its environment.
- Keys reach the container as they reach the backend now ([ADR 4](0004-model-providers-and-keys.md)): from the environment, or typed into Settings and held in memory. `compose.yaml` reads `.env` beside it, if there is one.

### Ollama and tablebases

- **A new setting, `ACE_OLLAMA_URL`,** replaces the Ollama preset's address. In a container on a Mac or Windows it is `http://host.docker.internal:11434/v1`. It may use plain HTTP to another machine, which the page's custom address may not: this setting is the operator's, not the page's. A value that is not an address is ignored with a warning.
- **Ollama is still treated as this computer's model** wherever it is reached: one call at a time and the longer time limit of ADR 4.
- **Syzygy tables** are mounted as a volume and named with `ACE_SYZYGY`, as now.

### Stockfish

- **Debian's package,** at the version Debian's archive holds for the base image's release. On 2026-12-18 that is Stockfish 17.1.
- **The backend also looks in `/usr/games`,** where Debian and Ubuntu put it and which is not always on the `PATH`.
- **The message when Stockfish is missing** no longer assumes Homebrew. It gives the install command for the system it is on and names `ACE_STOCKFISH`.
- **ADR 8 is amended:** Stockfish is bundled in the image and still not in the repository. The image is GPL-3.0-or-later work plus a GPL-3.0 program. Its labels give the address of this repository, the commit it was built from, and Debian's source for Stockfish.

### Publishing

- **Where:** GitHub's container registry, `ghcr.io/scottcochran/chess-ace`, public, as the repository is ([ADR 16](0016-public-repository-and-ci.md)).
- **When:** a pushed tag `app-vMAJOR.MINOR.PATCH`, annotated, on `main` and the custodian's, as the diagram tags are. [`image.yml`](../../.github/workflows/image.yml) also refuses a tag whose version is not the one `backend/pyproject.toml` states.
- **Names:** the version, such as `0.2.0`, and `sha-` with the commit. There is no `latest`. Each processor's image is first pushed as `0.2.0-amd64` or `0.2.0-arm64`, and the two are then joined under the version.
- **Each processor's image is built on a runner of that kind and tried before it is pushed.** What is published is what passed. The building and trying is one workflow, [`image-trial.yml`](../../.github/workflows/image-trial.yml), which `checks.yml` and `image.yml` both call.
- **A version is published once.** The workflow stops if the name is already in the registry.
- **This is the app's first release.** ADR 16 said "The app has no release: it is run from the tree." That sentence is amended. The first is `app-v0.2.0`, and `pyproject.toml` and `package.json` now say 0.2.0.
- **Each image carries a signed statement of what built it** (GitHub's build provenance), so a digest can be traced to a commit and a workflow run.
- **Tag rules:** rulesets 04 and 05 already cover every tag, so an `app-v` tag can't be moved or deleted, and only the custodian creates one.
- **The package is public.** GitHub can make a new package private, which the custodian would then change in the package's settings. After the first publish, on 2026-12-18, `0.2.0` could be fetched without signing in.

### Checks on GitHub

- **On every push and pull request,** the `image` job of `checks.yml` builds the image for `linux/amd64` and tries it with [`docker/try_image.py`](../../docker/try_image.py): health answers, the page is served, another website is refused, the facts for the starting position arrive with Stockfish's lines, a policy allows and a policy denies, the rules bot, the search bot and Stockfish at levels 1 and 8 each move, and each finds a mate in one.
- **The container is started as `compose.yaml` starts it,** and the job checks that it runs as its own user, that `/app` can't be written, that the cache is in `/data`, that the health check passes and that it stops with status 0.
- **The job also checks what is not there:** no key file, no key in the environment, and no uv, OPA, Node or npm.
- **The trial runs with no key** and makes no model call.
- **Nothing is pushed** except by `image.yml`, on a tag.
- **GitHub-owned actions only,** as the repository requires. Docker is driven by its own commands.

**Amended by [ADR 21](0021-multi-user-cloud-deployment.md):** the image is told the commit it was built from, `ACE_REVISION`, so a hosted copy's page can link to its source. The trial on GitHub also starts the image as a hosted copy and checks that nobody gets in without a sign-in, and that it does not start without its sign-in settings.

## Consequences

- One command runs the app on any computer with Docker. Python, Node, Stockfish and OPA need not be installed.
- The same Stockfish runs wherever the image runs. The tree still uses whichever Stockfish the computer has, so the tests keep covering more than one version.
- The image is large: 544 MB unpacked for `linux/arm64`, measured on 2026-12-18. Python, the libraries and Stockfish with its network make up most of it.
- The backend can now be told to listen on every address. Outside a container that exposes it to the network with nothing but the header check in front, which is why it warns.
- Pinned digests go stale. Dependabot proposes each base image's new digest once a month ([`.github/dependabot.yml`](../../.github/dependabot.yml)).
- Stockfish's package is not pinned beyond Debian's release, so two builds of one commit can differ by a Debian update to it.
- The checks on GitHub take longer: the image is built on every push.
- An image is something handed to other people. Under the GPL they must be able to get the source, which the labels and the public repository provide. This is a summary, not legal advice, as in ADR 8.
- `docker run --env-file` does not remove quotes around a value, and the backend's own reading of `.env` does. A key written with quotes works from the tree and under `docker compose`, and not with `--env-file`. The README says so.

## Alternatives

- **Three containers** (page, backend, Stockfish): the usual shape for separate services. Stockfish is a program the backend starts and talks to over a pipe, and the backend already serves the page. Splitting them adds a network protocol and gains nothing for one user.
- **Stockfish's own release, pinned by checksum:** a known version, the same on both processor kinds only if two downloads are pinned. More to maintain; worth changing to if Debian's version plays the bot's levels badly.
- **Build Stockfish from source in the image:** the cleanest answer to the GPL, and the slowest build.
- **OPA in the image, building the bundle at start:** lets a mounted `policies/` folder be changed without a rebuild. It puts a build tool and a failure at startup into every run. Someone changing policies works in the tree.
- **A distroless or Alpine base:** smaller. Stockfish and the Wasm library are built for glibc, and Alpine would mean building both.
- **Docker Hub:** a second account and its pull limits. GitHub's registry uses the repository's own permissions.
- **Docker's own actions for building and signing in:** the usual way, and not allowed by the repository's rule on actions.
- **Emulate the second processor on one runner:** needs an emulator installed by a third-party action, and builds several times slower. GitHub offers runners of both kinds.
- **No image; a script that installs everything:** still five installs, on a system the script must guess.

## Sources

- [Docker: multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [GitHub: working with the container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
- [GitHub: artifact attestations](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations)
- [Debian: the `stockfish` package](https://packages.debian.org/stockfish)
