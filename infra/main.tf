# Infrastructure as Code for the fraud detection platform.
# Local setup: the "cloud" is a minikube cluster in Docker Desktop, so no VPC is needed;
# minikube creates its own Docker network (named after the cluster).

# --- Kubernetes cluster ------------------------------------------------------
resource "minikube_cluster" "fraud" {
  cluster_name   = var.cluster_name
  driver         = "docker"
  cpus           = var.cpus
  memory         = var.memory
  static_ip      = var.static_ip
  listen_address = "127.0.0.1"
  ports          = [for p in var.node_ports : "127.0.0.1:${p}:${p}"] # only reachable from this laptop
  addons         = var.addons
  wait           = ["apiserver", "system_pods", "default_sa"]
}

# --- Namespaces ----------------------------------------------------------------
resource "kubernetes_namespace_v1" "ns" {
  for_each = toset(var.namespaces)

  metadata {
    name = each.value
    labels = {
      "app.kubernetes.io/part-of"    = "fraud-detection-mlops"
      "app.kubernetes.io/managed-by" = "terraform"
    }
  }
}

# --- Guard rails for the 8 GB laptop -------------------------------------------
resource "kubernetes_resource_quota_v1" "fraud" {
  metadata {
    name      = "fraud-quota"
    namespace = kubernetes_namespace_v1.ns["fraud-detection"].metadata[0].name
  }
  spec {
    hard = {
      "pods"            = "10"
      "requests.cpu"    = "1500m"
      "requests.memory" = "1536Mi"
      "limits.cpu"      = "3"
      "limits.memory"   = "2Gi"
    }
  }
}

resource "kubernetes_limit_range_v1" "defaults" {
  for_each = kubernetes_namespace_v1.ns

  metadata {
    name      = "default-limits"
    namespace = each.value.metadata[0].name
  }
  spec {
    limit {
      type            = "Container"
      default         = { cpu = "500m", memory = "256Mi" }
      default_request = { cpu = "100m", memory = "128Mi" }
    }
  }
}
