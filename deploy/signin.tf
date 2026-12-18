# Sign-in: an Amazon Cognito user pool that only the operator can add people to (ADR 21).
#
# Users are not described here. The operator invites each one in Cognito, so no email address is in the repository
# or in the state:
#
#   aws cognito-idp admin-create-user --user-pool-id POOL --username someone@example.org

resource "aws_cognito_user_pool" "ace" {
  name           = "ace"
  user_pool_tier = "LITE"

  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  deletion_protection      = "ACTIVE"

  admin_create_user_config {
    # Nobody can sign themselves up.
    allow_admin_create_user_only = true

    invite_message_template {
      email_subject = "Your invitation to the ACE chess tutor"
      email_message = "You are invited to the ACE chess tutor at https://${var.name}. Sign in as {username} with the temporary password {####}. You will be asked to choose your own."
      sms_message   = "ACE chess tutor: sign in as {username} with {####}"
    }
  }

  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = false
    temporary_password_validity_days = 7
  }

  mfa_configuration = "OPTIONAL"

  software_token_mfa_configuration {
    enabled = true
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }
}

# The page people sign in on. Version 1 is Cognito's plain hosted page, which needs no branding set up.
resource "aws_cognito_user_pool_domain" "ace" {
  domain                = var.sign_in_prefix
  user_pool_id          = aws_cognito_user_pool.ace.id
  managed_login_version = 1
}

resource "aws_cognito_user_pool_client" "ace" {
  name         = "ace"
  user_pool_id = aws_cognito_user_pool.ace.id

  # The backend does the exchange and holds the secret. The browser never sees a token.
  generate_secret                      = true
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["https://${var.name}/auth/callback"]
  logout_urls                          = ["https://${var.name}/"]
  explicit_auth_flows                  = ["ALLOW_REFRESH_TOKEN_AUTH", "ALLOW_USER_SRP_AUTH"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true

  # The backend keeps its own session of eight hours and asks Cognito for nothing after sign-in.
  id_token_validity      = 60
  access_token_validity  = 60
  refresh_token_validity = 1

  token_validity_units {
    id_token      = "minutes"
    access_token  = "minutes"
    refresh_token = "days"
  }
}

locals {
  issuer      = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.ace.id}"
  sign_in_url = "https://${aws_cognito_user_pool_domain.ace.domain}.auth.${var.region}.amazoncognito.com"
  # Cognito's own sign-out page, which ends its session and sends the browser back to the app.
  signed_out_url = "${local.sign_in_url}/logout?client_id=${aws_cognito_user_pool_client.ace.id}&logout_uri=${urlencode("https://${var.name}/")}"
}
