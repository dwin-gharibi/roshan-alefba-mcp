# Deploying roshan-alefba-mcp

`roshan-alefba-mcp` is a small, **stateless** HTTP service, so it is easy to run
anywhere. It talks to one or more **self-hosted Alefba** deployments selected per
tool call via the `instance` argument. Configure instances with environment
variables (see the top-level README for the full table).

This directory contains three deployment paths:

| Path | When to use |
|------|-------------|
| [`kubernetes/`](kubernetes/) | Raw, copy-pasteable manifests (kustomize-ready). |
| [`helm/roshan-alefba-mcp/`](helm/roshan-alefba-mcp/) | Templated, parameterized chart for repeatable installs. |
| [`terraform/`](terraform/) | Manage the same resources as code via the Kubernetes provider. |

All three create the same shape of resources:

- a **ConfigMap** holding non-secret config (instance base URLs + default instance),
- a **Secret** holding per-instance tokens,
- a **Deployment** running the container (streamable-http on port 8000) with
  liveness/readiness probes and resource requests/limits,
- a **Service**, and optionally an **Ingress** and an **HPA**.

> Tokens are secret. Never put them in the ConfigMap or commit them to git. Use
> the Secret (or an `existingSecret` you manage out-of-band).

## Quick start (raw manifests)

```bash
# 1. Edit deploy/kubernetes/secret.example.yaml with real tokens and save as secret.yaml
cp deploy/kubernetes/secret.example.yaml deploy/kubernetes/secret.yaml
# 2. Review configmap.yaml (instance base URLs + default instance)
# 3. Apply everything
kubectl apply -k deploy/kubernetes/
```

## Quick start (Helm)

```bash
helm install alefba deploy/helm/roshan-alefba-mcp \
  --set-string instances[0].name=dc1 \
  --set-string instances[0].base_url=https://alefba-dc1.example.ir \
  --set-string instances[0].token=$ALEFBA_DC1_TOKEN \
  --set-string defaultInstance=dc1
```

## Quick start (Terraform)

```bash
cd deploy/terraform
terraform init
terraform apply -var 'namespace=roshan-alefba' \
  -var 'instances={ dc1 = { base_url = "https://alefba-dc1.example.ir", token = "..." } }'
```

## Scaling

The process keeps no per-request state, so scale horizontally by raising the
replica count (or enabling the HPA). Each replica reads the same instance config.
