"""B9 — The hosted copy: who gets in, what each user has of their own, and one AWS server described with OpenTofu.

The home of ADR 21, drawn whole: every section, its three tables and its bullets. Three pictures: a request on a
hosted copy, the sign-in exchange, and what `deploy/` describes in the AWS account. Beside the record, as checks
read when this is built and compared both ways with the literals below: the lines of `backend/ace/hosted/` and of
`backend/ace/api/app.py` that the pictures lean on, the pools in `backend/ace/engine.py`, the resources each file
of `deploy/` describes and a few of their settings, the start script, the `deploy` job of `checks.yml`, the page's
`Gate.tsx`, the names of tests in `backend/tests/test_hosted.py`, and what PLAN.md (phase 17, requirement 20,
Testing, the Status line) and README.md say.

The diagram runs nothing: no `tofu`, no Trivy, no sign-in, and it reads no AWS account, no GitHub run and no
registry. It never lists or reads `deploy/.terraform`, `terraform.tfvars` or `backend.hcl`. **Tested** here is the
automated tests, which use a pretend sign-in provider. **Tried** is six things PLAN.md's phase 17 ticks as run: the
`deploy` job on GitHub, `app-v0.3.0` published and tried, the description applied on 2026.12.19, signed in to by the
operator and taken down the same day, 0.4.1 applied on 2026.12.21, 0.4.2 applied on 2026.12.22, and the heartbeat
alarm applied with it. The first alarm was never made and the first two copies ran without one, and are drawn so;
the heartbeat alarm is drawn tried, as the records say: it read OK, and both of its emails arrived.
The diagram draws no name, account or address of any copy: no record in the tree states them.

Amended 2026.12.21 for the second apply: PLAN.md's phase 17 ticks "Deploy a new version", and ADR 21's Done since,
deploy/README.md and both Status lines name it, so the applies, the server and the deploy steps are drawn as run
twice. ADR 21's Decision and README.md's "Host a copy for others" say deployed twice too. No record says whether the second apply used what the first take-down kept, so that stays untested.

Amended 2026.12.22 for the heartbeat alarm: ADR 21 (amended that day), deploy/README.md and PLAN.md's phase 17 say
the alarm no longer watches a Route 53 health check from `us-east-1`. The server reports its own health once a
minute to CloudWatch, and the alarm, its topic and its email are in the copy's own region. The lines of
`watch.tf`, `server.tf`, `start.sh.tftpl` and `versions.tf` that say so are held below, and the third picture
draws the chain in a row of its own. PLAN.md then called it "valid and not yet applied", so it was drawn built and
untested until the amendment below.

Amended 2026.12.22 again, for the third apply: PLAN.md's phase 17 ticks the alarm's box and a new last box, "Deploy
0.4.2 with the heartbeat alarm", and ADR 21's Decision and Done since, deploy/README.md, README.md and both Status
lines say applied three times. So the applies are drawn as three, the first two copies without an alarm, and the
heartbeat alarm and its five cards as tried on 2026.12.22: it read OK, and both of its emails arrived when the
operator set it off by hand. Still untested, as no record says otherwise: the alarm firing because something
stopped, a sign-in to the third copy, the page's wait on a hosted copy, two people at once, and an apply that uses
what a take-down kept.

Amended 2026.12.23 for ADR 23, accepted: ADR 21's "A deploy" gains a sixth paragraph, ADR 23's amendment, held
whole (A21_AMENDED_23) and drawn under the five steps as built and untested, with PLAN.md's sentence on phase 19.
`deploy/bootstrap/main.tf` describes three more resources, GitHub's identity provider and the two roles' role and
policy, which the state's card names. B9 does not draw ADR 23: its workflow, its two steps, the roles' rights and
the scripts in `deploy/github` are in no diagram of the family yet.

Amended 2026.12.23 again, for the first deploy from GitHub: PLAN.md's phase 19 ticks the deploy of `app-v0.5.1` by run
51490328577, and its Status line says so. The deploy card now says the description was applied a fourth time, by
GitHub, as the plan's record; its status and the three applies drawn elsewhere stay the operator's, by hand.
Amended that day again: the Status line says `app-v0.5.3` was deployed too, started by its tag: a fifth apply.
The state's card quotes the plan's box on applying `bootstrap`'s roles, the operator's report."""
import json
import re

import records
from lib import Canvas, STATUS, linked, poster_link, text_width

ID, SLUG = "B9", "hosted-copy"
RECORDS = ("ADR-21",)                 # drawn in full here

W = 3200
S = 14

# ------------------------------------------------------------------------------------------------ expectations
ADR21 = "docs/adr/0021-multi-user-cloud-deployment.md"
ADR21_EXPECTED = (21, "Host a copy for invited users, described with OpenTofu", "Accepted", "2026-12-18")
# (section, paragraphs, bullets, rows of each table), in the record's order. The five steps of "A deploy" are
# numbered lines, counted as paragraphs, and ADR 23's amendment after them is the sixth (A21_AMENDED_23); so are the two lines that head the bullets of "What OpenTofu describes"
# and the three that head the groups of Alternatives.
# ADR 21, A deploy: the paragraph after its five steps, a line of the file
A21_AMENDED_23 = ("**Amended by [ADR 23](0023-deploy-from-github.md):** GitHub can deploy a published release, after "
                  "the custodian approves it. It signs in as a role that can replace the server and nothing else, so "
                  "\"GitHub has no access to the AWS account\" no longer holds for a new image. Every other change "
                  "to the description is still applied from the operator's computer, and the steps above are still "
                  "how to deploy by hand.")
# PLAN.md, Status: what it says of the deploy from GitHub, which ADR 23 decides and no diagram draws whole yet
PLAN_STATUS_19 = ("Phase 19 deploys a release to the hosted copy from GitHub after an approval; it deployed "
                  "`app-v0.5.1` on 2026.12.23 when started by hand, and `app-v0.5.3` the same day when started by "
                  "its tag.")
# PLAN.md, phase 19: the box on applying bootstrap's roles, a line of the file
PLAN_BOOTSTRAP_19 = ("- [x] Apply `deploy/bootstrap` to the account, and write the private values to Parameter Store: "
                     "done by the operator on 2026.12.23. The account already had GitHub's identity provider, so only "
                     "the two roles were made")
# PLAN.md, phase 19: the box on the first deploy from GitHub, a line of the file
PLAN_DEPLOYED_19 = ("- [x] Try a deploy from GitHub: the custodian approved run 51490328577 on 2026.12.23; it applied "
                    "`app-v0.5.1`, the app answered as that version three minutes later, and the alarm read OK")
ADR21_SHAPE = (
    ("Context", 5, 3, (6,)), ("Decision", 2, 0, ()), ("Hosted mode", 1, 6, (13,)), ("Sign-in", 0, 9, ()),
    ("The server", 0, 0, (11,)), ("The name", 1, 0, ()), ("What OpenTofu describes", 2, 12, ()),
    ("A deploy", 6, 0, ()), ("Consequences", 0, 20, ()), ("Alternatives", 3, 13, ()), ("Sources", 0, 7, ()),
)
CONTEXT_HEAD = ["What", "The local app", "With several users"]
MODE_HEAD = ["Area", "Rule"]
# the Area column of ADR 21's table of hosted-mode rules, in order
AREAS = ("Sign-in", "Settings", "Keys", "The operator's keys", "Custom address, Ollama", "Log stream",
         "Clear the cache", "Log level", "Health in the log", "Limits", "Stockfish", "Lichess", "Source")
SERVER_HEAD = ["Part", "Choice"]
SERVER_PARTS = ("Machine", "System", "Programs", "HTTPS", "Open ports", "Disk", "Secret", "Credentials",
                "Containers", "Log", "Updates")
DESCRIBES = (5, 7)                    # bullets under "Everything above", and under "And how it is kept"
ALT_GROUPS = (("How it is described", 3), ("What it runs on", 4), ("Who signs in, and keys", 6))
NOT_RUN = ("was applied to an AWS account on 2026-12-19, the operator signed in through Cognito, and it was taken down "
           "the same day. It ran without its alarm, which the account's organisation refused.")
NOT_DONE = ("**Not yet done:** two people using it at once; checking that the **Open in ACE** bookmark (ADR 13) made "
            "on the hosted page opens the hosted page.")
# ADR 21, Consequences: the last sentence of Done since, on the third apply and its alarm
DONE_THIRD = ("On 2026-12-22 it was applied a third time, with `app-v0.4.2` and the heartbeat alarm: the alarm read "
              "OK, and when the operator set it off by hand both of its emails arrived.")
DONE_SINCE = ("**Done since:** Trivy first ran on GitHub on 2026-12-18 and found no HIGH or CRITICAL mistake in the "
              "description. `app-v0.3.0`, the first image with the hosted mode, was published the same day. On "
              "2026-12-19 the description was applied in `us-east-2` under a name delegated to Route 53: the page "
              "answered over HTTPS, the operator signed in through Cognito in a real browser, and the copy was taken "
              "down the same day. On 2026-12-21 it was applied again with `app-v0.4.1`: signed out, the page answered "
              "over HTTPS as `v0.4.1` and refused settings and logs, and the operator signed in and used it. "
              + DONE_THIRD)
SECOND = "2026-12-21"                 # the day of the second apply: ADR 21's Decision names it
THIRD = "2026-12-22"                  # the day of the third apply: ADR 21's Decision names it
DECIDED = "**Built, and deployed three times.**"     # ADR 21, Decision: how its second paragraph begins
FOUND = "**What the first apply found:**"            # ADR 21, Consequences: how the bullet after Done since begins
# ADR 21, Consequences: its fourteenth bullet, on what the heartbeat alarm does and does not see
ALARM_SEES = ("**The alarm sees less than a check from outside.** It sees the app, Caddy, the certificate and the "
              "server stop. It does not see the name pointing elsewhere or the network refusing visitors. Its topic "
              "is encrypted with the copy's key.")
# ADR 21, What OpenTofu describes: the fourth bullet under "Everything above", amended 2026-12-22
ALARM_LISTED = ("the log group, and an alarm that emails the operator. Once a minute the server asks `/api/v1/health` "
                "through Caddy, under the app's name, and reports the answer to CloudWatch as a heartbeat; the alarm "
                "fires after three minutes of bad answers or of silence. Amended 2026-12-22: the alarm first watched "
                "a Route 53 health check, whose metric exists in `us-east-1` only, and the account's organisation "
                "refused its topic there. Everything is now in the copy's own region")
# ADR 21, What OpenTofu describes: what its bullet on GitHub's checks says of Trivy's marks. Since 2026.12.22 the
# files mark three kinds (TRIVY_IGNORED): the mark on the alarm's topic went when the topic was encrypted.
ADR_KINDS = "Three kinds of finding are marked as intended, each with its reason."

