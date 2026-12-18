# A hosted copy of the ACE chess tutor for invited users, on one small AWS server (ADR 21).
#
# OpenTofu, not Terraform: the state is encrypted by OpenTofu itself before it leaves this computer, which
# Terraform cannot do. The bucket and the key for the state are made once by deploy/bootstrap.

terraform {
  required_version = "~> 1.13"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # Where the state is kept. The bucket's name and region are in backend.hcl, which git ignores:
  #   tofu init -backend-config=backend.hcl
  backend "s3" {
    key          = "ace/hosted.tfstate"
    encrypt      = true
    use_lockfile = true
  }

  # The state holds the sign-in client's secret, so it is encrypted here, before S3 sees it. `enforced` makes
  # OpenTofu refuse to read or write a state or a plan that is not encrypted.
  encryption {
    key_provider "aws_kms" "state" {
      kms_key_id = var.state_key
      region     = var.region
      key_spec   = "AES_256"
    }

    method "aes_gcm" "state" {
      keys = key_provider.aws_kms.state
    }

    state {
      method   = method.aes_gcm.state
      enforced = true
    }

    plan {
      method   = method.aes_gcm.state
      enforced = true
    }
  }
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

# Route 53 reports the health of its checks in us-east-1 only, so the alarm on the health check lives there.
provider "aws" {
  alias  = "us_east_1"
  region = "us-east-1"

  default_tags {
    tags = {
      project = "ace-chess-tutor"
      managed = "opentofu"
    }
  }
}
