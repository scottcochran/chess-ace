# The server: one EC2 instance that runs two containers, the app's image and Caddy in front of it (ADR 21).
#
# It is never changed in place. A new image digest, a new system image or a change to its start script replaces it.
# The data disk and the address outlive it.

data "aws_caller_identity" "me" {}

data "aws_partition" "here" {}

# Amazon Linux 2023 for ARM, the newest. When Amazon publishes a new one, the next apply replaces the server.
data "aws_ssm_parameter" "system_image" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64"
}

# One key of the account's own, for the two disks, the secret, the log and the alarm's topic.
resource "aws_kms_key" "ace" {
  description             = "ACE hosted copy: disks, the sign-in secret, the log, the alarm"
  enable_key_rotation     = true
  deletion_window_in_days = 30
  policy                  = data.aws_iam_policy_document.key.json
}

resource "aws_kms_alias" "ace" {
  name          = "alias/ace"
  target_key_id = aws_kms_key.ace.key_id
}

data "aws_iam_policy_document" "key" {
  statement {
    sid       = "TheAccountDecidesWhoUsesTheKey"
    actions   = ["kms:*"]
    resources = ["*"]

    principals {
      type        = "AWS"
      identifiers = ["arn:${data.aws_partition.here.partition}:iam::${data.aws_caller_identity.me.account_id}:root"]
    }
  }

  statement {
    sid       = "TheLogGroupIsEncryptedWithIt"
    actions   = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"]
    resources = ["*"]

    principals {
      type        = "Service"
      identifiers = ["logs.${var.region}.amazonaws.com"]
    }

    condition {
      test     = "ArnEquals"
      variable = "kms:EncryptionContext:aws:logs:arn"
      values   = ["arn:${data.aws_partition.here.partition}:logs:${var.region}:${data.aws_caller_identity.me.account_id}:log-group:${local.log_group}"]
    }
  }

  # CloudWatch publishes the alarm's change of state to a topic encrypted with this key.
  statement {
    sid       = "TheAlarmWritesToItsEncryptedTopic"
    actions   = ["kms:Decrypt", "kms:GenerateDataKey*"]
    resources = ["*"]

    principals {
      type        = "Service"
      identifiers = ["cloudwatch.amazonaws.com"]
    }
  }
}

# The sign-in client's secret, where the server can read it and nothing else can.
resource "aws_ssm_parameter" "client_secret" {
  name        = "/ace/oidc-client-secret"
  description = "The secret of the ACE sign-in client"
  type        = "SecureString"
  key_id      = aws_kms_key.ace.arn
  value       = aws_cognito_user_pool_client.ace.client_secret
}

# What the server may do: be reached through Systems Manager, write its log, read that one secret, and report its
# heartbeat.
resource "aws_iam_role" "server" {
  name               = "ace-server"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy_attachment" "session_manager" {
  role       = aws_iam_role.server.name
  policy_arn = "arn:${data.aws_partition.here.partition}:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

data "aws_iam_policy_document" "server" {
  statement {
    sid       = "WriteItsLog"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.ace.arn}:*"]
  }

  statement {
    sid       = "ReadTheOneSecret"
    actions   = ["ssm:GetParameter"]
    resources = [aws_ssm_parameter.client_secret.arn]
  }

  statement {
    sid       = "DecryptThatSecret"
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.ace.arn]

    condition {
      test     = "StringEquals"
      variable = "kms:EncryptionContext:PARAMETER_ARN"
      values   = [aws_ssm_parameter.client_secret.arn]
    }
  }

  # PutMetricData names no resource, so the namespace is what limits it.
  statement {
    sid       = "ReportItsHeartbeat"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = [local.heartbeat_namespace]
    }
  }
}

resource "aws_iam_role_policy" "server" {
  name   = "ace-server"
  role   = aws_iam_role.server.id
  policy = data.aws_iam_policy_document.server.json
}

resource "aws_iam_instance_profile" "server" {
  name = "ace-server"
  role = aws_iam_role.server.name
}

resource "aws_ebs_volume" "data" {
  availability_zone = local.zone
  size              = var.data_gigabytes
  type              = "gp3"
  encrypted         = true
  kms_key_id        = aws_kms_key.ace.arn

  tags = { Name = "ace-data" }

  lifecycle {
    # The cache is paid-for results. Destroying it takes a deliberate edit here.
    prevent_destroy = true
  }
}

locals {
  start = templatefile("${path.module}/start.sh.tftpl", {
    region         = var.region
    name           = var.name
    image          = var.image
    caddy_image    = var.caddy_image
    issuer         = local.issuer
    client_id      = aws_cognito_user_pool_client.ace.id
    secret_name    = aws_ssm_parameter.client_secret.name
    signed_out_url = local.signed_out_url
    log_group      = local.log_group
    log_level      = var.log_level
    per_minute     = var.requests_per_minute
    namespace      = local.heartbeat_namespace
    metric         = local.heartbeat_metric
    data_volume    = replace(aws_ebs_volume.data.id, "-", "")
  })
}

resource "aws_instance" "ace" {
  ami                         = data.aws_ssm_parameter.system_image.insecure_value
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.public.id
  vpc_security_group_ids      = [aws_security_group.web.id]
  iam_instance_profile        = aws_iam_instance_profile.server.name
  user_data                   = local.start
  user_data_replace_on_change = true
  monitoring                  = true

  # No SSH key: the operator connects through Systems Manager.

  metadata_options {
    # A session token is needed, and the answer does not travel one hop further, so a container cannot ask
    # for the server's credentials.
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type = "gp3"
    volume_size = 16
    encrypted   = true
    kms_key_id  = aws_kms_key.ace.arn
  }

  credit_specification {
    # Burst above the baseline only with earned credits, so the month's cost has a ceiling.
    cpu_credits = "standard"
  }

  tags = { Name = "ace" }

  lifecycle {
    # The replacement starts only after the old server has let go of the data disk and the address.
    create_before_destroy = false
  }

  # The start script writes to the log group and reads the secret with the role, so both are there first.
  depends_on = [aws_cloudwatch_log_group.ace, aws_iam_role_policy.server]
}

resource "aws_volume_attachment" "data" {
  device_name = "/dev/sdf"
  volume_id   = aws_ebs_volume.data.id
  instance_id = aws_instance.ace.id
  # The server is replaced, never repaired, so the disk is taken from it without waiting to be asked.
  stop_instance_before_detaching = true
}

resource "aws_eip_association" "ace" {
  instance_id   = aws_instance.ace.id
  allocation_id = aws_eip.ace.id
}