# ---- the backend: lines of the code the pictures lean on, each once in its file unless a count is given
HOSTED = "backend/ace/hosted/"
APP_PY = "backend/ace/api/app.py"
ENGINE_PY = "backend/ace/engine.py"
CODE_LINES = (
    (HOSTED + "config.py", "SESSION_HOURS = 8"),
    (APP_PY, '    failed = RedirectResponse("/?signin=failed", 303)'),
    (HOSTED + "signin.py", '            if not isinstance(endpoint, str) or urlsplit(endpoint).scheme != "https":'),
    ("backend/ace/providers/settings.py", 'HOSTED_PROVIDERS = frozenset(PRESETS) - {"ollama", "custom"}'),
    ("backend/ace/api/logged.py", 'HEALTH = "/api/v1/health"'),
    (HOSTED + "config.py", "REQUESTS_A_MINUTE = 360"),
    (HOSTED + "config.py", 'SOURCE = "https://github.com/scottcochran/chess-ace"'),
    (HOSTED + "config.py", '    names = ("ACE_OIDC_ISSUER", "ACE_OIDC_CLIENT_ID", "ACE_OIDC_CLIENT_SECRET", "ACE_PUBLIC_URL")'),
    (HOSTED + "config.py", '        raise NotConfigured(f"A hosted copy needs {\', \'.join(missing)}.")'),
    (HOSTED + "config.py", '    signed_out = env.get("ACE_OIDC_SIGNED_OUT_URL", "").strip()'),
    (HOSTED + "config.py", '    return f"{SOURCE}/tree/{commit}" if commit else SOURCE'),
    (HOSTED + "gate.py", 'OPEN = frozenset({"/api/v1/health", "/api/v1/session"})'),
    (HOSTED + "gate.py", 'SIGN_IN = "Sign in to use ACE."'),
    (HOSTED + "gate.py", "        if path.startswith(API) and path not in OPEN:"),
    (HOSTED + "gate.py", '                response = JSONResponse({"detail": SIGN_IN}, 401, {"Cache-Control": "no-store"})'),
    (HOSTED + "gate.py", "                self.limits.count(user.id)"),
    (HOSTED + "gate.py", '                wait = {"Retry-After": str(over.wait)}'),
    (HOSTED + "gate.py", "            logs.user(user.tag)"),
    (HOSTED + "limits.py", "WINDOW_SECONDS = 60"),
    (HOSTED + "limits.py", "STALE_SECONDS = 300"),
    (HOSTED + "limits.py", "        super().__init__(message, 429)"),
    (HOSTED + "signin.py", 'SESSION_COOKIE = "__Host-ace_session"'),
    (HOSTED + "signin.py", 'SIGNIN_COOKIE = "__Host-ace_signin"'),
    (HOSTED + "signin.py", "SIGNIN_SECONDS = 600"),
    (HOSTED + "signin.py", "MAX_PENDING = 500"),
    (HOSTED + "signin.py", "MAX_SESSIONS = 5000"),
    (HOSTED + "signin.py", '        url = f"{self._hosting.issuer}/.well-known/openid-configuration"'),
    (HOSTED + "signin.py", '            "scope": "openid email",'),
    (HOSTED + "signin.py", '            "code_challenge_method": "S256",'),
    (HOSTED + "signin.py", '            "code_verifier": pending.verifier,'),
    (HOSTED + "signin.py", "                self._token, data=form, auth=(self._hosting.client, secret)"),
    (HOSTED + "signin.py", "        pending = self._pending.pop(state, None)"),
    (HOSTED + "signin.py", '    return f"{name}={value}; Path=/; {life}; HttpOnly; Secure; SameSite=Lax"'),
    (HOSTED + "signin.py", "        return hashlib.sha256(self.id.encode()).hexdigest()[:8]"),
    (APP_PY, '@router.get("/session")'),
    (APP_PY, '@auth.get("/login")'),
    (APP_PY, '@auth.get("/callback")'),
    (APP_PY, '@auth.post("/logout")'),
    (APP_PY, 'auth = APIRouter(prefix="/auth")'),
    (APP_PY, "        state.users[user.id] = Settings({}, HOSTED_PROVIDERS)"),
    (APP_PY, "        app.forget(gone.id)"),
    (APP_PY, "            app.state.users.pop(user, None)"),
    (APP_PY, "            app.state.limits.forget(user)"),
    (APP_PY, "            SignedIn, sessions=app.state.sessions, limits=app.state.limits, forget=forget"),
    (HOSTED + "gate.py", "SWEEP_SECONDS = 60"),
    (HOSTED + "gate.py", "        for user in self.sessions.ended():"),
    (HOSTED + "gate.py", "            self.forget(user)"),
    (HOSTED + "gate.py", "        self.sweep()"),
    (HOSTED + "signin.py", "    def ended(self) -> set[str]:"),
    (APP_PY, "    pending = app.sessions.expected(state) if state and began == state else None"),
    (APP_PY, '    response.headers.append("Set-Cookie", cookie(SIGNIN_COOKIE, key, SIGNIN_SECONDS))'),
    (APP_PY, '    response.headers.append("Set-Cookie", cookie(SESSION_COOKIE, token, SESSION_SECONDS))'),
    (APP_PY, 'NOT_HOSTED = "This is not offered on a hosted copy."'),
    (APP_PY, "        raise AceError(NOT_HOSTED, 403)"),
    (APP_PY, "    _local_only(request)", 2),
    (APP_PY, '    done = _take(request, "analysis")'),
    (APP_PY, '    done = _take(request, "chat")'),
    (APP_PY, '    done = _take(request, "bot")'),
    (APP_PY, '        engine = EnginePool.of(cache, pool_size("ACE_ENGINES", spare_processors()))'),
    (APP_PY, '        bot_engine = BotPool.of(pool_size("ACE_BOT_ENGINES", 1))'),
    (APP_PY, "    hosting = (hosting or config.hosting()) if hosted else None"),
    (APP_PY, '            log.warning("A hosted copy ignores the keys in its environment: %s", ", ".join(found))'),
    (APP_PY, "    app.state.guard = guard or Guard(mode=mode)"),
    (ENGINE_PY, "class EnginePool(_Pool[Engine]):"),
    (ENGINE_PY, "class BotPool(_Pool[BotEngine]):"),
    (ENGINE_PY, "    return max(1, (os.cpu_count() or 2) - 1)"),
    ("backend/ace/games/lichess.py", "COOLDOWN_SECONDS = 60"),
    ("backend/ace/api/security.py", '            response = JSONResponse({"detail": "This caller is not allowed."}, 403)'),
)
# app.py: the three layers a request passes, in the order the file adds them (the last added is the outermost)
MIDDLEWARE = ("        app.add_middleware(",
              "    app.add_middleware(LocalOnly)",
              "    app.add_middleware(Logged, quiet=(HEALTH,) if hosted else ())")
# limits.py: the kinds of work a user has one of at a time, and what a second is told
BUSY = (("analysis", "One analysis at a time. Wait for the one that is running."),
        ("chat", "One question at a time. Wait for the reply to the last one."),
        ("bot", "The bot is already thinking about a move."))
# signin.py: why a sign-in does not finish, each a `raise SignInFailed("...")` of `finish`, in the file's order
TOKEN_CHECKS = ("the provider sent no ID token", "the ID token is from another issuer",
                "the ID token is for another client", "the ID token has expired",
                "the ID token is for another sign-in", "the ID token names nobody")
# backend/tests/test_hosted.py: how many test functions, and those ADR 21's Tests bullet speaks of
HOSTED_TESTS = 60
TESTS_NAMED = (
    "test_two_users_never_see_each_others_provider_model_or_key",
    "test_a_signed_out_request_is_refused_at_every_address",
    "test_a_token_that_is_not_for_this_sign_in_signs_nobody_in",
    "test_the_server_is_never_told_where_to_call",
    "test_the_log_stream_and_the_clear_button_are_refused",
    "test_a_user_has_a_ceiling_of_requests_a_minute",
    "test_one_piece_of_work_of_each_kind_at_a_time",
    "test_a_pool_takes_an_engine_back_when_the_request_is_dropped_or_fails",
    "test_a_hosted_copy_without_a_sign_in_setting_does_not_start",
    "test_the_offered_providers_are_the_ones_the_policies_allow",
    "test_signing_out_forgets_the_users_keys",
    "test_a_session_that_runs_out_takes_the_users_keys_with_it",
    "test_a_run_out_session_keeps_the_keys_while_the_user_has_another",
)
# policies/config/data.json: the providers the hosted mode offers
HOSTED_OFFERS = ("mammouth", "groq", "openrouter", "gemini", "openai", "anthropic")
# the page
PAGE_LINES = (
    ("frontend/src/main.tsx", "    <Gate />"),
    ("frontend/src/app/Gate.tsx", "  if (mustSignIn(visitor)) return <SignIn visitor={visitor} />;"),
    ("frontend/src/app/Gate.tsx", '          <a className="button primary" href="/auth/login">'),
    ("frontend/src/app/Gate.tsx", "        <h2>What this server sees</h2>"),
    ("frontend/src/app/Gate.tsx", "          <li>Your games stay in your browser.</li>"),
    ("frontend/src/app/session.ts", '  return visitor.mode === "hosted" && !visitor.signedIn;'),
    ("frontend/src/app/App.tsx", "                Sign out"),
    ("frontend/src/app/App.tsx", "          . Positions and questions pass through this server to the AI provider you choose."),
    ("frontend/src/app/api.ts", '    const response = await fetch("/auth/logout", { method: "POST" });'),
)

