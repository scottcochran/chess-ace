# What tells the operator that something is wrong: the log, an alarm on the app's health, and a budget (ADR 21).

locals {
  log_group = "/ace/hosted"
}

resource "aws_cloudwatch_log_group" "ace" {
  name              = local.log_group
  retention_in_days = 30
  kms_key_id        = aws_kms_key.ace.arn
}

# Route 53 asks the app's own health address over HTTPS, under the app's name, from outside.
resource "aws_route53_health_check" "ace" {
  fqdn              = var.name
  type              = "HTTPS"
  port              = 443
  resource_path     = "/api/v1/health"
  request_interval  = 30
  failure_threshold = 3

  tags = { Name = "ace" }
}

# Not encrypted with a key of its own: CloudWatch cannot publish to a topic under SNS's default key, and a second
# key in us-east-1 would cost as much as the address. A message says only that the alarm changed state.
#trivy:ignore:AVD-AWS-0095
resource "aws_sns_topic" "alarm" {
  provider = aws.us_east_1
  name     = "ace-alarm"
}

resource "aws_sns_topic_subscription" "operator" {
  provider  = aws.us_east_1
  topic_arn = aws_sns_topic.alarm.arn
  protocol  = "email"
  endpoint  = var.operator_email
}

resource "aws_cloudwatch_metric_alarm" "down" {
  provider            = aws.us_east_1
  alarm_name          = "ace-down"
  alarm_description   = "The ACE hosted copy has not answered its health check for three minutes."
  namespace           = "AWS/Route53"
  metric_name         = "HealthCheckStatus"
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = [aws_sns_topic.alarm.arn]
  ok_actions          = [aws_sns_topic.alarm.arn]

  dimensions = {
    HealthCheckId = aws_route53_health_check.ace.id
  }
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
