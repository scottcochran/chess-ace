# The values are in terraform.tfvars, which git ignores: the name, the operator's email address and the account's
# own identifiers stay out of the repository. terraform.tfvars.example shows the form.

variable "region" {
  description = "The AWS region the server is in."
  type        = string
}

variable "state_key" {
  description = "The KMS key OpenTofu encrypts its state with: the state_key output of deploy/bootstrap."
  type        = string
}

variable "name" {
  description = "The name people use for the hosted copy, such as ace.example.org. It must be in the zone below."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$", var.name))
    error_message = "The name must be a host name, in lower case, with no scheme and no path."
  }
}

variable "zone_id" {
  description = "The Route 53 hosted zone that holds the name. The zone is the operator's and is not made here."
  type        = string
}

variable "image" {
  description = "The app's image, by digest: ghcr.io/scottcochran/chess-ace@sha256:... (ADR 20). A deploy is a new digest."
  type        = string

  validation {
    condition     = can(regex("^ghcr\\.io/scottcochran/chess-ace@sha256:[0-9a-f]{64}$", var.image))
    error_message = "The image must be ghcr.io/scottcochran/chess-ace@sha256: followed by 64 hex digits. A tag can move; a digest cannot."
  }
}

variable "caddy_image" {
  description = "Caddy's image, by digest. It ends TLS and gets the certificate."
  type        = string
  # caddy:2.11.9-alpine, read on 2026-12-18.
  default = "caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0"

  validation {
    condition     = can(regex("^caddy@sha256:[0-9a-f]{64}$", var.caddy_image))
    error_message = "Caddy's image must be named by digest."
  }
}

variable "operator_email" {
  description = "Where the alarm and the budget write to. It is not put on the server."
  type        = string
  sensitive   = true
}

variable "sign_in_prefix" {
  description = "The first part of the sign-in page's address, PREFIX.auth.REGION.amazoncognito.com. Unique in the region."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", var.sign_in_prefix))
    error_message = "The prefix is lower-case letters, digits and hyphens."
  }
}

variable "instance_type" {
  description = "The server: ARM, two processors and 2 GB to start (ADR 21)."
  type        = string
  default     = "t4g.small"
}

variable "data_gigabytes" {
  description = "The size of the disk that holds the cache and Caddy's certificate, and outlives the server."
  type        = number
  default     = 10
}

variable "monthly_budget_usd" {
  description = "The month's spending that the budget watches. An email is sent at 80% of it."
  type        = number
  default     = 30
}

variable "requests_per_minute" {
  description = "The ceiling on one user's requests each minute."
  type        = number
  default     = 360
}

variable "log_level" {
  description = "The backend's log level. TRACE is refused by a hosted copy."
  type        = string
  default     = "INFO"

  validation {
    condition     = contains(["ERROR", "WARNING", "INFO", "DEBUG"], var.log_level)
    error_message = "The level is ERROR, WARNING, INFO or DEBUG."
  }
}
