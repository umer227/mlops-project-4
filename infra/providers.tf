# Providers
#   minikube   : creates the local Kubernetes cluster (Docker driver)
#   kubernetes : creates resources inside that cluster (namespaces, quotas)

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    minikube = {
      source  = "scott-the-programmer/minikube"
      version = "~> 0.8"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.6"
    }
  }
}

provider "minikube" {
  kubernetes_version = var.kubernetes_version
}

# Connect the Kubernetes provider to the cluster created below.
provider "kubernetes" {
  host                   = minikube_cluster.fraud.host
  client_certificate     = minikube_cluster.fraud.client_certificate
  client_key             = minikube_cluster.fraud.client_key
  cluster_ca_certificate = minikube_cluster.fraud.cluster_ca_certificate
}
