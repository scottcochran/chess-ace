# 23. Deploy the hosted copy from GitHub, after an approval

- **Status:** Accepted (2026-12-23)
- **Date:** 2026-12-23

## Context

[ADR 21](0021-multi-user-cloud-deployment.md) describes the hosted copy with OpenTofu and says: "The operator applies changes from their own computer. GitHub has no access to the AWS account." A deploy is then five steps by hand, three of them after GitHub has published the image.

Doing them by hand has gone wrong once and is slow every time:

- On 2026-12-23 `app-v0.5.0` was tagged on the commit before its version was raised. The image workflow stopped it, but only because that step is checked. Copying a digest into a file and applying it is not checked by anything.
- A release is not in use until the operator is at the computer that holds the two private files and the AWS credentials.
- Nothing records that a deploy happened, or which image the copy runs, except the operator's notes in `PLAN.md`.

Four things already decided limit how GitHub may deploy:

| Decided | Where | What it rules out |
|---|---|---|
| No secret is stored on GitHub | [ADR 16](0016-public-repository-and-ci.md) | AWS access keys kept as GitHub secrets |
| GitHub-owned actions only, each at a full commit | ADR 16 | AWS's own action for signing in |
| The name, the operator's email address and the account's identifiers stay out of the repository | ADR 21 | Committing `terraform.tfvars`, or printing a plan in a log anyone can read |
| The state is encrypted by OpenTofu, and holds the sign-in client's secret | ADR 21 | A plan or a state kept where the public can fetch it unencrypted |

A deploy also has a price that ADR 21 names: the server is replaced, the app is away for a few minutes, and everyone is signed out and enters their keys again. So a deploy should not follow every release without someone agreeing to it.

## Decision

**GitHub deploys a published release to the hosted copy, after the custodian approves it.** It signs in to AWS with a short-lived identity and no stored key. This amends ADR 21, whose sentence above no longer holds for a new image. Changes to the description itself are still applied from the operator's computer.

### When it runs

- **After every release.** `image.yml` gains a last step that calls a new workflow, `deploy.yml`, once the image is published. So a deploy can only follow an image built, tried and attested from an `app-v` tag on `main`.
- **By hand, for any published version.** `deploy.yml` can also be started from `main` with a version. That is how to deploy again, or to go back.
- **One at a time.** A second deploy waits for the first. The state's own lock stands behind that.

### Two steps, with the approval between them

| Step | Runs in | Needs approval | May do |
|---|---|---|---|
| Plan | the environment `hosted-plan` | No | Read the account and the state, and say what would change |
| Apply | the environment `hosted` | Yes, the custodian's | Change the account |

- **The plan step** finds the version's digest, checks its attestation names this repository and the tag `app-vX.Y.Z`, and runs `tofu plan` with that digest.
- **It prints a summary and nothing else:** each resource's address and what would happen to it, such as `aws_instance.ace: replace`. No value is printed, so no name, address or identifier reaches the log.
- **It stops if the plan does more than a deploy does.** A deploy replaces `aws_instance.ace` and re-makes `aws_volume_attachment.data` and `aws_eip_association.ace`. Anything else means the description or the account has changed, and that is the operator's to apply by hand.
- **The custodian reads the summary and approves,** in GitHub's own review of the `hosted` environment.
- **The apply step plans again,** checks that its summary is the one that was approved, and applies that plan. No plan file passes between the two steps, so none is stored on GitHub.
- **A plan that changes nothing ends there.** The copy already runs that image, and no approval is asked for.

### How GitHub signs in to AWS

- **By OpenID Connect.** GitHub gives each job a signed token that says which repository and which environment it runs for. AWS exchanges it for credentials that last an hour at most. Nothing lasting is stored on either side.
- **Two roles, each trusting one environment and nothing else:**

| Role | Trusts the token whose subject is | May |
|---|---|---|
| `ace-deploy-plan` | `repo:scottcochran@5066685/chess-ace@1501404034:environment:hosted-plan` | Read what the description describes, read and decrypt the state |
| `ace-deploy` | `repo:scottcochran@5066685/chess-ace@1501404034:environment:hosted` | The same, and what a deploy changes: replace the server, move the data disk and the address to the new one, and write the state |

