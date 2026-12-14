output "cluster_name" {
  value = minikube_cluster.fraud.cluster_name
}

output "api_server" {
  value = minikube_cluster.fraud.host
}

output "node_ip" {
  value = var.static_ip
}

output "namespaces" {
  value = [for ns in kubernetes_namespace_v1.ns : ns.metadata[0].name]
}

output "urls" {
  value = {
    fraud_api  = "http://127.0.0.1:30080/docs"
    prometheus = "http://127.0.0.1:30090"
    grafana    = "http://127.0.0.1:30300"
  }
}
