# 21. Host a copy for invited users, described with OpenTofu

- **Status:** Accepted (2026-12-18)
- **Date:** 2026-12-18

## Context

[ADR 1](0001-local-web-app.md) built the app for one person on one machine and said: "Hosting the app later would need new decisions on accounts, key storage and cost." This record makes them.

The backend assumes one user in six places:

| What | The local app | With several users |
|---|---|---|
| Provider, model and keys | One `Settings` object for the whole backend ([ADR 4](0004-model-providers-and-keys.md)) | A key one person types would pay for everyone's analysis |
| Keys in `.env` | Read at start, used for every request | The operator would pay for every user. Mammouth's terms restrict offering its service to third parties |
| Custom address and Ollama | The backend calls any address the page gives it, HTTPS or local | A user could make the server call addresses inside the cloud account, such as the one that hands out the server's credentials |
| The log stream ([ADR 18](0018-log-in-the-browser-console.md)) | Any page may read every line | One user would read every other user's requests |
| Stockfish | One process for analysis and one for the bot, one request at a time ([ADR 2](0002-engine-grounded-facts.md), [ADR 19](0019-bot-opponent.md)) | Everyone waits in one line, and nothing stops one user filling it |
| Who may call | Only pages on this computer | Anyone who can reach the address |

Three things already fit:

- **The cache** ([ADR 6](0006-analysis-trigger-and-cache.md)) holds positions and commentary, never keys or names.
- **Games, layout and the checklist** are kept in the browser. The backend stores nothing about a user.
- **Requests to Lichess** already go one at a time ([ADR 9](0009-lichess-readiness.md), [ADR 14](0014-optional-reference-cards.md)).

[ADR 20](0020-docker-image.md) provides the image, and the `ACE_HOST` setting that lets it be reached. [ADR 8](0008-licensing.md) says to get advice before hosting the app.

**OpenTofu** is the open-source continuation of Terraform, kept by the Linux Foundation under the MPL-2.0 licence. It reads the same language and the same providers, and it can encrypt its own state file, which Terraform cannot.

## Decision

**Add a hosted mode to the backend, and run one copy of the image on one small AWS server for people who have been invited. Describe everything in the AWS account with OpenTofu. The local app is unchanged.**

**Built, and deployed three times.** The hosted mode is tested with a pretend sign-in provider, and the published image starts as a hosted copy that lets nobody in. The description in [`deploy/`](../../deploy/README.md) was applied to an AWS account on 2026-12-19, the operator signed in through Cognito, and it was taken down the same day. It ran without its alarm, which the account's organisation refused. It was applied again on 2026-12-21 with `app-v0.4.1`, and on 2026-12-22 with `app-v0.4.2` and the heartbeat alarm.

### Hosted mode

`ACE_MODE=hosted` turns it on. The default, `local`, is the app as it was. In hosted mode:

| Area | Rule |
|---|---|
| Sign-in | Every address under `/api/v1` except health and `session` needs a signed-in user, and answers 401 without one. The page asks `session` first and shows the sign-in page until there is one |
| Settings | Provider and model are kept for each user |
| Keys | Each user types their own. A key is held in memory, under that user, and is gone when the backend restarts or the user's last session ends, by signing out or by running out. A session that runs out is noticed within a minute |
| The operator's keys | Not read. If the environment holds a provider key, the backend logs a warning that names it and ignores it |
| Custom address, Ollama | Not offered, and refused if asked for |
| Log stream | Refused with 403. The setting is not shown |
| Clear the cache | Refused with 403, and not shown. The cache is everyone's |
| Log level | `TRACE` is refused, because it prints prompts and chat text: the backend uses `DEBUG` and says so. Lines carry `u:` and a short hash of the user, never the email address |
| Health in the log | Logged at `DEBUG`: the server's heartbeat asks it once a minute |
| Limits | One analysis, one chat question and one bot move at a time for each user, and 360 requests a minute (`ACE_REQUESTS_PER_MINUTE`). Over either, status 429 with `Retry-After`. For the board's, the facts' and the bot's requests the page waits that long and asks again, three times at most. Amended 2026-12-21: the ceiling was 120, and a quick game against the rules bot on the hosted copy reached it and was stopped |
| Stockfish | A pool of processes for analysis and a pool for the bot. A request waits for a free one and gives it back however it ends |
| Lichess | One line for all users, as it already was. A 429 from Lichess pauses it for a minute for everyone |
| Source | The page's footer and the sign-in page link to this repository at the commit the image was built from |