# ---- deploy/: every `resource "type" "name"` of each file, in the file's order
DEPLOY = "deploy/"
RESOURCES = (
    ("network.tf", ("aws_vpc.ace", "aws_internet_gateway.ace", "aws_subnet.public", "aws_route_table.public",
                    "aws_route_table_association.public", "aws_default_security_group.closed",
                    "aws_security_group.web", "aws_vpc_security_group_ingress_rule.https",
                    "aws_vpc_security_group_ingress_rule.http", "aws_vpc_security_group_egress_rule.https",
                    "aws_eip.ace", "aws_route53_record.ace")),
    ("signin.tf", ("aws_cognito_user_pool.ace", "aws_cognito_user_pool_domain.ace",
                   "aws_cognito_user_pool_client.ace")),
    ("server.tf", ("aws_kms_key.ace", "aws_kms_alias.ace", "aws_ssm_parameter.client_secret", "aws_iam_role.server",
                   "aws_iam_role_policy_attachment.session_manager", "aws_iam_role_policy.server",
                   "aws_iam_instance_profile.server", "aws_ebs_volume.data", "aws_instance.ace",
                   "aws_volume_attachment.data", "aws_eip_association.ace")),
    ("watch.tf", ("aws_cloudwatch_log_group.ace", "aws_sns_topic.alarm", "aws_sns_topic_subscription.operator",
                  "aws_cloudwatch_metric_alarm.down", "aws_budgets_budget.month")),
    ("versions.tf", ()), ("variables.tf", ()), ("outputs.tf", ()),
    ("bootstrap/main.tf", ("aws_kms_key.state", "aws_kms_alias.state", "aws_s3_bucket.state",
                           "aws_s3_bucket_versioning.state", "aws_s3_bucket_lifecycle_configuration.state",
                           "aws_s3_bucket_server_side_encryption_configuration.state",
                           "aws_s3_bucket_public_access_block.state", "aws_s3_bucket_policy.state",
                           "aws_iam_openid_connect_provider.github", "aws_iam_role.deploy",
                           "aws_iam_role_policy.deploy")),
)
# lines of deploy/, each once in its file unless a count is given
DEPLOY_LINES = (
    ("versions.tf", '  required_version = "~> 1.13"'),
    ("versions.tf", '      version = "~> 6.0"'),
    ("versions.tf", "    use_lockfile = true"),
    ("versions.tf", '    key_provider "aws_kms" "state" {'),
    ("versions.tf", '    method "aes_gcm" "state" {'),
    ("versions.tf", "      enforced = true", 2),
    ("versions.tf", 'provider "aws" {'),                 # one provider: the copy's own region, and no other
    ("versions.tf", "  region = var.region"),
    ("variables.tf", '  default     = "t4g.small"'),
    ("variables.tf", "  default     = 30"),
    ("variables.tf", "  default     = 360"),
    ("network.tf", '  cidr_block           = "10.20.0.0/24"'),
    ("network.tf", "  from_port         = 443", 2),
    ("network.tf", "  from_port         = 80"),
    ("signin.tf", "    allow_admin_create_user_only = true"),
    ("signin.tf", '  allowed_oauth_flows                  = ["code"]'),
    ("signin.tf", '  allowed_oauth_scopes                 = ["openid", "email"]'),
    ("signin.tf", '  callback_urls                        = ["https://${var.name}/auth/callback"]'),
    ("signin.tf", "  generate_secret                      = true"),
    ("server.tf", '  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64"'),
    ("server.tf", '  name        = "/ace/oidc-client-secret"'),
    ("server.tf", '    http_tokens                 = "required"'),
    ("server.tf", "    http_put_response_hop_limit = 1"),
    ("server.tf", "  user_data_replace_on_change = true"),
    ("server.tf", "    prevent_destroy = true"),
    ("server.tf", "  encrypted         = true"),
    # the server's role may report the heartbeat, and the key's policy lets CloudWatch write to the alarm's topic
    ("server.tf", '    sid       = "ReportItsHeartbeat"'),
    ("server.tf", '    actions   = ["cloudwatch:PutMetricData"]'),
    ("server.tf", '      variable = "cloudwatch:namespace"'),
    ("server.tf", "      values   = [local.heartbeat_namespace]"),
    ("server.tf", '    sid       = "TheAlarmWritesToItsEncryptedTopic"'),
    ("server.tf", '    actions   = ["kms:Decrypt", "kms:GenerateDataKey*"]'),
    ("server.tf", '      identifiers = ["cloudwatch.amazonaws.com"]'),
    ("server.tf", "    namespace      = local.heartbeat_namespace"),
    ("server.tf", "    metric         = local.heartbeat_metric"),
    ("watch.tf", "  retention_in_days = 30"),
    # the heartbeat's metric, the alarm on it, its topic and its email
    ("watch.tf", '  heartbeat_namespace = "ACE/Hosted"'),
    ("watch.tf", '  heartbeat_metric    = "Healthy"'),
    ("watch.tf", '  name              = "ace-alarm"'),
    ("watch.tf", "  kms_master_key_id = aws_kms_key.ace.arn"),
    ("watch.tf", '  protocol  = "email"'),
    ("watch.tf", "  endpoint  = var.operator_email"),
    ("watch.tf", '  alarm_name          = "ace-down"'),
    ("watch.tf", "  namespace           = local.heartbeat_namespace"),
    ("watch.tf", "  metric_name         = local.heartbeat_metric"),
    ("watch.tf", '  statistic           = "Minimum"'),
    ("watch.tf", "  period              = 60"),
    ("watch.tf", "  evaluation_periods  = 3"),
    ("watch.tf", "  threshold           = 1"),
    ("watch.tf", '  comparison_operator = "LessThanThreshold"'),
    ("watch.tf", '  treat_missing_data  = "breaching"'),
    ("watch.tf", "  alarm_actions       = [aws_sns_topic.alarm.arn]"),
    ("watch.tf", "  ok_actions          = [aws_sns_topic.alarm.arn]"),
    ("watch.tf", "    threshold                  = 80"),
    ("bootstrap/main.tf", '  bucket = "ace-state-${data.aws_caller_identity.me.account_id}"'),
    ("bootstrap/main.tf", "    prevent_destroy = true"),
    ("bootstrap/main.tf", '    status = "Enabled"', 2),
    ("start.sh.tftpl", "ACE_MODE=hosted"),
    ("start.sh.tftpl", "\tadmin off"),
    ("start.sh.tftpl", "mount /data"),
    ("start.sh.tftpl", "ACE_PUBLIC_URL=https://${name}"),
    ("start.sh.tftpl", "ACE_ALLOWED_HOSTS=${name}"),
    ("start.sh.tftpl", "ACE_ALLOWED_ORIGINS=https://${name}"),
    ("start.sh.tftpl", "ACE_OIDC_SIGNED_OUT_URL=${signed_out_url}"),
    ("start.sh.tftpl", "\treverse_proxy ace:8000"),
    ("start.sh.tftpl", "  --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true \\"),
    ("start.sh.tftpl", "  --read-only --tmpfs /tmp --cap-drop ALL --cap-add NET_BIND_SERVICE --security-opt "
                       "no-new-privileges:true \\"),
    ("start.sh.tftpl", "  -p 80:80 -p 443:443 \\"),
    # the heartbeat: the script, what it asks and reports, and the timer that runs it
    ("start.sh.tftpl", "cat > /usr/local/bin/ace-heartbeat <<'BEAT'"),
    ("start.sh.tftpl", "healthy=0"),
    ("start.sh.tftpl", 'curl -fsS -m 10 -o /dev/null --resolve "${name}:443:127.0.0.1" "https://${name}/api/v1/health" '
                       "&& healthy=1"),
    ("start.sh.tftpl", 'exec aws cloudwatch put-metric-data --region "${region}" --namespace "${namespace}" \\'),
    ("start.sh.tftpl", '  --metric-name "${metric}" --value "$healthy"'),
    ("start.sh.tftpl", "ExecStart=/usr/local/bin/ace-heartbeat"),
    ("start.sh.tftpl", "cat > /etc/systemd/system/ace-heartbeat.timer <<'UNIT'"),
    ("start.sh.tftpl", "OnBootSec=60"),
    ("start.sh.tftpl", "OnUnitActiveSec=60"),
    ("start.sh.tftpl", "systemctl enable --now ace.service caddy.service ace-heartbeat.timer"),
)
# deploy/*.tf: what would put a resource in another region. The diagram says there is none.
ELSEWHERE = r'^\s*(provider\s*=|alias\s*=|region\s*=\s*")'
# deploy/README.md, step 3: how many things the plan makes; the resources of deploy/ without bootstrap's
PLAN_MAKES = 31
# deploy/README.md, step 4: what the alarm does, and what it does not see
STEP4 = ("Three minutes of 0, or of no report, and the alarm emails you; it emails again when the app is back.",
         "AWS sends one message to the operator's address; the alarm stays silent until its link is followed.",
         "   The alarm sees the app and the server stop. It does not see what only shows from outside, such as the "
         "name no longer pointing at the server. Replacing the server sets it off for a few minutes.")
# the findings Trivy is told are intended: (file, the id), in the files' order: three kinds, as ADR 21 says
# (ADR_KINDS). There were four while `watch.tf` marked AVD-AWS-0095 on the alarm's topic.
TRIVY_IGNORED = (("network.tf", "AVD-AWS-0178"), ("network.tf", "AVD-AWS-0107"), ("network.tf", "AVD-AWS-0107"),
                 ("network.tf", "AVD-AWS-0104"))
# .github/workflows/checks.yml: the `deploy` job's steps, and the two tools it fetches
CHECKS = ".github/workflows/checks.yml"
DEPLOY_STEPS = ("Install OpenTofu and Trivy", "The description is formatted", "The description is valid",
                "The deploy's scripts are read by bash without a mistake", "No private value is committed", "Trivy finds no HIGH or CRITICAL mistake")
TOOLS = (("TOFU_VERSION", "1.13.12"), ("TRIVY_VERSION", "0.77.0"))
CHECK_LINES = ("        run: tofu fmt -check -recursive -diff deploy",
               "            tofu -chdir=\"$folder\" validate",
               "        run: trivy config --exit-code 1 --severity HIGH,CRITICAL --skip-dirs '**/.terraform' deploy")

# ---- PLAN.md and README.md
PLAN_REQ20 = ("| 20 | Multi-user cloud deployment, described with OpenTofu | "
              "[ADR 21](docs/adr/0021-multi-user-cloud-deployment.md) | 17 |")
# the two open boxes are two people at once and AWS's prices; after them, app-v0.4.2 published, then applied
PLAN_PHASE17 = (True,) * 14 + (False,) * 2 + (True,) * 3
# the four ticked boxes that state a run
PLAN_RUN = (
    "The `deploy` job passes on GitHub: it passed on its first run, on 2026.12.18, and Trivy found no HIGH or CRITICAL "
    "mistake in the description",
    "Publish `app-v0.3.0`, the first image with the hosted mode: published on 2026.12.18 for both processor kinds, its "
    "provenance verified, and the published image pulled and tried here on `linux/arm64`, as the local app and as a "
    "hosted copy that lets nobody in",
    "Apply the description to an AWS account, and sign in through Cognito in a real browser: `deploy/bootstrap` and then "
    "`deploy/` applied on 2026.12.19 in "
    "`us-east-2`, under a name delegated to Route 53. The page answered over HTTPS, the operator signed in and "
    "reported that it works, and it was taken down the same day",
    "Deploy a new version: 0.4.1 applied by the operator on 2026.12.21. Signed out, the page answered over HTTPS as "
    "`v0.4.1`, named the source at `5c1a9c3`, and refused settings and logs; the operator then signed in and used it",
)
# PLAN.md, phase 18: its ticked box on a real key, typed on the second copy
PLAN_18_KEY = ("Try the Piece panel's analysis and a chat question about a piece with a real key: tried by the operator "
               "on 2026.12.21 on the hosted copy running 0.4.1, who reported that all pass")
# PLAN.md, phase 17: its fourteenth box, the alarm, ticked since the third apply; and what it says was seen
ALARM_SEEN = "it read OK, and when the operator set it off by hand both of its emails arrived"
PLAN_ALARM = ("The alarm: the account's organisation refuses an SNS topic in `us-east-1`, so the first alarm was never "
              "made and the first two copies ran without one. Since 2026.12.22 a heartbeat alarm in the copy's own "
              "region replaces it. Applied that day, " + ALARM_SEEN)
# PLAN.md, phase 17: its last box, the third apply; and what it says the page did, signed out
THIRD_ANSWERED = "answered over HTTPS as `v0.4.2`, named the source at `eb9bc31`, and refused settings and logs"
PLAN_THIRD = ("Deploy 0.4.2 with the heartbeat alarm: applied by the operator on 2026.12.22. Signed out, the page "
              + THIRD_ANSWERED)
# PLAN.md, phase 17: how its box on the publication of app-v0.4.2 ends
PLAN_WAIT = "The wait is not yet tried on a hosted copy"
# PLAN.md, phase 17, its last box: a game on the copy running 0.4.2. It does not say the wait ran
PLAN_GAME = ("A quick game against the rules bot plays through on the hosted copy running 0.4.2: the operator's report "
             "of 2026.12.23. The report does not say whether the ceiling was reached, so the page's wait may not have "
             "run")
PLAN_OPEN = (
    "Two real people use it at once, each with their own key",
    "Check AWS's prices against the estimate in ADR 21",
)
PLAN_STATUS_17 = ("Phase 17 adds a hosted mode for invited users, published in the image as `app-v0.3.0`, and its "
                  "description for AWS, which was applied on 2026.12.19, signed in to, and taken down the same day, "
                  "and applied again on 2026.12.21 with `app-v0.4.1` and on 2026.12.22 with `app-v0.4.2` and a "
                  "heartbeat alarm, whose emails arrived.")
README_STATUS_17 = "has been applied three times and signed in to"                        # README.md, its Status line
PLAN_TESTING = ("- **The hosted mode:** tests with a pretend sign-in provider: two users never see each other's key, "
                "a signed-out request is refused at every address, and the limits and pools hold. No test reaches AWS, and nothing "
                "tests the deploy from GitHub.")
README_HOST = ("The app can also run as a hosted copy for people you invite "
               "([ADR 21](docs/adr/0021-multi-user-cloud-deployment.md)). With `ACE_MODE=hosted`, people sign in, each "
               "brings their own key, and the server never uses yours. [`deploy/`](deploy/README.md) describes one "
               "small AWS server for it with OpenTofu, and says how to apply it. It costs money to run. It has been "
               "deployed three times and signed in to.")
README_SETTINGS = (
    "| `ACE_MODE` | `local` (the default) or `hosted`. A hosted copy also needs `ACE_OIDC_ISSUER`, "
    "`ACE_OIDC_CLIENT_ID`, `ACE_OIDC_CLIENT_SECRET` and `ACE_PUBLIC_URL`, and does not start without them. "
    "`ACE_OIDC_SIGNED_OUT_URL` is optional: the provider's own sign-out page, where signing out then sends the browser. See "
    "[`deploy/`](deploy/README.md) |",
    "| `ACE_REQUESTS_PER_MINUTE`, `ACE_ENGINES`, `ACE_BOT_ENGINES` | On a hosted copy: each user's ceiling of requests "
    "a minute (360), and how many Stockfish processes serve analysis and the bot |",
)
# deploy/README.md: what its paragraph on the applies says of the third
DEPLOY_THIRD = ("The third apply, on 2026-12-22 with version 0.4.2, made that alarm, and when it was set off by hand "
                "both of its emails arrived.")