- The subject holds the owner's and the repository's numbers beside their names. GitHub writes it so for this repository, and a repository that later took the same name would not be trusted. The first sign-in was refused because the roles expected the names alone.
- Both also require the token's audience to be `sts.amazonaws.com`. No branch, pull request or fork can run in either environment, so none can take either role.
- **The exchange is written out,** in a script the workflow runs: `curl` asks GitHub for the token, and the runner's AWS CLI calls `sts assume-role-with-web-identity`. This is what AWS's own action does, without adding an action that is not GitHub's.
- **`ace-deploy` cannot apply a change to the description.** It may start a server, stop and end one that carries the project's tag, move that disk and that address, and hand the new server its role. It may not make or change a network, a role, a key, the sign-in or the alarm.
- **An account holds one identity provider for GitHub.** Where another project has made it, `deploy/bootstrap` makes the roles only, and they trust that one.
- **The identity provider and the two roles are made once by `deploy/bootstrap`,** from the operator's computer, beside the state's bucket and key. A deploy from GitHub can't change its own rights.
- **`ace-deploy` is refused outright** the deletion of the state's bucket and key, and any change to the identity provider or to either role, whatever else it is later allowed.

### The environments on GitHub

- `hosted` allows tags matching `app-v*` and the branch `main`, and requires the custodian's review. The custodian may approve their own run, because there is nobody else.
- `hosted-plan` allows the same refs and requires no review.
- Only the custodian creates tags (ruleset 05), and every change to `main` needs the custodian's review (ruleset 02). So nothing reaches either environment that the custodian has not passed.

### Private values

- **The values of `terraform.tfvars`, all but the image, and of `backend.hcl` are copied to one encrypted entry in Parameter Store,** `/ace/deploy/values`. The operator writes it once, by hand, and again when a value changes. Both roles may read it.
- **Each job reads the entry after it has signed in,** and tells GitHub to mask every value in its log.
- **GitHub holds three values:** the two roles' names in full and the region, as the secrets `AWS_ROLE` and `AWS_REGION` of each environment. A role's full name contains the account's number, which ADR 21 keeps private, so they are stored as environment secrets and GitHub masks them. **None of the three is a credential:** knowing a role's name lets nobody take the role. ADR 16's rule is kept in what it guards against, though not in its wording, and this record amends that wording: no credential is stored on GitHub.
- The operator's own two files still work as before, for applying by hand.

### After the apply

The apply step waits, then checks three things. If one fails the run is red:

1. `/api/v1/health` answers over HTTPS under the copy's name.
2. The page names the tag's commit as its source, so the new image is the one running.
3. The alarm `ace-down` has returned to OK.

**Going back** is `deploy.yml`, started by hand with the earlier version. It takes the same two steps and the same approval. Nothing goes back by itself.

### What is still done by hand

- **Changes to `deploy/` itself.** The operator plans and applies them, as now. The plan step stops on them, so a release made before they are applied does not deploy.
- **`deploy/bootstrap`,** including the roles above.
- **Inviting and removing people,** in Cognito.
- **Taking the copy down.**

### How it is built and tried

1. This record, and the amendments to ADR 16 and ADR 21.
2. `deploy/bootstrap`: the identity provider and the two roles. Applied once by the operator, who also writes the entry in Parameter Store.
3. The two environments and their secrets, on GitHub.
4. `deploy.yml` with the plan step alone, started by hand. This shows whether signing in, the private values and the summary work, before anything can change.
5. The apply step and the three checks after it.
6. The last step of `image.yml`.
7. `deploy/README.md`, `PLAN.md` and the diagrams.

## Consequences

