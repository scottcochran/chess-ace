# Made once, before anything else: the bucket OpenTofu keeps its state in, and the key it encrypts the state with
# (ADR 21). deploy/ cannot make them itself, because it needs them to start.
#
#   cd deploy/bootstrap && tofu init && tofu apply -var region=us-east-2
#
# This configuration keeps its own small state in a file beside it, which git ignores. It holds no secret. Keep it:
# without it OpenTofu no longer knows that it made the bucket and the key.

terraform {
  required_version = "~> 1.13"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

variable "region" {
  description = "The AWS region for the state. The same as the server's is simplest."
  type        = string
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      project = "ace-chess-tutor"
      managed = "opentofu"
    }
  }
}

data "aws_caller_identity" "me" {}

resource "aws_kms_key" "state" {
  description             = "ACE hosted copy: OpenTofu encrypts its state with this"
  enable_key_rotation     = true
  deletion_window_in_days = 30
}

resource "aws_kms_alias" "state" {
  name          = "alias/ace-state"
  target_key_id = aws_kms_key.state.key_id
}

resource "aws_s3_bucket" "state" {
  bucket = "ace-state-${data.aws_caller_identity.me.account_id}"

  lifecycle {
    prevent_destroy = true
  }
}

# Earlier versions are kept, so a state that was overwritten by mistake can be had back.
resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "state" {
  bucket = aws_s3_bucket.state.id

  rule {
    id     = "keep-ninety-days-of-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 90
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}

# OpenTofu has already encrypted the state. This encrypts it once more, at rest in the bucket.
resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.state.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

data "aws_iam_policy_document" "tls_only" {
  statement {
    sid       = "RefuseAnythingButTLS"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [aws_s3_bucket.state.arn, "${aws_s3_bucket.state.arn}/*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "state" {
  bucket = aws_s3_bucket.state.id
  policy = data.aws_iam_policy_document.tls_only.json

  depends_on = [aws_s3_bucket_public_access_block.state]
}

output "bucket" {
  description = "For backend.hcl."
  value       = aws_s3_bucket.state.bucket
}

output "state_key" {
  description = "For terraform.tfvars."
  value       = aws_kms_key.state.arn
}

# ---------------------------------------------------------------------------------------------------------------------
# Deploying from GitHub (ADR 23). GitHub signs in with a short-lived token and no stored key, as one of two roles.
# Each role trusts one GitHub environment of one repository and nothing else. They are made here, from the operator's
# computer, so that a deploy from GitHub cannot change its own rights.

# How GitHub's token names the repository: the start of its subject. GitHub says what it is for a repository:
#   gh api repos/OWNER/NAME/actions/oidc/customization/sub -q .sub_claim_prefix
# This repository's holds the owner's and the repository's numbers beside their names, so a repository that later
# takes the same name is not trusted. An older repository's is repo:OWNER/NAME.
variable "subject" {
  description = "The start of the subject of GitHub's token for the repository whose two environments may take the roles."
  type        = string
  default     = "repo:scottcochran@5066685/chess-ace@1501404034"

  validation {
    condition     = can(regex("^repo:[A-Za-z0-9_.-]+(@[0-9]+)?/[A-Za-z0-9_.-]+(@[0-9]+)?$", var.subject))
    error_message = "The subject starts repo:OWNER/NAME, or repo:OWNER@NUMBER/NAME@NUMBER."
  }
}

data "aws_partition" "here" {}

locals {
  account  = data.aws_caller_identity.me.account_id
  arn      = "arn:${data.aws_partition.here.partition}"
  github   = "token.actions.githubusercontent.com"
  provider = "${local.arn}:iam::${local.account}:oidc-provider/${local.github}"
  roles = {
    plan  = "ace-deploy-plan"
    apply = "ace-deploy"
  }
  # The GitHub environment each role trusts (ADR 23, Two steps).
  environments = {
    plan  = "hosted-plan"
    apply = "hosted"
  }
  # What deploy/ names, which this configuration does not make.
  server_role = "${local.arn}:iam::${local.account}:role/ace-server"
  state_file  = "${aws_s3_bucket.state.arn}/ace/hosted.tfstate"
  # The values of terraform.tfvars and backend.hcl, which the operator writes once by hand (deploy/README.md).
  values = "${local.arn}:ssm:${var.region}:${local.account}:parameter/ace/deploy/values"
}

# An account holds one identity provider for GitHub, whichever project made it. Where one is there already, set
# make_github_provider to false: the roles then trust that one, and this configuration neither changes nor removes it.
variable "make_github_provider" {
  description = "Whether to make GitHub's identity provider. False when the account already has one."
  type        = bool
  default     = true
}

resource "aws_iam_openid_connect_provider" "github" {
  count          = var.make_github_provider ? 1 : 0
  url            = "https://${local.github}"
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_policy_document" "trust" {
  for_each = local.environments

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.provider]
    }

    condition {
      test     = "StringEquals"
      variable = "${local.github}:aud"
      values   = ["sts.amazonaws.com"]
    }

    # One environment of one repository. No branch, pull request or fork has this subject.
    condition {
      test     = "StringEquals"
      variable = "${local.github}:sub"
      values   = ["${var.subject}:environment:${each.value}"]
    }
  }
}