DEPLOY_README = ("**It has been applied three times.** The first time was on 2026-12-19, in `us-east-2`. The page answered over "
                 "HTTPS, the operator signed in through Cognito, and it was taken down the same day. The second was on "
                 "2026-12-21, with version 0.4.1, and the operator signed in and used it. Two things went wrong the "
                 "first time. A rule's description held a character AWS refuses, which is fixed. And the account's organisation "
                 "refused the alarm's topic in `us-east-1`, so that copy ran without an alarm. The alarm has since "
                 "moved to the copy's own region: see step 4. " + DEPLOY_THIRD + " GitHub scans the description on "
                 "every push.")
# deploy/README.md, Take it down: what stays
DEPLOY_STAYS = ("Three things stay, at about $2 a month, and the next `tofu apply` is meant to use them again, which has "
                "not been tried:")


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
            if ln[0] in " \t#>" or ln.startswith("```"):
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

    def groups(self, heading):
        """The bullets under each paragraph that heads them: [(paragraph, [bullets])]."""
        out = []
        for b in self.by[heading]:
            if b[0] == "p":
                out.append((b[1], []))
            elif b[0] == "li":
                if not out:
                    raise records.RecordError(f"{self.rel}, {heading}: a bullet before any line that heads it")
                out[-1][1].append(b[1])
        return out


def count(rel, line):
    return records.read(rel).split("\n").count(line)


def lines_once(prefix, specs):
    for rel, line, *n in specs:
        records.expect(f"{prefix}{rel}: the line {line.strip()!r}", count(prefix + rel, line), n[0] if n else 1)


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


def read():
    adrs = {a["n"]: a for a in records.adrs()}
    a = adrs[21]
    records.expect("ADR 21", (a["n"], a["title"], a["status"], a["date"]), ADR21_EXPECTED)
    rec = Record(ADR21, ADR21_SHAPE)
    head, ctx = rec.table("Context")
    records.expect("ADR 21, Context: the table's columns", head, CONTEXT_HEAD)
    head, mode = rec.table("Hosted mode")
    records.expect("ADR 21, Hosted mode: the table's columns", head, MODE_HEAD)
    records.expect("ADR 21, Hosted mode: the areas", tuple(r[0] for r in mode), AREAS)
    head, server = rec.table("The server")
    records.expect("ADR 21, The server: the table's columns", head, SERVER_HEAD)
    records.expect("ADR 21, The server: the parts", tuple(r[0] for r in server), SERVER_PARTS)
    records.expect("ADR 21, What OpenTofu describes: the bullets under each of its two lines",
                   tuple(len(b) for _, b in rec.groups("What OpenTofu describes")), DESCRIBES)
    records.expect("ADR 21, Alternatives: its groups",
                   tuple((p.strip("*"), len(b)) for p, b in rec.groups("Alternatives")), ALT_GROUPS)
    records.expect("ADR 21, A deploy: its steps are numbered 1 to 5",
                   tuple(p[:2] for p in rec.p("A deploy")[:5]), ("1.", "2.", "3.", "4.", "5."))
    records.expect("ADR 21, A deploy: the paragraph after its steps", rec.p("A deploy")[5], records.plain(A21_AMENDED_23))
    if PLAN_STATUS_19 not in records.read("PLAN.md").split("\n")[4]:
        raise records.RecordError(f"PLAN.md: its Status line no longer says {PLAN_STATUS_19!r}")
    for box in (PLAN_DEPLOYED_19, PLAN_BOOTSTRAP_19):
        if box not in records.read("PLAN.md").split("\n"):
            raise records.RecordError(f"PLAN.md, phase 19: no longer has the line {box!r}")
    if DEPLOY_STAYS not in records.read(DEPLOY + "README.md"):
        raise records.RecordError(f"deploy/README.md: no longer says {DEPLOY_STAYS!r}")
    if NOT_RUN not in rec.p("Decision")[1]:
        raise records.RecordError(f"ADR 21, Decision: its second paragraph no longer says {NOT_RUN!r}")
    if SECOND not in rec.p("Decision")[1]:
        raise records.RecordError(f"ADR 21, Decision: its second paragraph no longer names {SECOND}; the diagram says "
                                  "it names the second apply")
    if THIRD not in rec.p("Decision")[1]:
        raise records.RecordError(f"ADR 21, Decision: its second paragraph no longer names {THIRD}; the diagram says "
                                  "it names the third apply")
    if not rec.p("Decision")[1].startswith(DECIDED):
        raise records.RecordError(f"ADR 21, Decision: its second paragraph no longer begins {DECIDED!r}")
    cons = rec.li("Consequences")
    records.expect("ADR 21, Consequences: the bullets on what is not yet done, and done since", tuple(cons[-4:-2]),
                   (NOT_DONE, DONE_SINCE))
    records.expect("ADR 21, Consequences: the bullet on what the alarm sees", cons[13], ALARM_SEES)
    records.expect("ADR 21, What OpenTofu describes: the bullet on the log group and the alarm",
                   rec.groups("What OpenTofu describes")[0][1][3], ALARM_LISTED)
    if ADR_KINDS not in rec.groups("What OpenTofu describes")[1][1][6]:
        raise records.RecordError(f"ADR 21, What OpenTofu describes: no longer says {ADR_KINDS!r}; the diagram says "
                                  "it does, and the files mark three kinds")
    if (not cons[-1].startswith("**Tests:**") or not cons[-2].startswith(FOUND)
            or not cons[-5].startswith("**Records amended:**")):
        raise records.RecordError("ADR 21, Consequences: its last four bullets are no longer Records amended, Not "
                                  "yet done, Done since and Tests")

    # ---- the backend and the page
    lines_once("", CODE_LINES)
    lines_once("", PAGE_LINES)
    app = records.read(APP_PY).split("\n")
    records.expect(f"{APP_PY}: the layers a request passes, in the order they are added",
                   tuple(ln for ln in app if "app.add_middleware(" in ln), MIDDLEWARE)
    records.expect(f"{APP_PY}: places that drop a user's settings", sum("users.pop(" in ln for ln in app), 1)
    records.expect(f"{APP_PY}: the kinds of work held to one at a time",
                   tuple(re.findall(r'_take\(request, "(\w+)"\)', "\n".join(app))), tuple(k for k, _ in BUSY))
    limits = records.read(HOSTED + "limits.py")
    m = re.search(r"^BUSY = \{\n(.*?)\n\}", limits, re.M | re.S)
    records.expect(f"{HOSTED}limits.py: BUSY", tuple(re.findall(r'^    "(\w+)": "([^"]+)",$', m.group(1) if m else "", re.M)),
                   BUSY)
    signin = records.read(HOSTED + "signin.py")
    fin = signin[signin.index("    async def finish("):signin.index("    async def close(")]
    records.expect(f"{HOSTED}signin.py, finish: why a token signs nobody in",
                   tuple(x for x in re.findall(r'raise SignInFailed\("([^"]+)"\)', fin)), TOKEN_CHECKS)
    if re.search(r"\bjwt\b|cryptography|jose|\bverify\b", signin):
        raise records.RecordError(f"{HOSTED}signin.py now names a signature check; the diagram says there is none")
    records.expect("policies/config/data.json: the providers of the hosted mode",
                   tuple(json.loads(records.read("policies/config/data.json"))["modes"]["hosted"]["providers"]),
                   HOSTED_OFFERS)
    tests = records.read("backend/tests/test_hosted.py")
    records.expect("backend/tests/test_hosted.py: its test functions",
                   len(re.findall(r"^(?:async )?def test_\w+\(", tests, re.M)), HOSTED_TESTS)
    for name in TESTS_NAMED:
        if not re.search(rf"^(?:async )?def {name}\(", tests, re.M):
            raise records.RecordError(f"backend/tests/test_hosted.py: no {name}")
    if re.search(r"amazonaws|boto", tests):
        raise records.RecordError("backend/tests/test_hosted.py now names AWS; the plan says no test reaches it")

    # ---- deploy/
    for rel, expected in RESOURCES:
        found = tuple(f"{t}.{n}" for t, n in re.findall(r'^resource "(\w+)" "(\w+)" \{', records.read(DEPLOY + rel), re.M))
        records.expect(f"{DEPLOY}{rel}: the resources it describes", found, expected)
    tf = sorted([p.name for p in (records.ROOT / "deploy").glob("*.tf")]
                + ["bootstrap/" + p.name for p in (records.ROOT / "deploy" / "bootstrap").glob("*.tf")])
    records.expect("deploy: its .tf files, and bootstrap's", tf, sorted(r for r, _ in RESOURCES))
    lines_once(DEPLOY, DEPLOY_LINES)
    records.expect("deploy/*.tf: lines that name a provider, an alias or a region of their own",
                   tuple((rel, ln) for rel, _ in RESOURCES if not rel.startswith("bootstrap/")
                         for ln in records.read(DEPLOY + rel).split("\n") if re.search(ELSEWHERE, ln)), ())
    made = sum(len(v) for rel, v in RESOURCES if not rel.startswith("bootstrap/"))
    records.expect("deploy/: the resources its files describe, which deploy/README.md calls what the plan makes",
                   made, PLAN_MAKES)
    records.expect(f"deploy/README.md: lines that say \"The plan makes {PLAN_MAKES} things.\"",
                   sum(f"The plan makes {PLAN_MAKES} things." in ln
                       for ln in records.read(DEPLOY + "README.md").split("\n")), 1)
    for said in STEP4:
        if said not in records.read(DEPLOY + "README.md"):
            raise records.RecordError(f"deploy/README.md, step 4: no longer says {said!r}")
    records.expect("deploy: the findings marked as intended for Trivy",
                   tuple((rel, i) for rel, _ in RESOURCES
                         for i in re.findall(r"^#trivy:ignore:(\S+)$", records.read(DEPLOY + rel), re.M)), TRIVY_IGNORED)
    for rel in ("README.md", "terraform.tfvars.example", "backend.hcl.example", ".terraform.lock.hcl",
                "bootstrap/.terraform.lock.hcl"):
        records.read(DEPLOY + rel)
    if DEPLOY_README not in records.read(DEPLOY + "README.md").split("\n"):
        raise records.RecordError(f"deploy/README.md: no longer says {DEPLOY_README!r}")

    # ---- the deploy job
    wf = records.read(CHECKS)
    job = wf[wf.index("\n  deploy:\n"):]
    records.expect(f"{CHECKS}: the deploy job's named steps", tuple(re.findall(r"^      - name: (.+)$", job, re.M)),
                   DEPLOY_STEPS)
    records.expect(f"{CHECKS}: the versions of OpenTofu and Trivy",
                   tuple(re.findall(r'^  (TOFU_VERSION|TRIVY_VERSION): "([^"]+)"$', wf, re.M)), TOOLS)
    for line in CHECK_LINES:
        records.expect(f"{CHECKS}: the line {line.strip()!r}", wf.split("\n").count(line), 1)
    if re.search(r"aws-actions|AWS_ACCESS|role-to-assume|tofu (plan|apply)", wf):
        raise records.RecordError(f"{CHECKS} now names an AWS credential, a plan or an apply")

    # ---- the plan and the README
    plan = records.read("PLAN.md").split("\n")
    for line in (PLAN_REQ20, PLAN_TESTING):
        if line not in plan:
            raise records.RecordError(f"PLAN.md: no longer has the line {line!r}")
    items, done = phase(17, "A hosted copy for invited users")
    records.expect("PLAN.md, phase 17: its boxes", tuple(t for t, _ in items), PLAN_PHASE17)
    records.expect("PLAN.md, phase 17: its open boxes", tuple(x for t, x in items if not t), PLAN_OPEN)
    records.expect("PLAN.md, phase 17: its four ticked boxes that state a run", tuple(x for t, x in items[9:13] if t),
                   PLAN_RUN)
    records.expect("PLAN.md, phase 17: its fourteenth box, the alarm", items[13], (True, PLAN_ALARM))
    records.expect("PLAN.md, phase 17: its last box, the game against the rules bot", items[-1], (True, PLAN_GAME))
    records.expect("PLAN.md, phase 17: its last box but one, the third apply", items[-2], (True, PLAN_THIRD))
    records.expect("PLAN.md, phase 17: its box on app-v0.4.2 ends " + repr(PLAN_WAIT),
                   items[-3][0] and items[-3][1].startswith("Publish `app-v0.4.2`") and items[-3][1].endswith(PLAN_WAIT),
                   True)
    records.expect("PLAN.md, phase 18: its ticked box on a real key",
                   (True, PLAN_18_KEY) in phase(18, "The selected piece")[0], True)
    status = [ln for ln in plan if ln.startswith("**Status:**")]
    records.expect("PLAN.md: its Status line says " + repr(PLAN_STATUS_17),
                   len(status) == 1 and PLAN_STATUS_17 in status[0], True)
    readme = records.read("README.md").split("\n")
    records.expect("README.md: its Status line says " + repr(README_STATUS_17),
                   sum(ln.startswith("**Status:**") and README_STATUS_17 in ln for ln in readme), 1)
    for line in (README_HOST,) + README_SETTINGS:
        if line not in readme:
            raise records.RecordError(f"README.md: no longer has the line {line!r}")
    return {"adr": a, "rec": rec, "ctx": ctx, "mode": mode, "server": server, "items": items, "done": done}


