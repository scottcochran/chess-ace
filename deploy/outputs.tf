output "address" {
  description = "Where the hosted copy is."
  value       = "https://${var.name}"
}

output "user_pool" {
  description = "The Cognito user pool to invite people in."
  value       = aws_cognito_user_pool.ace.id
}

output "invite" {
  description = "The command that invites one person."
  value       = "aws cognito-idp admin-create-user --region ${var.region} --user-pool-id ${aws_cognito_user_pool.ace.id} --username SOMEONE@EXAMPLE.ORG"
}

output "connect" {
  description = "The command that opens a shell on the server. There is no SSH."
  value       = "aws ssm start-session --region ${var.region} --target ${aws_instance.ace.id}"
}

output "log" {
  description = "The command that follows the backend's log."
  value       = "aws logs tail ${local.log_group} --region ${var.region} --follow"
}