resource "aws_iam_role" "deploy" {
  for_each = local.roles

  name                 = each.value
  description          = "ACE hosted copy: GitHub's ${local.environments[each.key]} environment takes this (ADR 23)"
  assume_role_policy   = data.aws_iam_policy_document.trust[each.key].json
  max_session_duration = 3600

  # IAM refuses a role whose trust names a provider that is not there yet.
  depends_on = [aws_iam_openid_connect_provider.github]
}

# What both roles may do: read what deploy/ describes, read the state and hold its lock, and read the private values.
# Reading has no narrower form than the whole of a service's descriptions, so these name actions and not resources.
data "aws_iam_policy_document" "read" {
  statement {
    sid = "ReadWhatIsDescribed"
    actions = [
      "budgets:Describe*",
      "budgets:ListTagsForResource",
      "budgets:ViewBudget",
      "cloudwatch:DescribeAlarms",
      "cloudwatch:ListTagsForResource",
      "cognito-idp:Describe*",
      "cognito-idp:Get*",
      "cognito-idp:List*",
      "ec2:Describe*",
      "iam:GetInstanceProfile",
      "iam:GetRole",
      "iam:GetRolePolicy",
      "iam:ListAttachedRolePolicies",
      "iam:ListInstanceProfilesForRole",
      "iam:ListRolePolicies",
      "kms:DescribeKey",
      "kms:GetKeyPolicy",
      "kms:GetKeyRotationStatus",
      "kms:ListAliases",
      "kms:ListResourceTags",
      "logs:DescribeLogGroups",
      "logs:ListTagsForResource",
      "route53:GetChange",
      "route53:GetHostedZone",
      "route53:ListResourceRecordSets",
      "route53:ListTagsForResource",
      "sns:GetSubscriptionAttributes",
      "sns:GetTopicAttributes",
      "sns:ListTagsForResource",
      "ssm:DescribeParameters",
      "ssm:ListTagsForResource",
    ]
    resources = ["*"]
  }

  statement {
    sid     = "ReadTheParameters"
    actions = ["ssm:GetParameter", "ssm:GetParameters"]
    resources = [
      "${local.arn}:ssm:${var.region}:${local.account}:parameter/ace/*",
      # Amazon's own, which names the newest system image.
      "${local.arn}:ssm:${var.region}::parameter/aws/service/ami-amazon-linux-latest/*",
    ]
  }

  # The sign-in client's secret is a parameter encrypted with the copy's own key, and reading it is part of a plan.
  statement {
    sid       = "DecryptTheCopysParameters"
    actions   = ["kms:Decrypt"]
    resources = ["${local.arn}:kms:${var.region}:${local.account}:key/*"]

    condition {
      test     = "ForAnyValue:StringEquals"
      variable = "kms:ResourceAliases"
      values   = ["alias/ace"]
    }

    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["ssm.${var.region}.amazonaws.com"]
    }
  }

  statement {
    sid       = "FindTheState"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.state.arn]
  }

  statement {
    sid       = "ReadTheState"
    actions   = ["s3:GetObject"]
    resources = [local.state_file]
  }

  # A plan holds the lock too, so that it does not read a state that is being written.
  statement {
    sid       = "HoldTheLock"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${local.state_file}.tflock"]
  }

  # OpenTofu decrypts the state with this key, and encrypts the plan it writes on the runner.
  statement {
    sid       = "UseTheStatesKey"
    actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
    resources = [aws_kms_key.state.arn]
  }
}

