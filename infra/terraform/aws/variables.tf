variable "region" {
  description = "AWS region. eu-central-1 is the closest mature region to Kazakhstan."
  type        = string
  default     = "eu-central-1"
}

variable "environment" {
  type    = string
  default = "prod"
}

variable "kubernetes_version" {
  description = "Pick a version in EKS standard support; extended support costs six times more."
  type        = string
  default     = "1.35"
}

variable "github_repository" {
  description = "owner/name allowed to assume the CI role through OIDC."
  type        = string
  default     = "saym05/ai-native-production-engineering"
}

variable "admin_cidrs" {
  description = "Networks allowed to reach the public Kubernetes API endpoint."
  type        = list(string)

  validation {
    condition     = !contains(var.admin_cidrs, "0.0.0.0/0")
    error_message = "The Kubernetes API must not be open to the whole internet."
  }
}

variable "budget_email" {
  description = "Receives the billing alerts."
  type        = string
}

variable "monthly_budget_usd" {
  type    = number
  default = 250
}
