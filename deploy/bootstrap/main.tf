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