- A release reaches the hosted copy with one approval, from any computer or phone.
- GitHub's list of deployments records each deploy, the tag, who approved it and when. CloudTrail records each time a role is taken, with the run's number.
- **GitHub can now change the AWS account.** Before, a mistake or a break-in on GitHub could publish a bad image but not run it. Now whoever can both change `main` or cut a tag and approve the environment can deploy. That is the custodian's GitHub account, so it must be kept as carefully as the AWS account.
- **`ace-deploy` can replace the server and no more.** It can still start a server of any kind in the region, because starting one names parts that share no tag. The approval, and the check that a plan changes only the server, stand in front of that.
- **Done since:** On 2026-12-23 the operator applied `deploy/bootstrap`, wrote the private values and made the two environments. The account already had an identity provider for GitHub, so only the roles were made. Three runs started by hand failed before a plan was made: the first at the sign-in, because the roles expected the repository's name without its number, and two on values missing from Parameter Store. The fourth, run 51490328577, planned the three changes of a deploy and waited. After the custodian's approval it applied `app-v0.5.1` in 1 minute 19 seconds, the app answered as the new version about three minutes later, and the alarm read OK at the first look. It was the fourth time the description was applied, and the first by GitHub. Neither role lacked a right. `image.yml` now calls `deploy.yml` after it publishes. `app-v0.5.2`, the same day, was the first tag to run that step: the image was published, and the deploy stopped at the sign-in, before a plan. A called workflow is given an environment's secrets only when its caller passes secrets on, and `image.yml` did not. It does now. 0.5.2 is published and was not deployed: its app is 0.5.1's. `app-v0.5.3`, also that day, was the first release deployed by its tag: run 51498865801 published the image, planned, waited for the one approval, applied in 1 minute 19 seconds, and the app answered as the new version about four minutes later. From the tag's push to the end took nine minutes. Also not tried: going back, a plan stopped on GitHub for changing more than the server, and the alarm recovering after a deploy.
- **Both roles' rights were written without the account.** A right that is missing shows as a failed plan or a failed apply, and is then added in `deploy/bootstrap`. The first runs are for finding these.
- **`ace-deploy-plan` reads the state,** which holds the sign-in client's secret, without an approval. It can change nothing, and only a run in `hosted-plan` from `main` or an `app-v` tag can take it.
- **A change to `deploy.yml` on `main` changes what runs with these roles.** It goes through the same review as any change. It deserves a closer one.
- **The approval is the custodian's own.** It does not add a second person. It separates "published" from "everyone is signed out", which is what it is for.
- **The newest Amazon Linux image still arrives with a deploy,** as ADR 21 has it. The server is replaced either way, so the plan's check lets it through.
- The alarm emails the operator on every deploy, while the server is replaced, and again when the app is back.
- A deploy from GitHub can't be tried without the account. The plan step alone is tried first, and nothing here is tested by the automated tests.
- The pinned versions of OpenTofu in `checks.yml` and in `deploy.yml` must move together.
- ADR 21's steps for a deploy stay true as the way to do one by hand.

## Alternatives

- **Go on applying by hand:** nothing new to trust. Every release waits for the operator's computer, and nothing checks the steps.
- **The server fetches new images itself,** on a timer, checking each one's attestation. GitHub would never touch the account, and ADR 21's sentence would stand. But the description would no longer say which image runs, there would be no plan and no approval, and going back would mean a shell on the server.
- **AWS access keys as GitHub secrets:** the oldest way, and the one ADR 16 forbids. A key lasts until someone remembers to change it.
- **AWS's own action for signing in:** shorter, and what most projects use. It is not GitHub's, and the repository allows GitHub's only.
- **Deploy with no approval:** fully automatic. Every release would sign everyone out with no say over when.
- **One role and one step, approved before the plan is made:** simpler. The custodian would approve without seeing what the deploy changes.
- **Pass the plan file from the plan step to the apply step:** applies exactly what was read. The file would be kept on GitHub, where anyone signed in can fetch what a public repository's runs keep. OpenTofu encrypts it, but not storing it is surer.
- **Commit the private values:** no Parameter Store entry. ADR 21 keeps them out, and the repository is public.
- **Let GitHub apply changes to `deploy/` too:** the usual end state, with a plan on every pull request. It widens what a change to the repository can do to the account. Worth another look once image deploys have run for a while.
- **A separate AWS account for the copy:** the surest limit on what the role can reach. More to keep than one small server needs.

## Sources

- [GitHub: configuring OpenID Connect in Amazon Web Services](https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- [GitHub: managing environments for deployment](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment)
- [AWS: creating a role for OpenID Connect federation](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html)
