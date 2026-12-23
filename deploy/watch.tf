# What tells the operator that something is wrong: the log, an alarm on the app's heartbeat, and a budget (ADR 21).

locals {
  log_group = "/ace/hosted"
}

resource "aws_cloudwatch_log_group" "ace" {
  name              = local.log_group
  retention_in_days = 30
  kms_key_id        = aws_kms_key.ace.arn
}

# The server asks the app for its health once a minute, through Caddy and under the app's own name, and reports the
# answer as this metric: 1 when it answered, 0 when it did not (start.sh.tftpl). Everything is in the copy's own
# region. An earlier alarm watched a Route 53 health check, whose metric exists in us-east-1 only, and an
# organisation that refuses that region refused its topic.
locals {
  heartbeat_namespace = "ACE/Hosted"
  heartbeat_metric    = "Healthy"
}

# Encrypted with the copy's own key, which lets CloudWatch use it for this (server.tf).
resource "aws_sns_topic" "alarm" {
  name              = "ace-alarm"
  kms_master_key_id = aws_kms_key.ace.arn
}

resource "aws_sns_topic_subscription" "operator" {
  topic_arn = aws_sns_topic.alarm.arn
  protocol  = "email"
  endpoint  = var.operator_email
}

# Three minutes of 0, or of no report at all: the app is down, or the server is.
resource "aws_cloudwatch_metric_alarm" "down" {
  alarm_name          = "ace-down"
  alarm_description   = "The ACE hosted copy has not reported good health for three minutes."
  namespace           = local.heartbeat_namespace
  metric_name         = local.heartbeat_metric
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = [aws_sns_topic.alarm.arn]
  ok_actions          = [aws_sns_topic.alarm.arn]
}

resource "aws_budgets_budget" "month" {
  name         = "ace-month"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # Only what carries this project's tag. The tag counts once it is turned on as a cost allocation tag, which is
  # done by hand in Billing (deploy/README.md).
  cost_filter {
    name   = "TagKeyValue"
    values = ["user:project$ace-chess-tutor"]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.operator_email]
  }
}