# ---------------------------------------------------------------------------------------------- layout helpers
def row_cards(c, x, y, w, gap, specs, size=S, widths=None):
    """A row of cards of equal height, measured over every card in the row. specs: (title, body, accent, kwargs)."""
    n = len(specs)
    ws = widths or [(w - (n - 1) * gap) / n] * n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, **{k_: v for k_, v in k.items() if k_ not in ("dash", "anchor")})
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
    """items: (label, key, extra). Wraps at x1. Returns the y below."""
    c.text(x0, y + 15, "Status", 15, "faint", bold=True)
    px0 = x0 + 80
    px = px0
    for lab, key, extra in items:
        lw = text_width(lab, 13.5, True) + 8
        pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        px += c.status(px, y, key, extra) + 26
    return y + 42


def code_list(names):
    return ", ".join(f"`{n}`" for n in names)


def q(s):
    return f"\"{s}\""


# ---------------------------------------------------------------------------------------------- the diagram
def build():
    r = read()
    a, rec = r["adr"], r["rec"]
    mode = {row[0]: row[1] for row in r["mode"]}
    server = {row[0]: row[1] for row in r["server"]}
    items = r["items"]
    signin = rec.li("Sign-in")
    hosted_li = rec.li("Hosted mode")
    describes = rec.groups("What OpenTofu describes")
    cons = rec.li("Consequences")

    def on(pid):
        return linked(poster_link(pid), pid)

    c = Canvas(ID, "The hosted copy: who gets in, what each user has of their own, and one server on AWS",
               "A third way to run the same code (ADR 21). With `ACE_MODE=hosted` the backend lets in only people who "
               "have signed in, keeps a provider, a model and keys for each of them, holds each to limits, and "
               "refuses what would let one user see or spend another's. `deploy/` describes one small AWS server "
               "for it with OpenTofu. **Built, tested with a pretend sign-in provider, and deployed three times**: "
               "the description was applied to an AWS account on 2026.12.19, the operator signed in through Cognito, "
               "and it was taken down the same day; it was applied again on 2026.12.21 with 0.4.1, and the operator "
               "signed in and used it; and a third time on 2026.12.22 with 0.4.2 and a heartbeat alarm in the copy's "
               "own region. That alarm read OK, and both of its emails arrived when the operator set it off by hand. "
               "The first alarm was never made, and the first two copies ran without one. The local app is "
               "unchanged.",
               W, "ADR 21 (whole: every section, its three tables, every bullet); PLAN.md (phase 17, every box; "
               "Requirements, row 20; Testing, The hosted mode; the Status line); README.md (Host a copy for others; "
               "Settings, two rows); deploy/README.md (the paragraph “It has been applied three times”; step 3's count; "
               "step 4, three sentences; Take it down, one sentence). Read as a check: "
               "`backend/ace/hosted/` (config.py, gate.py, limits.py, signin.py), `backend/ace/api/app.py`, "
               "`backend/ace/engine.py` (the pools), `backend/ace/api/security.py` and `backend/ace/games/lichess.py` "
               "(one line each), `backend/tests/test_hosted.py` (test names and their count), "
               "`frontend/src/app/Gate.tsx`, `session.ts`, `App.tsx`, `api.ts` and `frontend/src/main.tsx` (nine lines), "
               "`deploy/*.tf` and `deploy/bootstrap/main.tf` (every resource; some settings), `deploy/start.sh.tftpl`, "
               "`.github/workflows/checks.yml` (the `deploy` job)")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    G = 30
    y = c.y

    y = status_strip(c, X0, X1, y, [
        ("ADR 21", a["status"].lower(), a["date"].replace("-", ".")),
        ("The hosted mode in the backend and the page (PLAN.md, phase 17)", "built", ""),
        (f"`test_hosted.py`, {HOSTED_TESTS} test functions (PLAN.md, Testing)", "tested", "a pretend sign-in provider"),
        ("`deploy/`, \"formatted and valid\" (PLAN.md, phase 17)", "built", ""),
        ("Applied to an AWS account (PLAN.md, phase 17; ADR 21)", "tried",
         "2026.12.19, taken down; again 2026.12.21; a third time 2026.12.22"),
        ("A new version deployed: 0.4.1 (PLAN.md, phase 17)", "tried", "2026.12.21"),
        ("0.4.2 deployed, with the heartbeat alarm (PLAN.md, phase 17)", "tried", "2026.12.22"),
        ("A sign-in through Cognito in a real browser", "tried", "the operator's report, 2026.12.19"),
        ("A sign-in to the third copy", "untested", "no record says"),
        ("The heartbeat alarm applied: it read OK, and both of its emails arrived (PLAN.md, phase 17; ADR 21, Done "
         "since)", "tried", "2026.12.22, set off by hand"),
        ("The alarm firing because the app or the server stopped", "untested", "no record says"),
        ("The first alarm, from `us-east-1` (PLAN.md, phase 17)", "superseded",
         "never made; the first two copies ran without one"),
        ("An apply that uses what a take-down kept (deploy/README.md)", "untested", "the record: \"not been tried\""),
        ("A quick game against the rules bot, on the copy running 0.4.2 (PLAN.md, phase 17)", "tried",
         "the operator's report, 2026.12.23"),
        ("The page's wait over a limit, on a hosted copy (PLAN.md, phase 17)", "untested",
         "the plan: \"may not have run\""),
        ("The `deploy` job on GitHub, and Trivy (PLAN.md, phase 17)", "tried", "2026.12.18"),
        ("`app-v0.3.0` published, and tried as a hosted copy that lets nobody in (PLAN.md, phase 17)", "tried",
         "2026.12.18"),
        ("Two real people at once", "untested", ""),
        ("AWS's prices checked against the estimate", "planned", ""),
    ])
    y += c.para(X0, y, WW,
                "**Accepted means decided.** **Built** is what PLAN.md ticks in phase 17: its first nine boxes. **Tested** is the "
                "automated tests: " + q(records.plain(PLAN_TESTING[2:])) + " (PLAN.md, Testing). **Tried** is what six "
                "more ticked boxes state: " + q(PLAN_RUN[0]) + "; " + q(PLAN_RUN[1]) + "; " + q(PLAN_RUN[2]) + "; "
                + q(PLAN_RUN[3]) + "; " + q(PLAN_ALARM) + "; " + q(PLAN_THIRD) + ". The sign-ins are the operator's "
                "reports. No record says a key was typed or a position analysed on the first copy; of the second, "
                "PLAN.md's phase 18 ticks: " + q(PLAN_18_KEY) + "; of the third, no record says that anyone signed "
                "in to it. ADR 21, Decision: " + q(rec.p("Decision")[1]) + " That paragraph names the second and "
                "the third apply, and so does ADR 21's Done since, below. The plan leaves two boxes open, drawn "
                "below as not done: " + q(PLAN_OPEN[0]) + ", and " + q(PLAN_OPEN[1]) + ". The alarm's box is "
                "ticked, so the heartbeat alarm is drawn tried: the records say it was applied, read OK, and that "
                "both of its emails arrived when the operator set it off by hand. No record says it has fired "
                "because the app or the server stopped. The box on `app-v0.4.2` ends: " + q(PLAN_WAIT) + ". The "
                "last box: " + q(PLAN_GAME) + ". So the game is drawn tried and the wait untested. The "
                "diagram ran no test, no `tofu` and no scan, and read no account, run or registry.", 14.5,
                "muted") + 12
    y += c.para(X0, y, WW, "**Decision (ADR 21):** " + rec.p("Decision")[0], 15, "ink") + 34

    # ================================================================================== picture 1: a request
    y = band(c, X0, y, "A request on a hosted copy: who is let in, and what is each user's own (ADR 21, Hosted mode)",
             status="tested", extra="a pretend sign-in provider; and run on a server, 2026.12.19, 2026.12.21 and 2026.12.22")
    y += c.para(X0, y, WW, "Left to right, the layers a request passes. The order of the three in the backend is read "
                "from `api/app.py` when this is built: the log, the check of `Host` and `Origin`, then the sign-in "
                "gate. Dashed red arrows are refusals, with the status each gives. Caddy and the server are ADR 21's "
                "description; they ran on 2026.12.19, when \"the page answered over HTTPS\", and on 2026.12.21, when, "
                "signed out, it \"answered over HTTPS as `v0.4.1` and refused settings and logs\" (ADR 21, Done "
                "since; PLAN.md, phase 17), and on 2026.12.22, when, signed out, it \"" + THIRD_ANSWERED + "\" "
                "(PLAN.md, phase 17). No record says a limit was reached or a session ran out on any of the three "
                "copies.",
                14, "muted") + 26
    top = y + 10
    BW, AG = 330, 76                                  # the browser's card; the gap an arrow crosses
    sx = X0 + BW + AG                                 # the server region
    SWID = X1 - sx
    SP = 26
    CW = 320                                          # Caddy
    kx = sx + SP + CW + AG                            # the backend region
    KW = X1 - SP - kx
    KP = 24
    cw = (KW - 2 * KP - 3 * AG) / 4
    xs = [kx + KP + i * (cw + AG) for i in range(4)]
    ry = top + 44 + 40
    row1 = [
        ("1 · Is the caller allowed? (ADR 1)", [
            "ADR 21, Sign-in: " + q(signin[6]),
            "Read at build: `LocalOnly` in `api/security.py`, unchanged. The start script sets `ACE_ALLOWED_HOSTS` "
            "and `ACE_ALLOWED_ORIGINS` to the copy's own name.",
        ], "teal"),
        ("2 · Is someone signed in? (the gate)", [
            "**Sign-in:** " + mode["Sign-in"] + " (ADR 21, Hosted mode.)",
            "Read at build: `hosted/gate.py`. `OPEN` is `/api/v1/health` and `/api/v1/session`; any other address "
            "under `/api/` needs the cookie `__Host-ace_session` of a live session.",
        ], "violet"),
        ("3 · Within the limits?", [
            "**Limits:** " + mode["Limits"] + " (ADR 21, Hosted mode.)",
            hosted_li[5] + " " + hosted_li[4],
            "Read at build: `REQUESTS_A_MINUTE = 360` in a window of 60 seconds, counted in the gate; one each of "
            + code_list(k for k, _ in BUSY) + ", taken in the route; `STALE_SECONDS = 300`.",
        ], "violet"),
        ("4 · The user's own settings", [
            "**Settings:** " + mode["Settings"] + ". **Keys:** " + mode["Keys"] + ". (ADR 21, Hosted mode.)",
            "**The operator's keys:** " + mode["The operator's keys"] + ".",
            "Read at build: `_settings` in `api/app.py` gives each signed-in user a `Settings({}, HOSTED_PROVIDERS)`, "
            "kept under the user's ID. " + on("B5") + " draws providers and keys.",
        ], "teal"),
    ]
    h1 = max(c.card(0, 0, cw, t, b, draw=False, size=S) for t, b, _ in row1)
    browser = ("The browser", [
        "The page asks `/api/v1/session` first, and shows the sign-in page until someone is signed in (ADR 21, "
        "Hosted mode, Sign-in).",
        "It holds the session cookie and no token. Games, layout and the checklist are kept here: " + q(rec.li("Context")[1]),
        "Read at build: `main.tsx` renders `Gate`, which shows `SignIn` or `App`.",
    ])
    caddy = ("Caddy, in front", [
        "**HTTPS:** " + server["HTTPS"] + " (ADR 21, The server.)",
        "Read at build, in `deploy/start.sh.tftpl`: `reverse_proxy ace:8000`; ports 80 and 443 published; "
        "`admin off`.",
    ])
    hb = c.card(0, 0, BW, browser[0], browser[1], draw=False, size=S)
    hc = c.card(0, 0, CW, caddy[0], caddy[1], draw=False, size=S, status="tried")
    h1 = max(h1, hb - 84, hc - 44)
    for x, (t, b, acc) in zip(xs, row1):
        c.card(x, ry, cw, t, b, accent=acc, h=h1, size=S, anchor="request-" + t[0])
    c.card(X0, top + 44, BW, browser[0], browser[1], accent="brown", h=h1 + 40, size=S)
    c.card(sx + SP, top + 44, CW, caddy[0], caddy[1], accent="grey", h=h1 + 40, size=S, status="tried",
           status_extra="2026.12.19, 2026.12.21 and 2026.12.22")
    ay = ry + 34
    c.arrow([(X0 + BW, ay), (sx + SP, ay)], "brown", label="HTTPS")
    c.arrow([(sx + SP + CW, ay), (xs[0], ay)], "brown", label="HTTP")
    for i in range(3):
        c.arrow([(xs[i] + cw, ay), (xs[i + 1], ay)], "brown")
    # refusals
    REF = 78
    for i, lab in enumerate(("403 · \"This caller is not allowed.\"", "401 · \"Sign in to use ACE.\"",
                             "429 · with `Retry-After`")):
        mx = xs[i] + cw / 2
        c.arrow([(mx, ry + h1), (mx, ry + h1 + REF - 24)], "red", dash="6 4")
        c.label(mx, ry + h1 + REF - 8, lab, "red", 12.5)
    # row 2: what every user shares
    r2y = ry + h1 + REF + 62
    shared = [
        ("Stockfish, in two pools", [
            "**Stockfish:** " + mode["Stockfish"] + ". (ADR 21, Hosted mode.)",
            hosted_li[3],
            "Read at build: `EnginePool` and `BotPool` in `engine.py`; sized by `ACE_ENGINES`, else the processors "
            "but one, and by `ACE_BOT_ENGINES`, else 1.",
        ], "blue"),
        ("The cache, shared", [
            hosted_li[1],
            "**Clear the cache:** " + mode["Clear the cache"] + ".",
            "Read at build: the clear button's address answers 403, \"This is not offered on a hosted copy.\" "
            + on("B1") + " draws ADR 6 and its amendment.",
        ], "teal"),
        ("The policies, told the mode", [
            hosted_li[0],
            "**Custom address, Ollama:** " + mode["Custom address, Ollama"] + ".",
            "Read at build: `Guard(mode=mode)`. " + on("B4") + " draws the check and the cases.",
        ], "violet"),
        ("The log, and Lichess", [
            "**Log stream:** " + mode["Log stream"] + ". **Log level:** " + mode["Log level"] + ". **Health in the "
            "log:** " + mode["Health in the log"] + ". (" + on("B6") + " draws the log.)",
            "**Lichess:** " + mode["Lichess"] + ". Read at build: `COOLDOWN_SECONDS = 60` in `games/lichess.py`.",
        ], "teal"),
        ("Out to the provider the user chose", [
            cons[3],
            cons[2],
            f"{len(HOSTED_OFFERS)} providers are offered (`policies/config/data.json`, read at build): "
            + ", ".join(HOSTED_OFFERS) + ". The server calls no address a user gives (ADR 21; " + on("B5") + ").",
        ], "pink"),
    ]
    sw_ = (KW - 2 * KP - 4 * 26) / 5
    h2 = max(c.card(0, 0, sw_, t, b, draw=False, size=S) for t, b, _ in shared)
    for i, (t, b, acc) in enumerate(shared):
        c.card(kx + KP + i * (sw_ + 26), r2y, sw_, t, b, accent=acc, h=h2, size=S)
    c.arrow([(xs[3] + cw / 2, ry + h1), (xs[3] + cw / 2, r2y)], "teal",
            label="the request goes on, under this user", lpos=0.42)
    c.text(kx + KP, r2y - 14, "Shared by every user of the copy", 14, "faint", bold=True)
    pbot = r2y + h2 + KP
    c.region(kx, ry - 40, KW, pbot - ry + 40, "The backend, `ACE_MODE=hosted`: the image of ADR 20, one process", "teal")
    sbot = pbot + SP
    c.region(sx, top, SWID, sbot - top, "The server: one EC2 instance, two containers (ADR 21, The server) · described, "
             "ran on 2026.12.19, 2026.12.21 and 2026.12.22", "grey")
    y = sbot + 18
    y += c.para(X0, y, WW, "**Source:** " + mode["Source"] + ". Read at build: the `Dockerfile` sets `ACE_REVISION`, "
                "`hosted/config.py` makes the link `…/tree/<commit>` from it, and both the sign-in page and the "
                "page's footer show it (" + on("B8") + " draws the image). " + hosted_li[2] + " Read at build: a "
                "hosted copy with one of `ACE_OIDC_ISSUER`, `ACE_OIDC_CLIENT_ID`, `ACE_OIDC_CLIENT_SECRET` or "
                "`ACE_PUBLIC_URL` missing raises `NotConfigured` before the app is made. **When a user's keys go, read at "
                "build:** `forget` in `api/app.py` is the one place that drops a user's settings and keys, with what "
                "the limits counted. Sign-out calls it when the session was the user's last. The gate calls it too: "
                "at the top of a request, at most once in `SWEEP_SECONDS = 60`, for each user `Sessions.ended()` "
                "names, those whose last session ran out. So a key goes when the last session ends, by signing out "
                "or by running out, as the record's row says; the sweep is tested; no record says a session ran out on any real copy.", 14,
                "muted") + 40

    # ================================================================================== picture 2: the sign-in
    y = band(c, X0, y, "The sign-in: the backend does the exchange, and the page never sees a token (ADR 21, Sign-in)",
             status="tried", extra="real sign-ins by the operator, 2026.12.19 and 2026.12.21; the tests use a pretend provider")
    top = y + 6
    PW = 1500                                         # the sequence picture
    lx = [X0 + 110, X0 + PW / 2, X0 + PW - 110]
    heads = (("The browser", "brown"), ("The backend", "teal"), ("Cognito, or another provider", "pink"))
    for x, (lab, acc) in zip(lx, heads):
        c.label(x, top + 14, f"**{lab}**", acc, 14)
    steps = (
        (0, 1, "brown", "1 · GET /auth/login"),
        (1, 2, "teal", "2 · reads the provider's settings"),
        (1, 0, "teal", "3 · 303 to the provider, and a sign-in cookie"),
        (0, 2, "brown", "4 · the person signs in"),
        (2, 0, "pink", "5 · back, with a code and the state"),
        (0, 1, "brown", "6 · GET /auth/callback"),
        (1, 2, "teal", "7 · the code, the verifier, the secret"),
        (2, 1, "pink", "8 · an ID token"),
        (1, 0, "teal", "9 · 303 to /, and the session cookie"),
    )
    SY = 50
    sy0 = top + 74
    for x, (_, acc) in zip(lx, heads):
        c.line(x, top + 30, x, sy0 + len(steps) * SY - 20, acc, 1.6, dash="3 5")
    for i, (frm, to, acc, lab) in enumerate(steps):
        yy = sy0 + i * SY
        c.arrow([(lx[frm], yy), (lx[to], yy)], acc, label=lab, lpos=0.5 if abs(frm - to) == 1 else 0.25)
    seq_bot = sy0 + len(steps) * SY
    TX = X0 + PW + 40
    TW = X1 - TX
    trows = [
        ["1", "The browser to the backend", "`GET /auth/login`: the **Sign in** link of the sign-in page. `/auth` is "
         "outside `/api`, so it can be reached signed out.", "`app.py`; `Gate.tsx`"],
        ["2", "The backend to the provider", "Once: `<issuer>/.well-known/openid-configuration`. The issuer it names "
         "must be the one set, and both endpoints must be `https`.", "`signin.py`, `_discover`"],
        ["3", "The backend to the browser", "A redirect to the provider with the client, the address to come back "
         "to, the scope `openid email`, a state, a nonce and a PKCE challenge (`S256`); and the cookie "
         "`__Host-ace_signin` holding the state, for 600 seconds. At most 500 sign-ins are under way at once.",
         "`signin.py`, `start`; `app.py`"],
        ["4, 5", "The browser and the provider", "The person signs in on the provider's own page, and is sent back "
         "to `/auth/callback` with a code and the state. On Cognito only an invited person can.",
         "`deploy/signin.tf`: `allow_admin_create_user_only = true`"],
        ["6", "The browser to the backend", "**Checked:** the sign-in cookie equals the state, and the state is one "
         "the backend began, not yet finished and not too old. A sign-in can be finished once. Else "
         "`/?signin=failed`.", "`app.py`, `signed_in`; `signin.py`, `expected`"],
        ["7", "The backend to the provider", "The code, the address, the PKCE verifier, and the client's ID and "
         "secret, to the token endpoint over TLS.", "`signin.py`, `finish`"],
        ["8", "The provider to the backend", "An ID token. **Checked:** its issuer, its audience, its expiry, its "
         "nonce, and that it names someone. **Not checked: its signature** (ADR 21, Sign-in, below).",
         "`signin.py`, `finish`: " + str(len(TOKEN_CHECKS)) + " refusals"],
        ["9", "The backend to the browser", "The cookie `__Host-ace_session`: `HttpOnly`, `Secure`, `SameSite=Lax`, "
         "eight hours; the sign-in cookie is cleared. Sessions are held in memory, at most 5,000.",
         "`signin.py`, `cookie`, `open`"],
    ]
    th = c.table(TX, top, [("#", 56, {"bold": True}), ("From, to", 250), ("What moves, and what is checked", TW - 306 - 330),
                           ("Read at build in", 330)], trows, size=13.5, anchor="sign-in-steps")
    th += 10 + c.para(TX, top + th + 10, TW, "The steps are the diagram's reading of `hosted/signin.py` and "
                      "`api/app.py`, with the lines they rest on held as literals. The numbers on the arrows are "
                      "the rows. The tests use a pretend provider; the two real sign-ins are the plan's record of "
                      "the operator's reports, of the first copy and of the second.", 13, "muted")
    y = max(seq_bot, top + th) + 26
    y += row_cards(c, X0, y, WW, G, [
        ("Sign-in (ADR 21): the first five points", signin[:5], "violet", {}),
        ("Sign-in (ADR 21): the last four points", signin[5:], "violet", {}),
        ("The page (`Gate.tsx`, `App.tsx`, read at build)", [
            "ADR 21, Sign-in: " + q(signin[8]),
            "Read at build: the sign-in page has the heading \"What this server sees\" and four points, the last "
            "\"Your games stay in your browser.\"; a link to `/auth/login`; and a link to the source.",
            "Signed in, the page shows the email address and **Sign out**, which is a `POST` to `/auth/logout`, and "
            "a footer: \"Positions and questions pass through this server to the AI provider you choose.\"",
            "PLAN.md, phase 17, ticked: " + q(items[6][1]) + ". " + on("C1") + " draws the page of the local app.",
        ], "brown", {"status": "built"}),
        (f"Tests (ADR 21, Consequences; `test_hosted.py`, {HOSTED_TESTS} test functions)", [
            cons[-1],
            "Tests of these names exist (checked at build, not what they assert): " + code_list(TESTS_NAMED) + ".",
            "PLAN.md, Testing: \"No test reaches AWS, and nothing tests the deploy from GitHub.\" The diagram ran none of them.",
        ], "green", {"status": "tested", "status_extra": "a pretend sign-in provider"}),
    ]) + 40

    # ================================================================================== picture 3: AWS
    y = band(c, X0, y, "What OpenTofu describes in the AWS account, and how the state is kept (ADR 21; `deploy/`)",
             status="tried", extra="applied 2026.12.19, taken down; again 2026.12.21 with 0.4.1, both with no alarm; "
             "a third time 2026.12.22 with 0.4.2 and the heartbeat alarm")
    y += c.para(X0, y, WW, "Every box in the account is a description in `deploy/`: the resources of each file are "
                "read when this is built. **It was applied on 2026.12.19 and taken down, applied again on 2026.12.21 with "
                "0.4.1, and a third time on 2026.12.22 with 0.4.2 and the heartbeat alarm.** The first: the description \"" + NOT_RUN + "\" (ADR 21, Decision.) " + cons[-2]
                + " (ADR 21, Consequences.) The second: " + q(PLAN_RUN[3]) + " (PLAN.md, phase 17.) deploy/README.md, "
                "Take it down: " + q(DEPLOY_STAYS) + " the data disk and its key, and the user pool; the state's "
                "bucket and key stay too. No record says whether the second or the third apply used them. The "
                "third: " + q(PLAN_THIRD) + " (PLAN.md, phase 17.) **The alarm came with the third apply:** on "
                "2026.12.22 it became a heartbeat in the copy's own region, drawn in the last row of the account. "
                + q(DEPLOY_THIRD) + " (deploy/README.md.) " + q(PLAN_ALARM) + " (PLAN.md, phase 17.) The diagram ran "
                "no `tofu` and read no account.", 14, "muted") + 26
    top = y + 10
    OW = 520                                          # the operator's column
    ax = X0 + OW + 90
    AW = X1 - ax
    APD = 26
    res = dict(RESOURCES)
    acw = (AW - 2 * APD - 3 * 26) / 4
    axs = [ax + APD + i * (acw + 26) for i in range(4)]
    net = [
        ("The server (`server.tf`)", [
            "**Machine:** " + server["Machine"] + ". **System:** " + server["System"] + ".",
            "**Programs:** " + server["Programs"] + ".",
            "**Containers:** " + server["Containers"] + ". **Updates:** " + server["Updates"] + ".",
            "Read at build: `t4g.small` by default; the image `al2023-ami-kernel-default-arm64`; "
            "`user_data_replace_on_change = true`.",
        ], "teal"),
        ("The network and its ports (`network.tf`)", [
            "**Open ports:** " + server["Open ports"] + ".",
            "Read at build: a network `10.20.0.0/24` with one public subnet; inward rules for 443 and 80, an "
            "outward rule for 443, and the default security group closed; a fixed address.",
        ], "grey"),
        ("The data disk (`server.tf`)", [
            "**Disk:** " + server["Disk"] + ".",
            "Read at build: `aws_ebs_volume.data`, `encrypted = true`, `prevent_destroy = true`. The start script "
            "mounts it at `/data` and keeps the cache and Caddy's certificate on it.",
        ], "teal"),
        ("Credentials and the secret (`server.tf`)", [
            "**Secret:** " + server["Secret"] + ". **Credentials:** " + server["Credentials"] + ".",
            "Read at build: the parameter `/ace/oidc-client-secret`; `http_tokens = \"required\"`, "
            "`http_put_response_hop_limit = 1`; the role's statement `ReportItsHeartbeat` allows "
            "`cloudwatch:PutMetricData` where `cloudwatch:namespace` is the heartbeat's.",
        ], "red"),
    ]
    out = [
        ("The name (`network.tf`)", [
            rec.p("The name")[0],
            "Read at build: `aws_route53_record.ace`, the one resource in Route 53's zone.",
        ], "pink"),
        ("Sign-in: a Cognito user pool (`signin.tf`)", [
            "ADR 21 lists \"" + describes[0][1][1] + "\". " + signin[0],
            "Read at build: " + code_list(res["signin.tf"]) + "; only the code flow, with the scopes `openid` and "
            "`email`; the client has a secret.",
        ], "pink"),
        ("The log, the alarm and the budget (`watch.tf`)", [
            "**Log:** " + server["Log"] + ".",
            "ADR 21 lists \"" + describes[0][1][3] + "\", and \"" + describes[0][1][4] + "\".",
            "Read at build: the log is kept 30 days; the budget is $30 by default, with an email at 80%; the alarm "
            "`ace-down`, its topic and its email are in the row below. `watch.tf` describes no Route 53 health "
            "check, and no file of `deploy/` names a second provider or region.",
            "[[amber|The first alarm was never made, and the first two copies ran without one; the third has the "
            "heartbeat alarm.]] PLAN.md, phase 17, ticked: " + q(PLAN_ALARM) + ".",
        ], "grey"),
        ("Not in the description", [
            describes[1][1][4],
            "ADR 21, The name: OpenTofu \"does not register a domain or create a zone.\"",
            cons[14],
        ], "amber"),
    ]
    hn = max(c.card(0, 0, acw, t, b, draw=False, size=S) for t, b, _ in net)
    ho = max(c.card(0, 0, acw, t, b, draw=False, size=S) for t, b, _ in out)
    # the operator's column
    ospecs = [
        ("The operator's computer", [
            describes[1][1][5],
            describes[1][1][3],
            "Read at build: `deploy/terraform.tfvars.example` and `backend.hcl.example` exist. The diagram never "
            "reads the two real files, or `deploy/.terraform`.",
        ], "brown", {}),
        ("The state (`versions.tf`, `deploy/bootstrap`)", [
            describes[1][1][0],
            describes[1][1][1],
            "Read at build: `key_provider \"aws_kms\"`, `method \"aes_gcm\"`, and `enforced = true` for the state "
            "and for the plan; `use_lockfile = true`. `bootstrap/main.tf` describes the bucket "
            "`ace-state-<account>`, with versions kept and `prevent_destroy`, and the key. Since ADR 23 it also "
            "describes GitHub as an identity provider and two roles for the deploy from GitHub, "
            "`aws_iam_role.deploy` and its policy: read at build as resources only. PLAN.md, phase 19, ticked: \""
            + records.plain(PLAN_BOOTSTRAP_19[6:]) + "\".",
        ], "blue", {}),
        ("GitHub checks the description (`checks.yml`, job `deploy`)", [
            describes[1][1][6],
            "Read at build, its steps: " + "; ".join(DEPLOY_STEPS) + ". OpenTofu " + TOOLS[0][1] + " and Trivy "
            + TOOLS[1][1] + ", each checked against a SHA-256.",
            "The findings marked as intended, read at build: " + code_list(sorted({i for _, i in TRIVY_IGNORED}))
            + f", {len(TRIVY_IGNORED)} marks of {len({i for _, i in TRIVY_IGNORED})} kinds, all in `network.tf`. "
            "The record above says three kinds too: `watch.tf` has had no mark since the alarm's topic was "
            "encrypted with the copy's key (2026.12.22).",
            "PLAN.md, phase 17, ticked: " + q(PLAN_RUN[0]) + ".",
        ], "pink", {"status": "tried", "status_extra": "on GitHub, 2026.12.18"}),
    ]
    # the heartbeat: the server, the metric, the alarm, the topic, the email. All read from deploy/ at build.
    beat = [
        ("1 · The server asks the app, once a minute (`start.sh.tftpl`)", [
            "ADR 21, Hosted mode, Health in the log: " + q(mode["Health in the log"]) + ".",
            "Read at build: the start script writes `/usr/local/bin/ace-heartbeat` and a systemd timer, "
            "`ace-heartbeat.timer`, with `OnBootSec=60` and `OnUnitActiveSec=60`, and enables it beside the two "
            "containers.",
            "The script asks `https://<name>/api/v1/health` with `curl --resolve <name>:443:127.0.0.1`: through "
            "Caddy, under the app's name, without leaving the server.",
        ], "teal"),
        ("2 · It reports 1 or 0 to CloudWatch (`start.sh.tftpl`, `server.tf`)", [
            "Read at build: `healthy=0`, then `healthy=1` when `curl` succeeded; then `aws cloudwatch "
            "put-metric-data` with that value, in the copy's region.",
            "The metric is `Healthy` in the namespace `ACE/Hosted` (`watch.tf`), handed to the start script by "
            "`server.tf`.",
            "The server's role may do it: `cloudwatch:PutMetricData`, limited by `cloudwatch:namespace` to that "
            "namespace (the statement `ReportItsHeartbeat`).",
        ], "teal"),
        ("3 · The alarm `ace-down` (`watch.tf`)", [
            "Read at build: `aws_cloudwatch_metric_alarm.down` on that metric: `statistic = \"Minimum\"`, "
            "`period = 60`, `evaluation_periods = 3`, `LessThanThreshold` with `threshold = 1`, and "
            "`treat_missing_data = \"breaching\"`.",
            "deploy/README.md, step 4: " + q(STEP4[0]),
            "Read at build: `alarm_actions` and `ok_actions` both name the topic.",
            "ADR 21, Done since, of 2026-12-22: \"the alarm read OK\".",
        ], "amber"),
        ("4 · The topic `ace-alarm` (`watch.tf`, `server.tf`)", [
            "Read at build: `aws_sns_topic.alarm`, with `kms_master_key_id` the copy's own key.",
            "The key's policy has the statement `TheAlarmWritesToItsEncryptedTopic`: `cloudwatch.amazonaws.com` "
            "may use the key, with `kms:Decrypt` and `kms:GenerateDataKey*`.",
            "ADR 21, Consequences: \"Its topic is encrypted with the copy's key.\"",
        ], "pink"),
        ("5 · An email to the operator (`watch.tf`)", [
            "Read at build: `aws_sns_topic_subscription.operator`, `protocol = \"email\"`, to `var.operator_email`.",
            "deploy/README.md, step 4: " + q(STEP4[1]),
            "PLAN.md, phase 17, of 2026.12.22: \"when the operator set it off by hand both of its emails "
            "arrived\".",
        ], "brown"),
    ]
    BG = 64                                           # the gap an arrow crosses between the heartbeat's cards
    bcw = (AW - 2 * APD - 4 * BG) / 5
    hbt = max(c.card(0, 0, bcw, t, b, draw=False, size=S, status="tried") for t, b, _ in beat)
    sees = ("**What this alarm does not see.** ADR 21, Consequences: " + q(ALARM_SEES) + " deploy/README.md, step 4: "
            + q(STEP4[2].strip()) + " **Status:** applied and tried by the operator on 2026.12.22, with the third "
            "copy. ADR 21, Done since: " + q(DONE_THIRD) + " The records say it was set off by hand; none says it "
            "has fired because the app or the server stopped, or how it was set off. Every part is in the copy's "
            "own region: `versions.tf` has one `provider \"aws\"`, and no resource names another. The diagram "
            "checked none of this in an account.")
    hsee = c.para(0, 0, AW - 2 * APD, sees, 13.5, "muted", draw=False)
    oh = sum(c.card(0, 0, OW, t, b, draw=False, size=S, **k) for t, b, _, k in ospecs) + 2 * 22
    spare = max(0.0, (top + 44 + oh)
                - (top + 44 + 40 + hn + 26 + 44 + ho + 26 + 44 + hbt + 16 + hsee + APD)) / 2
    hn, ho = hn + spare, ho + spare
    ny = top + 44 + 40
    for x, (t, b, acc) in zip(axs, net):
        c.card(x, ny, acw, t, b, accent=acc, h=hn, size=S)
    oy = ny + hn + 26 + 44
    for x, (t, b, acc) in zip(axs, out):
        c.card(x, oy, acw, t, b, accent=acc, h=ho, size=S, dash="6 4" if acc == "amber" else None)
    c.region(ax + APD - 12, ny - 36, AW - 2 * APD + 24, hn + 36 + 14, "One EC2 instance in a network of its own", "teal")
    by = oy + ho + 26 + 44
    for i, (t, b, acc) in enumerate(beat):
        bx = ax + APD + i * (bcw + BG)
        c.card(bx, by, bcw, t, b, accent=acc, h=hbt, size=S, status="tried", status_extra="2026.12.22",
               anchor="heartbeat-" + t[0])
        if i:
            c.arrow([(bx - BG, by + 34), (bx, by + 34)], "amber")
    c.text(ax + APD, by - 14, "The heartbeat alarm: the server, a metric, an alarm, a topic, an email, all in the "
           "copy's own region · applied on 2026.12.22, with the third copy", 14, "faint", bold=True)
    c.para(ax + APD, by + hbt + 16, AW - 2 * APD, sees, 13.5, "muted")
    abot = by + hbt + 16 + hsee + APD
    c.region(ax, top, AW, abot - top, "The AWS account · described in `deploy/`, applied on 2026.12.19 and taken down, "
             "again on 2026.12.21, and on 2026.12.22 with the heartbeat alarm", "grey")
    ob = stack(c, X0, top + 44, OW, ospecs, gap=22)
    c.arrow([(X0 + OW, top + 44 + 60), (ax, top + 44 + 60)], "brown", dash="6 4", label="tofu apply")
    y = max(abot, ob) + 20
    y += c.para(X0, y, WW, "`deploy/` holds " + ", ".join(f"`{f}` ({len(v)})" for f, v in RESOURCES if v)
                + " resources, and `versions.tf`, `variables.tf` and `outputs.tf` with none; `start.sh.tftpl` is what "
                "the server runs once when it starts. Without `bootstrap`'s, they are " + str(PLAN_MAKES) + ": "
                "deploy/README.md, step 3, \"The plan makes " + str(PLAN_MAKES) + " things.\" "
                + describes[1][1][2] + " Read at build: "
                "`required_version = \"~> 1.13\"` and the AWS provider `~> 6.0`, which are ranges; both "
                "`.terraform.lock.hcl` files exist. " + rec.p("What OpenTofu describes")[0] + " "
                + "; ".join(describes[0][1]) + ".", 14, "muted") + 26
    y += row_cards(c, X0, y, WW, G, [
        ("A deploy (ADR 21): its five steps", rec.p("A deploy")[:5] + [
            "Steps 1 to 3 were done for 0.3.0, applied on 2026.12.19 and taken down the same day; a new version, "
            "0.4.1, was applied on 2026.12.21, and 0.4.2 on 2026.12.22 (PLAN.md, phase 17, its boxes on publishing, "
            "applying and deploying). " + on("B8") + " draws how a tag becomes a published image, and the four published. No "
            "record says whether either of those two applies replaced a running instance or made a new one, or that "
            "a deploy was taken back.",
            rec.p("A deploy")[5] + " That deploy was **tried** once, on 2026.12.23: PLAN.md, phase 19, ticks \""
            + records.plain(PLAN_DEPLOYED_19[6:]) + "\", and its Status line says \"" + records.plain(PLAN_STATUS_19)
            + "\" So the description was applied a fourth and a fifth time, by GitHub; the three in this card's "
            "status are the operator's, by hand. The run is the plan's record: the diagram read no run and no account. No diagram "
            "draws ADR 23 whole yet."], "grey",
         {"bullets": False, "status": "tried",
          "status_extra": "0.3.0, 2026.12.19; 0.4.1, 2026.12.21; 0.4.2, 2026.12.22"}),
        ("deploy/README.md, and README.md", [
            q(records.plain(DEPLOY_README)) + " (deploy/README.md)",
            q(records.plain(README_HOST)) + " (README.md, Host a copy for others.) Its Status line says the description \""
            + README_STATUS_17 + "\".",
            "README.md, Settings, has two rows for it: `ACE_MODE`, and `ACE_REQUESTS_PER_MINUTE`, `ACE_ENGINES`, "
            "`ACE_BOT_ENGINES`. " + on("B5") + " draws that table.",
            "Read at build: the code also reads `ACE_OIDC_SIGNED_OUT_URL`, which the start script sets to Cognito's "
            "sign-out page. ADR 21, Sign-in, and README.md's row both name it as optional, after the four that must "
            "be there.",
        ], "brown", {}),
    ], widths=[(WW - G) * 0.42, (WW - G) * 0.58]) + 40

    # ================================================================================== the rules, whole
    y = band(c, X0, y, "Hosted mode: the rules (ADR 21's table, whole; the right column is the diagram's own)",
             status="tested", extra="a pretend sign-in provider")
    code = {
        "Sign-in": "`hosted/gate.py`: `OPEN`, and 401 with \"Sign in to use ACE.\" `Gate.tsx` asks `/session` first.",
        "Settings": "`api/app.py`, `_settings`: one `Settings` for each user's ID.",
        "Keys": "`Settings({}, HOSTED_PROVIDERS)`; `forget` drops it, called by `sign_out` and by the gate's "
                "`sweep`, at most once in 60 seconds, for users whose last session ran out.",
        "The operator's keys": "`api/app.py`: \"A hosted copy ignores the keys in its environment: …\", a warning.",
        "Custom address, Ollama": "`settings.py`: `HOSTED_PROVIDERS`; the policy's `modes` (B4, B5).",
        "Log stream": "`api/app.py`: `_local_only`, 403, \"This is not offered on a hosted copy.\"",
        "Clear the cache": "The same `_local_only`; the two addresses are its only callers.",
        "Log level": "`logs.py` (B6): `TRACE` becomes `DEBUG`; `u:` and the first 8 hex digits of a SHA-256 of the "
                     "user's ID.",
        "Health in the log": "`api/logged.py`: `HEALTH`, passed as `quiet` (B6).",
        "Limits": "`hosted/limits.py`: 360 a minute, a window of 60 seconds; `BUSY` has " + code_list(k for k, _ in BUSY)
                  + ". 429 with `Retry-After`.",
        "Stockfish": "`engine.py`: `EnginePool`, `BotPool`. A request borrows one and gives it back in a `finally`.",
        "Lichess": "`games/lichess.py`: `COOLDOWN_SECONDS = 60`. The diagram did not read its queue.",
        "Source": "`hosted/config.py`: `SOURCE`, and `/tree/<commit>` from `ACE_REVISION`.",
    }
    records.expect("the diagram's notes on the hosted-mode rules", tuple(code), AREAS)
    MW = 1900
    top = y
    hm = c.table(X0, top, [("Area", 220, {"bold": True}), ("Rule (ADR 21, Hosted mode)", MW - 220 - 640),
                           ("In the code, read at build", 640)],
                 [[row[0], row[1], code[row[0]]] for row in r["mode"]], size=S, accent="violet", anchor="hosted-rules")
    hm += 10 + c.para(X0, top + hm + 10, MW, rec.p("Hosted mode")[0] + " (ADR 21, Hosted mode, its first line.)", 13.5,
                      "muted")
    rb = stack(c, X0 + MW + 40, top, WW - MW - 40, [
        ("Under the table (ADR 21, Hosted mode): every point", hosted_li, "violet", {}),
        ("The server (ADR 21's table, whole)", [f"**{p}:** {ch}" for p, ch in r["server"]], "teal",
         {"status": "tried",
          "status_extra": "ran 2026.12.19 and 2026.12.21, no alarm; and 2026.12.22, with the heartbeat alarm"}),
    ], size=S)
    y = max(top + hm, rb) + 40

    # ================================================================================== the record, the rest
    y = band(c, X0, y, "ADR 21. " + a["title"] + ": the rest of the record, whole", status=a["status"].lower(),
             extra=a["date"].replace("-", "."))
    ctxp = rec.p("Context")
    CWD = 1700
    top = y
    hc_ = c.table(X0, top, [(CONTEXT_HEAD[0], 240, {"bold": True}), (CONTEXT_HEAD[1], 600), (CONTEXT_HEAD[2], CWD - 840)],
                  r["ctx"], size=S, anchor="one-user")
    hc_ += 10 + c.para(X0, top + hc_ + 10, CWD, "ADR 21, Context: its table, whole. " + ctxp[1], 13.5, "muted")
    cb = stack(c, X0 + CWD + 40, top, WW - CWD - 40, [
        ("Context (ADR 21)", [ctxp[0], ctxp[2]] + ["• " + x for x in rec.li("Context")] + [ctxp[3], ctxp[4]], "grey",
         {"bullets": False}),
    ])
    y = max(top + hc_, cb) + 30
    half = (len(cons) + 1) // 2
    y += row_cards(c, X0, y, WW, G, [
        (f"Consequences (ADR 21): the first {half}", cons[:half], "blue", {}),
        (f"Consequences (ADR 21): the other {len(cons) - half}", cons[half:], "blue", {}),
    ]) + 30
    alts = rec.groups("Alternatives")
    y += row_cards(c, X0, y, WW, G, [
        (f"Alternatives (ADR 21): {p.strip('*').lower()}", b, "grey", {"dash": "4 3"}) for p, b in alts
    ] + [("Sources (ADR 21)", rec.li("Sources"), "grey", {})]) + 30
    y += row_cards(c, X0, y, WW, G, [
        (f"PLAN.md, phase 17: A hosted copy for invited users ({sum(t for t, _ in items)} of {len(items)} boxes ticked)",
         [("[[blue|ticked]] " if t else "[[red|open]] ") + x for t, x in items] + [r["done"]], "amber", {"dash": "7 4"}),
        ("Not done, done since, and what the first apply found", [
            cons[-4] + " (ADR 21, Consequences.)",
            cons[-3] + " (ADR 21, Consequences.)",
            cons[-2] + " (ADR 21, Consequences.)",
            "PLAN.md, the Status line: " + q(PLAN_STATUS_17),
            "PLAN.md, Requirements, row 20: \"" + PLAN_REQ20.split(" | ")[1] + "\", ADR 21, phase 17.",
            "So what is drawn **tried** is the `deploy` job, the published image, three applies, and the heartbeat "
            "alarm. The applies: on 2026.12.19, taken down the same day, and on 2026.12.21 with 0.4.1, each signed "
            "in to by the operator; and on 2026.12.22 with 0.4.2. The alarm, applied with the third: \"" + ALARM_SEEN
            + "\" (PLAN.md, phase 17). **Untested**: two people at once, the bookmark on the hosted page, a sign-in "
            "to the third copy, the page's wait over a limit on a hosted copy, the alarm firing because something "
            "stopped, and an apply that uses what a take-down kept, which deploy/README.md says \"has not been "
            "tried\"; no record says whether the second or the third apply did. What is **tested** is the backend's hosted mode, with a pretend sign-in provider and a fake model. "
            "`deploy/` has no test of its own: the plan says it is \"formatted and valid\" and that GitHub's job "
            "passed, neither of which the diagram checked.",
        ], "red", {}),
        ("Records amended (ADR 21, Consequences), and where each is drawn", [
            cons[-5],
            "ADR 1 and ADR 6: " + on("B1") + ". ADR 4: " + on("B5") + ". ADR 5: " + on("B4") + ". ADR 16: " + on("H3")
            + ". ADR 17 and ADR 18: " + on("B6") + ". ADR 19: " + on("B7") + ". ADR 20: " + on("B8") + ". Each "
            "amendment is drawn with its record.",
            on("B8") + " draws the image this copy runs; " + on("H3") + " draws `deploy/` in the repository and the "
            "`deploy` job among the workflows; " + on("H2") + " draws phase 17 in the plan.",
        ], "grey", {}),
    ]) + 30
    return c