# What only the applying role may do: what a deploy changes. A deploy replaces the server, and takes the data disk
# and the address from the old one to the new. Anything else in a plan stops the deploy before this role is taken.
data "aws_iam_policy_document" "apply" {
  source_policy_documents = [data.aws_iam_policy_document.read.json]

  statement {
    sid       = "WriteTheState"
    actions   = ["s3:PutObject"]
    resources = [local.state_file]
  }

  statement {
    sid       = "EncryptTheState"
    actions   = ["kms:Encrypt"]
    resources = [aws_kms_key.state.arn]
  }

  # Starting a server names its subnet, security group, image, disk and network interface, which have no one tag
  # in common. So this is held to the region, and to tagging only what it starts.
  statement {
    sid       = "StartTheNewServer"
    actions   = ["ec2:RunInstances"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "aws:RequestedRegion"
      values   = [var.region]
    }
  }

  statement {
    sid       = "TagWhatItStarts"
    actions   = ["ec2:CreateTags"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "ec2:CreateAction"
      values   = ["RunInstances"]
    }
  }

  statement {
    sid       = "GiveTheServerItsRole"
    actions   = ["iam:PassRole"]
    resources = [local.server_role]

    condition {
      test     = "StringEquals"
      variable = "iam:PassedToService"
      values   = ["ec2.amazonaws.com"]
    }
  }

  # The old server, and the disk it gives up: only what carries the project's tag.
  statement {
    sid = "ReplaceTheProjectsServer"
    actions = [
      "ec2:AttachVolume",
      "ec2:DetachVolume",
      "ec2:ModifyInstanceAttribute",
      "ec2:ModifyInstanceCreditSpecification",
      "ec2:ModifyInstanceMetadataOptions",
      "ec2:MonitorInstances",
      "ec2:StopInstances",
      "ec2:TerminateInstances",
    ]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "aws:ResourceTag/project"
      values   = ["ace-chess-tutor"]
    }
  }

  # An address is joined to a server's network interface, which carries no tag.
  statement {
    sid       = "MoveTheAddress"
    actions   = ["ec2:AssociateAddress", "ec2:DisassociateAddress"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "aws:RequestedRegion"
      values   = [var.region]
    }
  }

  # The two disks are encrypted with the copy's own key, which EC2 uses on this role's behalf.
  statement {
    sid = "LetEC2UseTheCopysKey"
    actions = [
      "kms:CreateGrant",
      "kms:Decrypt",
      "kms:GenerateDataKeyWithoutPlaintext",
      "kms:ReEncryptFrom",
      "kms:ReEncryptTo",
    ]
    resources = ["${local.arn}:kms:${var.region}:${local.account}:key/*"]

    condition {
      test     = "ForAnyValue:StringEquals"
      variable = "kms:ResourceAliases"
      values   = ["alias/ace"]
    }

    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["ec2.${var.region}.amazonaws.com"]
    }
  }

  # Said outright, whatever is allowed above or added later: a deploy never touches what lets it deploy.
  statement {
    sid    = "NeverItsOwnRights"
    effect = "Deny"
    actions = [
      "iam:*",
    ]
    resources = concat([local.provider], [for name in values(local.roles) : "${local.arn}:iam::${local.account}:role/${name}"])
  }

  statement {
    sid    = "NeverTheStatesBucketOrKey"
    effect = "Deny"
    actions = [
      "kms:DisableKey",
      "kms:PutKeyPolicy",
      "kms:ScheduleKeyDeletion",
      "s3:DeleteBucket",
      "s3:DeleteBucketPolicy",
      "s3:PutBucketPolicy",
    ]
    resources = [aws_s3_bucket.state.arn, aws_kms_key.state.arn]
  }
}

resource "aws_iam_role_policy" "deploy" {
  for_each = local.roles

  name   = each.value
  role   = aws_iam_role.deploy[each.key].id
  policy = each.key == "apply" ? data.aws_iam_policy_document.apply.json : data.aws_iam_policy_document.read.json
}

output "plan_role" {
  description = "For the secret AWS_ROLE of the GitHub environment hosted-plan."
  value       = aws_iam_role.deploy["plan"].arn
}

output "deploy_role" {
  description = "For the secret AWS_ROLE of the GitHub environment hosted."
  value       = aws_iam_role.deploy["apply"].arn
}
