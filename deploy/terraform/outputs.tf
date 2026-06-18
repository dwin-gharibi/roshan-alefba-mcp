output "namespace" {
  description = "Namespace the server was deployed into."
  value       = kubernetes_namespace.this.metadata[0].name
}

output "service_name" {
  description = "Cluster-internal Service name."
  value       = kubernetes_service.this.metadata[0].name
}

output "configured_instances" {
  description = "Names of the configured Alefba instances (no tokens)."
  value       = keys(var.instances)
}

output "ingress_host" {
  description = "Ingress host, if enabled."
  value       = var.ingress.enabled ? var.ingress.host : null
}
