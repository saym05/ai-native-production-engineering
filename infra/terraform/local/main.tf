# The kind cluster add-ons as code. The cluster itself is created by `kind` from
# infra/kind/cluster.yaml. infra/kind/up.sh still installs these today; applying this against a
# cluster that up.sh built would need `terraform import` first.
terraform {
  required_version = ">= 1.11"

  required_providers {
    helm = {
      source  = "hashicorp/helm"
      version = "~> 3.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.35"
    }
  }
}

variable "kube_context" {
  description = "Only a local kind context is accepted."
  type        = string
  default     = "kind-turaq"

  validation {
    condition     = startswith(var.kube_context, "kind-")
    error_message = "This configuration is for local kind clusters only."
  }
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = var.kube_context
}

provider "helm" {
  kubernetes = {
    config_path    = "~/.kube/config"
    config_context = var.kube_context
  }
}

resource "kubernetes_namespace_v1" "app" {
  for_each = toset(["turaq-dev", "turaq-prod"])
  metadata {
    name = each.key
  }
  # Labels on these namespaces are owned by the Kustomize overlays.
  lifecycle {
    ignore_changes = [metadata[0].labels, metadata[0].annotations]
  }
}

resource "helm_release" "metrics_server" {
  name       = "metrics-server"
  namespace  = "kube-system"
  repository = "https://kubernetes-sigs.github.io/metrics-server/"
  chart      = "metrics-server"
  version    = "3.14.0"
  # kind's kubelets use self-signed certificates. Never set this on a real cluster.
  set_list = [{ name = "args", value = ["--kubelet-insecure-tls"] }]
}

resource "helm_release" "ingress_nginx" {
  name             = "ingress-nginx"
  namespace        = "ingress-nginx"
  create_namespace = true
  repository       = "https://kubernetes.github.io/ingress-nginx"
  chart            = "ingress-nginx"
  version          = "4.15.1"
  values           = [file("${path.module}/../../kind/ingress-nginx-values.yaml")]
}
