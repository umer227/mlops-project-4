# Input variables - sized for a laptop with 8 GB RAM / 4 cores.

variable "cluster_name" {
  description = "Name of the minikube cluster (profile, Docker container and Docker network)"
  type        = string
  default     = "p4-fraud"
}

variable "kubernetes_version" {
  description = "Kubernetes version"
  type        = string
  default     = "v1.34.0"
}

variable "cpus" {
  description = "CPUs for the cluster node"
  type        = number
  default     = 2
}

variable "memory" {
  description = "Memory for the cluster node (3 API pods + Prometheus + Grafana)"
  type        = string
  default     = "3072mb"
}

variable "static_ip" {
  description = "Fixed node IP on the cluster's Docker network (Jenkins reaches the API server and Docker daemon here)"
  type        = string
  default     = "192.168.60.2"
}

variable "node_ports" {
  description = "NodePorts published on 127.0.0.1 of the laptop: API, Prometheus, Grafana"
  type        = list(number)
  default     = [30080, 30090, 30300]
}

variable "addons" {
  description = "minikube addons"
  type        = list(string)
  default     = ["default-storageclass", "storage-provisioner", "metrics-server"]
}

variable "namespaces" {
  description = "Namespaces: the fraud API and the monitoring stack"
  type        = list(string)
  default     = ["fraud-detection", "monitoring"]
}