- **A policy decides which providers a mode offers.** `config/data.json` gains `modes`, with the providers of `local` and of `hosted`. Every check made before a model call is now told the mode, and the shared rule `model_allowed` needs the provider to be one the mode offers. An input that states no mode, or one the config does not define, is denied ([ADR 5](0005-opa-policy-per-agent.md)). The backend's own list of what it offers is compared with the policy's by a test.
- **The cache stays shared.** A user who asks about a position another has analyzed, with the same model, gets the saved text at no cost. The cache does not record who asked.
- **A hosted copy that lacks a sign-in setting does not start.** It never runs open.
- **The pools are sized from the server's processors:** all but one for analysis, and one for the bot, unless `ACE_ENGINES` and `ACE_BOT_ENGINES` say otherwise. On the two-processor server that is one of each, as the local app has. The pools matter on a larger server.
- **A place that is never given back frees itself after five minutes,** so a dropped request cannot lock a user out.
- **Facts are not held to one at a time.** The page asks for them on every move. They count toward the minute's ceiling and wait for a free engine.

### Sign-in

- **OpenID Connect, with Amazon Cognito as the provider.** People are invited by email address; nobody can sign themselves up.
- **The backend does the sign-in exchange,** the authorization code flow with PKCE, a state and a nonce, and gives the browser a session cookie: `__Host-ace_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, eight hours. No token is kept in the page.
- **The reply must come back to the browser that began.** A second short-lived cookie holds the state, so a finished sign-in can't be handed to someone else's browser. A sign-in can be finished once.
- **The ID token's signature is not checked.** The backend receives it straight from the provider's token endpoint over TLS, which OpenID Connect Core (3.1.3.7) accepts in place of the signature for this flow. Its issuer, audience, expiry and nonce are checked. This keeps a cryptography library out of the backend.
- **Sessions are held in memory.** A restart signs everyone out.
- **Signing out is a `POST`,** so another website can't do it, and then sends the browser to Cognito's own sign-out page.
- **Requests that change something must come from the app's own page.** The check of the `Origin` header ([ADR 1](0001-local-web-app.md)) stays, with the hosted address on its list.
- **The provider is a setting,** four values that must be there: `ACE_OIDC_ISSUER`, `ACE_OIDC_CLIENT_ID`, `ACE_OIDC_CLIENT_SECRET`, and the copy's own address, `ACE_PUBLIC_URL`. A fifth, `ACE_OIDC_SIGNED_OUT_URL`, is optional: the provider's own sign-out page. Another OpenID Connect provider needs no code.
- **The sign-in page says what the server sees:** positions and questions pass through it, the key is held in memory, and saved commentary is shared without a name.

### The server

| Part | Choice |
|---|---|
| Machine | One EC2 instance, ARM, `t4g.small`: two processors and 2 GB to start. Sized again after a trial with real users |
| System | Amazon Linux 2023, the newest image. A new one replaces the server at the next apply |
| Programs | Docker with two containers under systemd: the image of ADR 20, named by digest, and Caddy in front of it, also by digest |
| HTTPS | Caddy gets and renews a Let's Encrypt certificate for the app's name, and keeps it on the data disk. Port 80 only redirects |
| Open ports | 80 and 443 inward, 443 outward. No SSH: the operator connects through AWS Systems Manager |
| Disk | The system disk, and a second encrypted disk for the cache and the certificate that outlives the machine and can't be destroyed without an edit |
| Secret | The sign-in client's secret is in Parameter Store. The start script reads it once into a file only root can read |
| Credentials | The machine's role may write its log, read that one secret and report its heartbeat. Its metadata service needs a session token and answers one hop only, so a container can't reach it |
| Containers | Their own files read-only, capabilities dropped, as `compose.yaml` runs the image locally |
| Log | The containers' output goes to CloudWatch Logs, encrypted, kept 30 days |
| Updates | The machine is never changed in place. A new image digest, a new system image or a new start script replaces it |

### The name

**The operator brings a domain name in a Route 53 hosted zone of the same account.** OpenTofu adds one name to it and does not register a domain or create a zone. This settles the question the proposal left open.

### What OpenTofu describes

Everything above, in [`deploy/`](../../deploy/README.md):

- the network, the firewall rules, the instance, its role and its two disks
- the Cognito user pool, its sign-in page and the app's client
- the name in Route 53 pointing at the instance's fixed address
- the log group, and an alarm that emails the operator. Once a minute the server asks `/api/v1/health` through Caddy, under the app's name, and reports the answer to CloudWatch as a heartbeat; the alarm fires after three minutes of bad answers or of silence. Amended 2026-12-22: the alarm first watched a Route 53 health check, whose metric exists in `us-east-1` only, and the account's organisation refused its topic there. Everything is now in the copy's own region
- a monthly budget with an email at 80%

And how it is kept:

- **State** is in an S3 bucket with versions kept, encrypted by OpenTofu with a KMS key before it leaves the computer. OpenTofu refuses a state or a plan that is not encrypted. The lock is in the same bucket.
- **The bucket and that key are made once** by a small configuration of their own, `deploy/bootstrap`, because the main one needs them to start.
- **Versions are held:** the files name a range for OpenTofu (1.13) and for the AWS provider (6), the two committed lock files fix the provider exactly, and GitHub's check runs one stated OpenTofu.
- **Nothing private is committed.** The name, the operator's email address and the account's identifiers are in `terraform.tfvars` and `backend.hcl`, which git ignores. Examples of both are committed.
- **Users are not in OpenTofu.** The operator invites them in Cognito, so no email address is in the repository or the state.
- **The operator applies changes from their own computer.** GitHub has no access to the AWS account.
- **GitHub checks the description** on every push, in a fourth job, `deploy`: formatting, `tofu validate`, that no private file is committed, and a scan by Trivy that fails on a finding rated HIGH or CRITICAL. Three kinds of finding are marked as intended, each with its reason. None of this needs the account.

### A deploy

1. Tag `app-vX.Y.Z`. GitHub builds and publishes the image (ADR 20). Hosted mode needs 0.3.0 or later.
2. Put the image's digest in the variables file.
3. `tofu plan`, read it, `tofu apply`.
4. The instance is replaced. The app is away for a few minutes, and users sign in and enter their keys again.
5. Going back is the same steps with the old digest.

**Amended by [ADR 23](0023-deploy-from-github.md):** GitHub can deploy a published release, after the custodian approves it. It signs in as a role that can replace the server and nothing else, so "GitHub has no access to the AWS account" no longer holds for a new image. Every other change to the description is still applied from the operator's computer, and the steps above are still how to deploy by hand.

## Consequences

- People can use the app with a browser and a key of their own, and nothing installed.
- **The operator pays for the server, not for models.** A rough figure is $20 to $25 a month: the instance about $12, its address $4, the disks $3, two keys $2, the heartbeat's metric, the alarm and the name about $1. Cognito costs nothing at this size. These have not been checked against AWS's price pages.
- **A user's key passes through the server.** It is in memory, hidden from the log as before, and never written to disk. Someone who took over the server while a user was signed in could read it. The page says so beside the key box.
- **The server sees positions and chat questions,** and sends them to the provider the user chose, under the user's key. The cache keeps the commentary.
- **Every deploy signs everyone out and drops their keys.** That is the price of storing nothing. It gets irritating if deploys are frequent.
- **One server is one point of failure.** If it stops, the app is away until the alarm is read and the instance replaced. Nothing is lost but the wait, because nothing but the cache is stored.
- **It does not grow past one server.** Sessions, keys and the limits are in one process's memory. A second copy would need them shared, which is a later decision.
- **Stockfish is the cost that grows with users.** Two processors serve a handful of people analyzing at once. The search bot at depth 3 takes up to a second of processor time for each move.
- **All requests to Lichess come from one address.** Many users importing games share one line and one limit.
- **Local-model use is local only.** A hosted user can't use Ollama.
- **Hosting is distribution of the page.** The source link meets Chessground's condition that a site's users can get the source. This is a summary, not legal advice.
- **A hosted engine can be misused** to get help in a live game elsewhere, as any engine can. The limits slow it and do not prevent it.
- **Removing someone in Cognito does not end their session here.** It lasts up to eight hours, or until the next deploy.
- **The alarm sees less than a check from outside.** It sees the app, Caddy, the certificate and the server stop. It does not see the name pointing elsewhere or the network refusing visitors. Its topic is encrypted with the copy's key.
- **The budget counts only once the project's tag is turned on in Billing,** by hand.
- **Records amended:** ADR 1 (who may call), ADR 4 (keys for each user, providers by mode), ADR 5 (the mode in every check before a call), ADR 6 (the clear button), ADR 16 (a fourth job in the checks), ADR 17 and ADR 18 (the level, the user's hash and the stream on a hosted copy), ADR 19 (the bot's Stockfish as a pool) and ADR 20 (the commit in the image, and the trial as a hosted copy).
- **Not yet done:** two people using it at once; checking that the **Open in ACE** bookmark ([ADR 13](0013-open-in-ace.md)) made on the hosted page opens the hosted page.
- **Done since:** Trivy first ran on GitHub on 2026-12-18 and found no HIGH or CRITICAL mistake in the description. `app-v0.3.0`, the first image with the hosted mode, was published the same day. On 2026-12-19 the description was applied in `us-east-2` under a name delegated to Route 53: the page answered over HTTPS, the operator signed in through Cognito in a real browser, and the copy was taken down the same day. On 2026-12-21 it was applied again with `app-v0.4.1`: signed out, the page answered over HTTPS as `v0.4.1` and refused settings and logs, and the operator signed in and used it. On 2026-12-22 it was applied a third time, with `app-v0.4.2` and the heartbeat alarm: the alarm read OK, and when the operator set it off by hand both of its emails arrived.
- **What the first apply found:** AWS refused a security group rule whose description held an apostrophe, which is fixed. The account's organisation refused the alarm's SNS topic in `us-east-1`, where Route 53 reports its health checks, so the alarm was never made. And `tofu destroy` stops on the protected data disk, and on the user pool's deletion protection; [`deploy/README.md`](../../deploy/README.md) now says how to take a copy down.
- **Tests:** two signed-in users never see each other's key, provider or model; a signed-out request is refused at every address; a token for another sign-in, client or issuer signs nobody in; the custom address, Ollama, the log stream and the clear button are refused; the limits answer 429; the pools hand out and take back engines when a request is dropped or fails.

## Alternatives

**How it is described**

- **Terraform:** the same language. Its licence changed in 2023 to one that is not open source, which sits badly in a GPL repository, and it does not encrypt its state.
- **AWS CDK or CloudFormation:** good on AWS, and tied to it. OpenTofu's description could be moved to another cloud by rewriting the resources, not the method.
- **By hand in the console:** quickest once, and nobody can say afterwards what was set.

**What it runs on**

- **ECS on Fargate behind a load balancer:** no machine to replace, and AWS manages the certificate. The load balancer alone costs about as much as this whole server, and one container gains nothing from it. The right move when one server is no longer enough.
- **A service that stops when idle** (Lambda, or Cloud Run on Google): cheap when quiet. Sessions and keys in memory would vanish between visits, analysis streams for many seconds, and Stockfish wants a warm process.
- **Kubernetes:** far more than one container needs.
- **A cheaper host** (a small server at Hetzner or similar): about a third of the price, and OpenTofu has providers for them. Sign-in, the log, alarms and secrets would each need something added.

**Who signs in, and keys**

- **Open sign-up:** anyone could spend the server's processors. Invitations keep the cost and the audience known.
- **Sign in with GitHub or Google only:** nothing to manage, but no way to invite a person without also accepting everyone.
- **A proxy in front that does the sign-in:** less code in the backend, but the backend must still know who the user is to keep their key apart.
- **Keys stored, encrypted with KMS:** users would not re-enter keys after a deploy. The server would then hold every user's key at rest, and a database, backups and deletion on request come with it. Worth doing only if re-entering proves a real nuisance.
- **Keys kept in the browser and sent with each request:** nothing held on the server between requests, but the key is then readable by any script in the page, which ADR 4 ruled out.
- **The operator's key for everyone:** simplest for users. The operator pays without limit, and Mammouth's terms restrict it.

## Sources

- [OpenTofu: state and plan encryption](https://opentofu.org/docs/language/state/encryption/)
- [OpenTofu: the S3 backend](https://opentofu.org/docs/language/settings/backends/s3/)
- [Amazon Cognito: user pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools.html)
- [Amazon EC2: the instance metadata service](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html)
- [Caddy: automatic HTTPS](https://caddyserver.com/docs/automatic-https)
- [Mammouth terms](https://info.mammouth.ai/docs/terms-of-service/)
- [Lichess API tips](https://lichess.org/page/api-tips)
