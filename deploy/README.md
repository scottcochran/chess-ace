# Host a copy for invited users

This folder describes one small AWS server that runs the ACE chess tutor for people you invite ([ADR 21](../docs/adr/0021-multi-user-cloud-deployment.md)). It is written for [OpenTofu](https://opentofu.org/) 1.13 or later.

**It costs money.** Applying it creates a server, an address, two disks, two keys and a health check: $20 to $25 a month, by an estimate that has not been checked against AWS's price pages. `tofu destroy` removes all but the data disk, which is protected.

**It has not been applied.** The description is formatted and valid, and GitHub scans it on every push. Nobody has yet run it against an AWS account, and the hosted mode has not yet signed in a real person through Cognito.

## What you need

- An AWS account, and credentials for it on this computer with the rights to create what is listed below.
- A domain name in a Route 53 hosted zone of that account. The server gets one name in it, such as `ace.example.org`.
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
| Watching | The log in CloudWatch for 30 days, an alarm by email when the app stops answering, and a monthly budget |

## The first time

1. **Make the place for the state.** Once:

   ```sh
   cd deploy/bootstrap
   tofu init
   tofu apply -var region=eu-west-1
   ```

   Keep the `terraform.tfstate` file it writes beside itself. It holds no secret.

2. **Write the two files git ignores**, from their examples, with the outputs of step 1 and your own values:

   ```sh
   cd ..
   cp backend.hcl.example backend.hcl
   cp terraform.tfvars.example terraform.tfvars
   ```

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

4. **Confirm the alarm's email.** AWS sends one message to the operator's address; the alarm stays silent until its link is followed.

5. **Turn on the cost tag**, so the budget counts: in Billing, under Cost allocation tags, activate `project`. It appears there up to a day after the first apply.

6. **Wait a few minutes** for the server to start and Caddy to get its certificate, then open the address. You should see the sign-in page.

## Invite someone

```sh
aws cognito-idp admin-create-user --user-pool-id POOL --username someone@example.org
```

`tofu output invite` prints the command with the pool filled in. Cognito emails them a temporary password. Nobody can sign themselves up. Users are deliberately not in this description, so no email address is in the repository or the state.

Remove someone with `admin-delete-user`. Their session here lasts until it ends, up to eight hours, or until the next deploy.

## Deploy a new version

1. Tag `app-vX.Y.Z`; GitHub builds and publishes the image.
2. Put the new digest in `terraform.tfvars`.
3. `tofu plan -out ace.tfplan`, read it, `tofu apply ace.tfplan`.

The server is replaced. The app is away for a few minutes, everyone is signed out, and they enter their keys again. Going back is the same steps with the old digest.

## Look at it

```sh
tofu output connect   # a shell on the server, through Systems Manager
tofu output log       # follow the backend's log
```

On the server, `/var/log/ace-start.log` is the start script's own account, and `systemctl status ace caddy` shows the two containers.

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
| `bootstrap/` | The state's bucket and key, made once |
