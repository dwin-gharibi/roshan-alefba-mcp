variable "kubeconfig" {
  description = "Path to the kubeconfig file."
  type        = string
  default     = "~/.kube/config"
}

variable "namespace" {
  description = "Namespace to deploy into."
  type        = string
  default     = "roshan-alefba"
}

variable "image" {
  description = "Container image (repository:tag)."
  type        = string
  default     = "roshan-alefba-mcp:0.1.0"
}

variable "replicas" {
  description = "Number of replicas."
  type        = number
  default     = 2
}

variable "default_instance" {
  description = "Instance used when a tool call omits 'instance'."
  type        = string
  default     = "dc1"
}

variable "log_level" {
  description = "Log level."
  type        = string
  default     = "INFO"
}

variable "instances" {
  description = "Map of named Alefba instances: name => { base_url, token }."
  type = map(object({
    base_url = string
    token    = string
  }))
  default = {
    dc1 = {
      base_url = "https://alefba-dc1.example.ir"
      token    = ""
    }
  }
  sensitive = true
}

variable "ingress" {
  description = "Optional ingress configuration."
  type = object({
    enabled    = bool
    class_name = string
    host       = string
  })
  default = {
    enabled    = false
    class_name = "nginx"
    host       = "roshan-alefba-mcp.example.com"
  }
}

variable "autoscaling" {
  description = "Optional HPA configuration."
  type = object({
    enabled      = bool
    min_replicas = number
    max_replicas = number
    target_cpu   = number
  })
  default = {
    enabled      = false
    min_replicas = 2
    max_replicas = 10
    target_cpu   = 75
  }
}
