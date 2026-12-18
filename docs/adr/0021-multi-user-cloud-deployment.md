# 21. Host a copy for invited users, described with OpenTofu

- **Status:** Proposed
- **Date:** 2026-12-18

## Context

[ADR 1](0001-local-web-app.md) built the app for one person on one machine and said: "Hosting the app later would need new decisions on accounts, key storage and cost." This record makes them.

The backend assumes one user in six places:

| What | Today | With several users |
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

### Hosted mode

`ACE_MODE=hosted` turns it on. The default, `local`, is the app as it is now. In hosted mode:

| Area | Rule |
|---|---|
| Sign-in | Every address under `/api/v1` except health needs a signed-in user. The page shows **Sign in** until there is one |
| Settings | Provider and model are kept for each user |
| Keys | Each user types their own. A key is held in memory, under that user, and is gone when the backend restarts or the user signs out |
| The operator's keys | Not read. If `.env` or the environment holds a provider key, the backend logs a warning and ignores it |
| Custom address, Ollama | Not offered, and refused if asked for |
| Log stream | Refused. The setting is not shown |
| Log level | `TRACE` is refused, because it prints prompts and chat text. Lines carry a short hash of the user, never the email address |
| Clear the cache | Not shown. The cache is everyone's |
| Limits | One analysis, one chat question and one bot move at a time for each user, and a ceiling on requests each minute. Over it, status 429 with the wait |
| Stockfish | A pool of processes for analysis and a pool for the bot, sized from the server's processors. A request waits for a free one |
| Lichess | One line for all users. A 429 from Lichess pauses it for a minute for everyone |
| Source | The page's footer links to this repository at the commit the image was built from |

- **A policy decides what hosted mode offers.** `config/data.json` gains the list of providers allowed in each mode, and every `pre` policy checks it. So the rule is in the bundle, tested, and drawn with the others ([ADR 5](0005-opa-policy-per-agent.md)).
- **The cache stays shared.** A user who asks about a position another has analyzed, with the same model, gets the saved text at no cost. The cache does not record who asked.

### Sign-in

- **OpenID Connect, with Amazon Cognito as the provider.** People are invited by email address; nobody can sign themselves up.
- **The backend does the sign-in exchange** and gives the browser a session cookie: `HttpOnly`, `Secure`, `SameSite=Lax`, eight hours. No token is kept in the page.
- **Sessions are held in memory.** A restart signs everyone out.
- **Requests that change something must come from the app's own page.** The check of the `Origin` header ([ADR 1](0001-local-web-app.md)) stays, with the hosted address on its list.
- **The provider is a setting,** three values: issuer, client and secret. Another OpenID Connect provider needs no code.

### The server

| Part | Choice |
|---|---|
| Machine | One EC2 instance, ARM, two processors and 2 GB to start. Sized again after a trial with real users |
| Programs | Docker with two containers: the image of ADR 20, pinned by digest, and Caddy in front of it |
| HTTPS | Caddy gets and renews a Let's Encrypt certificate for the app's name. Port 80 only redirects |
| Open ports | 80 and 443. No SSH: the operator connects through AWS Systems Manager |
| Disk | The system disk, and a second encrypted disk for `/data` that outlives the machine |
| Credentials | The machine's role may write its log and read one secret, the sign-in client's. Its metadata service needs a session token and can't be reached from a container |
| Log | The containers' output goes to CloudWatch Logs, kept 30 days |
| Updates | The machine is never changed in place. A new image digest, or a new system image, replaces it |

### What OpenTofu describes

Everything above, in a `deploy/` folder:

- the network, the firewall rule, the instance, its role and its two disks
- the Cognito user pool and the app's client
- the name in Route 53 pointing at the instance's fixed address
- the log group, and an alarm on the health check that emails the operator
- a monthly budget with an email at 80%

And how it is kept:

