# Host a copy for invited users

This folder describes one small AWS server that runs the ACE chess tutor for people you invite ([ADR 21](../docs/adr/0021-multi-user-cloud-deployment.md)). It is written for [OpenTofu](https://opentofu.org/) 1.13 or later.

**It costs money.** Applying it creates a server, an address, two disks, two keys and an alarm: $20 to $25 a month, by an estimate that has not been checked against AWS's price pages. Taking it down removes all but the data disk and the user pool, which are protected: see [Take it down](#take-it-down).

**It has been applied three times.** The first time was on 2026-12-19, in `us-east-2`. The page answered over HTTPS, the operator signed in through Cognito, and it was taken down the same day. The second was on 2026-12-21, with version 0.4.1, and the operator signed in and used it. Two things went wrong the first time. A rule's description held a character AWS refuses, which is fixed. And the account's organisation refused the alarm's topic in `us-east-1`, so that copy ran without an alarm. The alarm has since moved to the copy's own region: see step 4. The third apply, on 2026-12-22 with version 0.4.2, made that alarm, and when it was set off by hand both of its emails arrived. GitHub scans the description on every push.

## What you need

- An AWS account, and credentials for it on this computer with the rights to create what is listed below. If they are under a named profile, set `AWS_PROFILE` first.
- A name in a public Route 53 hosted zone of that account, such as `ace.example.org`. The server gets one address record there. See [A name from a domain kept elsewhere](#a-name-from-a-domain-kept-elsewhere) if your domain's DNS is not at Route 53.
- OpenTofu and the AWS CLI.
- A published image of the app, version 0.3.0 or later ([ADR 20](../docs/adr/0020-docker-image.md)). Earlier versions have no hosted mode.

## What it makes

| Part | What |
|---|---|
| Network | A network of its own with one public subnet. Ports 80 and 443 are open; there is no SSH |
| Server | One ARM instance (`t4g.small`), replaced whole on every change, with a fixed address |
| Programs | Two containers under systemd: the app's image by digest, and Caddy, which gets the certificate |
| Disks | The system disk, and a data disk for the cache and the certificate that outlives the server. Both encrypted |
| Sign-in | A Cognito user pool that only you can add people to, and its client |
| Secret | The client's secret in Parameter Store. The server's role can read that and nothing else |
| Watching | The log in CloudWatch for 30 days, an alarm by email when the server stops reporting that the app answers, and a monthly budget |

## The first time

1. **Make the place for the state.** Once:

   ```sh
   cd deploy/bootstrap
   tofu init
   tofu apply -var region=us-east-2
   ```

   Keep the `terraform.tfstate` file it writes beside itself. It holds no secret. It prints two outputs, `bucket` and `state_key`, which step 2 needs.

2. **Write the two files git ignores**, from their examples, with the outputs of step 1 and your own values:

   ```sh
   cd ..
   cp backend.hcl.example backend.hcl
   cp terraform.tfvars.example terraform.tfvars
   ```

   `backend.hcl` takes the bucket and the region. `terraform.tfvars` takes the region, the state's key, the name, its zone's ID, a prefix for the sign-in page's address, your email address, and the image. `tofu init` reads the region and the key from it, so write both files before step 3.

   The image is named by digest, never by tag:

   ```sh
   docker buildx imagetools inspect ghcr.io/scottcochran/chess-ace:0.3.0 --format '{{.Manifest.Digest}}'
   ```

3. **Read the plan, then apply it.**

   ```sh
   tofu init -backend-config=backend.hcl
   tofu plan -out ace.tfplan
   tofu apply ace.tfplan
   ```

   The plan makes 31 things. If the apply stops partway, what it made is kept: fix the cause, then plan and apply again.

4. **Confirm the alarm's email, then try the alarm.** AWS sends one message to the operator's address; the alarm stays silent until its link is followed. Everything is in the copy's own region. Once a minute the server asks the app for its health, through Caddy and under the app's name, and reports 1 or 0 to CloudWatch. Three minutes of 0, or of no report, and the alarm emails you; it emails again when the app is back. To see that an email arrives, set the alarm off by hand. It corrects itself within a few minutes:

   ```sh
   aws cloudwatch set-alarm-state --region REGION --alarm-name ace-down --state-value ALARM --state-reason "A try"
   ```

   The alarm sees the app and the server stop. It does not see what only shows from outside, such as the name no longer pointing at the server. Replacing the server sets it off for a few minutes.

5. **Turn on the cost tag**, so the budget counts: in Billing, under Cost allocation tags, activate `project`. It appears there up to a day after the first apply.

6. **Wait a few minutes** for the server to start and Caddy to get its certificate, then open the address. You should see the sign-in page. On the first apply the page answered about four minutes after the server was made.

### A name from a domain kept elsewhere

The domain can stay where it is. Give Route 53 one name under it:

1. Make a public hosted zone for the whole name, such as `ace.example.org`:

   ```sh
   aws route53 create-hosted-zone --name ace.example.org --caller-reference "ace-$(date +%s)"
   ```

   It prints the zone's ID and four name servers. The zone costs $0.50 a month and is not part of this description, so taking the copy down leaves it.
2. Where the domain's DNS is kept, add four `NS` records for that name, one for each name server.
3. Use the name as `name` and the zone's ID as `zone_id` in `terraform.tfvars`.

Caddy can only get its certificate once the `NS` records answer. Check with `dig +short NS ace.example.org`.

## Invite someone

```sh
deploy/invite.sh someone@example.org another@example.org
```

Cognito emails each of them a temporary password, which works for 7 days. Nobody can sign themselves up. Users are deliberately not in this description, so no email address is in the repository or the state, and the script writes none anywhere.

- **Many at once:** `deploy/invite.sh < addresses.txt` reads one address on a line. Keep that file outside the repository.
- **Again:** `--resend` sends a new temporary password to someone who has not signed in yet. Someone who has signed in is left alone.
- **First look:** `--dry-run` says what would be done and changes nothing.
- **Who is there:** `deploy/invite.sh --list` lists everyone, with when they were added and whether they have signed in.

The script reads the pool with `tofu output` in this folder, or from `ACE_USER_POOL`, and needs the AWS CLI signed in as someone who may manage the pool. It runs one command for each person, which `tofu output invite` also prints:

```sh
aws cognito-idp admin-create-user --region REGION --user-pool-id POOL --username someone@example.org
```

Remove someone with `admin-delete-user`. Their session here lasts until it ends, up to eight hours, or until the next deploy.

## Deploy a new version

1. Tag `app-vX.Y.Z`; GitHub builds and publishes the image.
2. Put the new digest in `terraform.tfvars`.
3. `tofu plan -out ace.tfplan`, read it, `tofu apply ace.tfplan`.

The server is replaced. The app is away for a few minutes, everyone is signed out, and they enter their keys again. Going back is the same steps with the old digest.

## Deploy from GitHub

GitHub can do steps 2 and 3 above for a published release, after you approve it ([ADR 23](../docs/adr/0023-deploy-from-github.md)). It deployed 0.5.1 on 2026-12-23, started by hand, and 0.5.3 the same day, started by its tag. It can replace the server and nothing else: any other change to this description is still yours to apply from your computer.

### Set it up, once

1. **The roles.** In `bootstrap/`, `tofu plan -out ace.tfplan`, read it, `tofu apply ace.tfplan`. It adds GitHub as an identity provider and two roles. An account holds only one such provider: if yours has one already, the apply says `EntityAlreadyExists`, so add `-var make_github_provider=false` and the roles trust the one that is there. It must list the audience `sts.amazonaws.com`. For a repository of your own, add `-var subject=…` with what `gh api repos/OWNER/NAME/actions/oidc/customization/sub -q .sub_claim_prefix` prints: the roles trust that repository's two environments and no other. `tofu output plan_role` and `tofu output deploy_role` print their names.

2. **The private values.** Write one file, `deploy/values.tfvars.json`, which git ignores. It holds what `backend.hcl` and `terraform.tfvars` hold, all but the image:

   ```json
   {
     "backend": { "bucket": "…", "region": "…" },
     "variables": {
       "region": "…", "state_key": "…", "name": "…", "zone_id": "…",
       "operator_email": "…", "sign_in_prefix": "…"
     }
   }
   ```

   Those six are needed. Add every other value your `terraform.tfvars` sets, and leave out `image`. Then store it, encrypted, and delete the file:

   ```sh
   aws ssm put-parameter --name /ace/deploy/values --type SecureString \
     --key-id alias/ace-state --value file://values.tfvars.json --overwrite
   rm values.tfvars.json
   ```

   Do this again whenever you change a value in `terraform.tfvars`, or GitHub's plan will want to change it back.

3. **The environments.** On GitHub, in the repository's settings, make two environments:

   | Environment | Required reviewers | Secret `AWS_ROLE` | Secret `AWS_REGION` |
   |---|---|---|---|
   | `hosted-plan` | none | `plan_role` | the region |
   | `hosted` | you | `deploy_role` | the region |

   Neither secret is a credential: a role's name holds the account's number, which stays out of the log this way. Limit both environments to the branch `main` and to tags named `app-v*`.

### A deploy

1. Tag `app-vX.Y.Z`; GitHub builds and publishes the image.
2. The deploy starts by itself once the image is published. To deploy a published version again, or to go back, start it from `main`: `gh workflow run deploy.yml -f version=X.Y.Z`.
3. Its plan step checks that the image was built here from that tag, and lists the resources that would change. Read the list in the run's summary.
4. Approve the `hosted` environment. The apply step plans again, stops if the list differs, applies, and waits until the app answers as the new version and the alarm is back to OK.

A plan that would change more than the server stops at step 3: apply that change by hand first. Going back is a deploy of the old version. While a deploy waits for your approval, the next tag's image waits behind it: approve or reject it.

## Look at it

```sh
tofu output connect   # a shell on the server, through Systems Manager
tofu output log       # follow the backend's log
```

On the server, `/var/log/ace-start.log` is the start script's own account, and `systemctl status ace caddy` shows the two containers.

## Take it down

`tofu destroy` alone stops, because the data disk is protected. Leave the disk out:

```sh
tofu plan -destroy -exclude=aws_ebs_volume.data -out destroy.tfplan
tofu apply destroy.tfplan
```

This removes the server, its address, the network, the name's record, the alarm and its topic, the secret, the log and the budget. Three things stay, at about $2 a month, and the next `tofu apply` is meant to use them again, which has not been tried:

- **The data disk** and **the key** it is encrypted with.
- **The user pool,** which has deletion protection, with the people you invited. Its delete fails, and the rest is still removed.

The state's bucket and key from `bootstrap/` stay too. To remove the disk or the pool for good, turn off its protection in the description first.

## What is where

| File | Holds |
|---|---|
| `versions.tf` | OpenTofu and provider versions, the state's bucket, and the state's encryption |
| `variables.tf` | Every value you can set |
| `network.tf` | The network, the two open ports, the address and the name |
| `signin.tf` | The user pool, its sign-in page and its client |
| `server.tf` | The key, the secret, the role, the data disk and the server |
| `start.sh.tftpl` | What the server runs once when it starts |
| `watch.tf` | The log, the alarm and the budget |
| `bootstrap/` | The state's bucket and key, and GitHub's identity provider and two roles, made once |
| `invite.sh` | Invites people, sends an invitation again, or lists who is in the pool |
| `github/` | The scripts GitHub's deploy runs: install OpenTofu, sign in, read the private values, plan |
