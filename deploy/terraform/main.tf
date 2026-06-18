locals {
  name   = "roshan-alefba-mcp"
  labels = { "app.kubernetes.io/name" = local.name }

  base_url_env = {
    for n, cfg in var.instances :
    "ROSHAN_ALEFBA__INSTANCES__${upper(n)}__BASE_URL" => cfg.base_url
  }
  config_data = merge(local.base_url_env, {
    "ROSHAN_ALEFBA__DEFAULT_INSTANCE" = var.default_instance
    "ROSHAN_ALEFBA__LOG_LEVEL"        = var.log_level
  })

  token_env = {
    for n, cfg in var.instances :
    "ROSHAN_ALEFBA__INSTANCES__${upper(n)}__TOKEN" => cfg.token
    if cfg.token != ""
  }
}

resource "kubernetes_namespace" "this" {
  metadata {
    name   = var.namespace
    labels = local.labels
  }
}

resource "kubernetes_config_map" "this" {
  metadata {
    name      = "${local.name}-config"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  data = local.config_data
}

resource "kubernetes_secret" "this" {
  metadata {
    name      = "${local.name}-secrets"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  data = local.token_env
  type = "Opaque"
}

resource "kubernetes_deployment" "this" {
  metadata {
    name      = local.name
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  spec {
    replicas = var.autoscaling.enabled ? null : var.replicas
    selector {
      match_labels = local.labels
    }
    template {
      metadata {
        labels = local.labels
      }
      spec {
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
        }
        container {
          name  = local.name
          image = var.image
          args  = ["--transport", "streamable-http"]
          port {
            name           = "http"
            container_port = 8000
          }
          env_from {
            config_map_ref {
              name = kubernetes_config_map.this.metadata[0].name
            }
          }
          env_from {
            secret_ref {
              name = kubernetes_secret.this.metadata[0].name
            }
          }
          liveness_probe {
            http_get {
              path = "/"
              port = "http"
            }
            initial_delay_seconds = 10
            period_seconds        = 30
            failure_threshold     = 3
          }
          readiness_probe {
            http_get {
              path = "/"
              port = "http"
            }
            initial_delay_seconds = 5
            period_seconds        = 10
          }
          resources {
            requests = {
              cpu    = "50m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "256Mi"
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "this" {
  metadata {
    name      = local.name
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  spec {
    selector = local.labels
    type     = "ClusterIP"
    port {
      name        = "http"
      port        = 80
      target_port = "http"
      protocol    = "TCP"
    }
  }
}

resource "kubernetes_ingress_v1" "this" {
  count = var.ingress.enabled ? 1 : 0
  metadata {
    name      = local.name
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  spec {
    ingress_class_name = var.ingress.class_name
    rule {
      host = var.ingress.host
      http {
        path {
          path      = "/"
          path_type = "Prefix"
          backend {
            service {
              name = kubernetes_service.this.metadata[0].name
              port {
                name = "http"
              }
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_horizontal_pod_autoscaler_v2" "this" {
  count = var.autoscaling.enabled ? 1 : 0
  metadata {
    name      = local.name
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  spec {
    scale_target_ref {
      api_version = "apps/v1"
      kind        = "Deployment"
      name        = kubernetes_deployment.this.metadata[0].name
    }
    min_replicas = var.autoscaling.min_replicas
    max_replicas = var.autoscaling.max_replicas
    metric {
      type = "Resource"
      resource {
        name = "cpu"
        target {
          type                = "Utilization"
          average_utilization = var.autoscaling.target_cpu
        }
      }
    }
  }
}