- **State** is in an S3 bucket with versions kept, encrypted by OpenTofu with a KMS key before it leaves the computer. The lock is in the same bucket.
- **Versions are pinned:** OpenTofu, the AWS provider, and the provider lock file is committed.
- **Nothing private is committed.** The name, the operator's email address and the account number are in a `*.tfvars` file that git ignores. An example file is committed.
- **Users are not in OpenTofu.** The operator invites them in Cognito, so no email address is in the repository or the state.
- **The operator applies changes from their own computer.** GitHub has no access to the AWS account.
- **GitHub checks the description** on every push: formatting, `tofu validate`, and a scan for known mistakes such as an open port or an unencrypted disk. None of them needs the account.

### A deploy

1. Tag `app-vX.Y.Z`. GitHub builds and publishes the image (ADR 20).
2. Put the image's digest in the variables file.
3. `tofu plan`, read it, `tofu apply`.
4. The instance is replaced. The app is away for about two minutes, and users sign in and enter their keys again.
5. Going back is the same steps with the old digest.

## Consequences

- People can use the app with a browser and a key of their own, and nothing installed.
- **The operator pays for the server, not for models.** A rough figure is $20 a month: the instance about $12, its address $4, the disks $3, the key and the name $1.50. Cognito costs nothing at this size. These are to be checked against AWS's price pages before this record is accepted.
- **A user's key passes through the server.** It is in memory, hidden from the log as now, and never written to disk. Someone who took over the server while a user was signed in could read it. The page says so beside the key box.
- **The server sees positions and chat questions,** and sends them to the provider the user chose, under the user's key. The cache keeps the commentary. A short privacy note on the sign-in page says this.
- **Every deploy signs everyone out and drops their keys.** That is the price of storing nothing. It gets irritating if deploys are frequent.
- **One server is one point of failure.** If it stops, the app is away until the alarm is read and the instance replaced. Nothing is lost but the wait, because nothing but the cache is stored.
- **It does not grow past one server.** Sessions, keys and the limits are in one process's memory. A second copy would need them shared, which is a later decision.
- **Stockfish is the cost that grows with users.** Two processors serve a handful of people analyzing at once. The search bot at depth 3 takes up to a second of processor time for each move.
- **All requests to Lichess come from one address.** Many users importing games share one line and one limit.
- **Local-model use is local only.** A hosted user can't use Ollama.
- **Hosting is distribution of the page.** The footer link meets Chessground's condition that a site's users can get the source. This is a summary, not legal advice.
- **A hosted engine can be misused** to get help in a live game elsewhere, as any engine can. The limits slow it and do not prevent it.
- **Records amended when this is built:** ADR 1 (who may call), ADR 4 (keys for each user, presets by mode), ADR 6 (the clear button), ADR 17 and ADR 18 (the level and the stream in hosted mode).
- **To check when building:** that the **Open in ACE** bookmark ([ADR 13](0013-open-in-ace.md)) made on the hosted page opens the hosted page, and what it does for someone not signed in.
- **Tests:** two signed-in users never see each other's key, provider or model; a signed-out request is refused at every address; the custom address and the log stream are refused; the limits answer 429; the pools hand out and take back engines when a request is dropped.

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

## Open questions

Four were answered on 2026-12-18, each as proposed: AWS; tens of invited people, not the public; keys in memory only; and OpenTofu applied from the operator's computer only.

One is open:

1. **A name for it.** Let's Encrypt needs a domain name you control. Do you have one, or should OpenTofu register one?

## Sources

- [OpenTofu: state and plan encryption](https://opentofu.org/docs/language/state/encryption/)
- [OpenTofu: the S3 backend](https://opentofu.org/docs/language/settings/backends/s3/)
- [Amazon Cognito: user pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools.html)
- [Amazon EC2: the instance metadata service](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html)
- [Caddy: automatic HTTPS](https://caddyserver.com/docs/automatic-https)
- [Mammouth terms](https://info.mammouth.ai/docs/terms-of-service/)
- [Lichess API tips](https://lichess.org/page/api-tips)
