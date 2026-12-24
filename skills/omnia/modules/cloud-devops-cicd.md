# Cloud, Containers, Kubernetes & CI/CD Engineering

Load this module whenever writing Dockerfiles, Kubernetes manifests, CI/CD workflows (GitHub Actions), Terraform/IaC modules, health probes, or container resource configs.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Docker PID 1 Signal Swallowing & Root Containers**:
   - Using shell-form `CMD node dist/server.js` runs `/bin/sh -c ...` as PID 1, which does NOT forward `SIGTERM` to the Node/Python/Go child process. Kubernetes waits 30s and sends `SIGKILL`, dropping live connections on every rollout. Running as `root` expands container breakout blast radius.
2. **Dependency-Coupled `/livez` Causing Cluster-Wide Restart Storms**:
   - Checking PostgreSQL/Redis inside `/livez` (Kubernetes `livenessProbe`) means a transient 15-second DB hiccup makes Kubernetes kill and restart *every* healthy API pod simultaneously, creating a thundering herd that prevents recovery!
3. **Zero-502 Rollout Failure (Missing `preStop` & Misconfigured Grace Periods)**:
   - When Kubernetes sends `SIGTERM` to a pod, `kube-proxy` / Ingress controllers update iptables/endpoints **asynchronously**. If the app immediately closes its HTTP listener before endpoint removal propagates, live traffic hits the closing pod and users see `502 Bad Gateway`!
4. **Linux CFS CPU Quota Tail-Latency Throttling**:
   - Setting tight Kubernetes CPU `limits` (e.g. `limits.cpu: 200m` for bursty Node/JVM/Go APIs) enforces a strict 100ms Linux CFS quota period (`20ms` burst every `100ms`). A single GC or JSON parse burns `20ms` and gets frozen by the kernel for `80ms`, spiking p99 latency even at 15% average CPU!
5. **Secrets Baked Into Docker Image Layers & Missing `.dockerignore`**:
   - Passing secrets via `ARG API_KEY` / `ENV` / `COPY . .` without `.dockerignore` permanently embeds `.env`, `.git` history, and private keys inside image layers (`docker history`).
6. **GitHub Actions Supply-Chain & `pull_request_target` Exploits**:
   - Pinning actions by mutable tags (`actions/checkout@v4`) allows upstream tag hijacking; using `pull_request_target` combined with checking out and executing untrusted fork PR code (`ref: ${{ github.event.pull_request.head.sha }}`) exposes repository secrets and write tokens to arbitrary external PRs!
7. **Unprotected Stateful IaC Destruction & Unlocked State**:
   - Running Terraform without remote state locking allows concurrent applies to corrupt state; omitting `lifecycle { prevent_destroy = true }` lets an accidental refactor drop production RDS databases or S3 buckets.
8. **Untested Rollbacks & Schema-Incompatible Previous Releases**:
   - Deploying with mutable `:latest` image tags or destructive in-place migrations leaves no fast way to revert when a release breaks in production; rolling back the app fails immediately if the previous build cannot read or write the newly migrated DB schema.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Hardened Multi-Stage Non-Root Dockerfile + BuildKit Secret Mount
```dockerfile
# syntax=docker/dockerfile:1.7
FROM node:22-slim AS builder
WORKDIR /app
COPY package.json package-lock.json ./
# Mount transient .npmrc secret cleanly during install only; NEVER persisted in image layers
RUN --mount=type=cache,target=/root/.npm \
    --mount=type=secret,id=npmrc,target=/root/.npmrc \
    npm ci --ignore-scripts
COPY tsconfig.json ./
COPY src/ ./src/
RUN npm run build && npm prune --omit=dev

FROM gcr.io/distroless/nodejs22-debian12:nonroot AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder --chown=nonroot:nonroot /app/package.json ./
COPY --from=builder --chown=nonroot:nonroot /app/node_modules ./node_modules
COPY --from=builder --chown=nonroot:nonroot /app/dist ./dist
USER nonroot
EXPOSE 3000
# Exec form ensures node (or tini) is PID 1 and receives SIGTERM directly
ENTRYPOINT ["/nodejs/bin/node", "dist/server.js"]
```
- **Strict `.dockerignore`**: Exclude `.git`, `.env*`, `node_modules`, `dist`, `tests`, `coverage`, `*.log`, `*.pem`.

### B. Dependency-Free `/livez` vs Dependency-Aware `/readyz` + Zero-502 K8s Spec
```yaml
apiVersion: apps/v1
kind: Deployment
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  template:
    spec:
      terminationGracePeriodSeconds: 45 # Must exceed preStop + app drain timeout
      securityContext:
        runAsNonRoot: true
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: api
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          resources:
            requests:
              cpu: "250m"
              memory: "256Mi"
            limits:
              memory: "512Mi" # Set memory limits strictly; evaluate CPU limits carefully against CFS throttling
          startupProbe:
            httpGet: { path: /livez, port: 3000 }
            failureThreshold: 30
            periodSeconds: 2
          livenessProbe:
            httpGet: { path: /livez, port: 3000 } # Process health ONLY (no DB/Redis checks)
            periodSeconds: 10
          readinessProbe:
            httpGet: { path: /readyz, port: 3000 } # Verifies DB/broker readiness for traffic
            periodSeconds: 5
          lifecycle:
            preStop:
              exec:
                # Distroless lacks /bin/sh; use runtime binary directly (or /bin/sh -c "sleep 8" on slim images)
                command: ["/nodejs/bin/node", "-e", "setTimeout(() => process.exit(0), 8000)"]
```

### C. SHA-Pinned Least-Privilege GitHub Actions + OIDC
```yaml
permissions:
  contents: read # Least privilege default; elevate per-job only (e.g. id-token: write)

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write # Short-lived OIDC federation instead of static cloud access keys
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2 (40-char SHA!)
      - run: npm ci --ignore-scripts
      - run: npm test
```
- **`pull_request_target` Rule**: NEVER check out and run code/scripts/builds from `github.event.pull_request.head` inside a `pull_request_target` workflow. Use standard `pull_request` (unprivileged token, no secrets) for running fork tests/linters.

### D. Terraform State Locking & `prevent_destroy`
```hcl
terraform {
  backend "s3" {
    bucket       = "org-tf-state"
    key          = "prod/core.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true # S3 native state locking (Terraform >= 1.10; or dynamodb_table)
  }
}

resource "aws_db_instance" "primary" {
  # ...
  deletion_protection = true
  lifecycle {
    prevent_destroy = true
  }
}
```

### E. One-Command Rollback Discipline
- Tag container images and artifacts immutably (Git commit SHA / digest, never `:latest`) so `kubectl rollout undo deployment/<name>` or platform instant-rollback (`vercel rollback` / previous release promotion) restores the exact prior artifact in seconds.
- Verify **N-1 schema compatibility** before merging any migration: the *previous* deployed app version must continue serving traffic cleanly against the *new* migrated DB schema (Expand-and-Contract), allowing app rollback without emergency DB down-migrations.
- Document the exact one-command rollback invocation and post-rollback smoke check in the service runbook before launch.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Container Security & PID 1**: Multi-stage non-root distroless/minimal image, `readOnlyRootFilesystem`, dropped capabilities, `exec`-form `ENTRYPOINT`/`tini`, `.dockerignore` excludes `.git`/`.env*`, BuildKit `--mount=type=secret` used instead of `ARG`/`ENV` secrets.
- [ ] **Probes & Rollouts**: `/livez` has zero external dependencies; `/readyz` gates traffic; `startupProbe` handles slow cold starts; `preStop` sleep + `maxUnavailable: 0` + `terminationGracePeriodSeconds` guarantees zero-502 deploys.
- [ ] **Rollback Ready**: Immutable SHA/digest artifacts deployed; one-command rollback path verified; previous app release stays compatible with the migrated DB schema (N-1 safe).
- [ ] **CPU & Memory**: Memory limits match heap/runtime bounds; CPU throttling audited under p99 load.
- [ ] **CI/CD Hardening**: Actions pinned to 40-char commit SHAs; OIDC federation over static credentials; `permissions: contents: read`; zero unsafe `pull_request_target` checkouts.
- [ ] **IaC Safety**: Remote encrypted state with locking enabled; `prevent_destroy = true` on databases, buckets, and KMS keys.

---

## 4. Verification & Ecosystem Tools

- **Container & K8s Linting**: `hadolint` (Dockerfile), `trivy image` (CVE/secret scan), `dockle`, `kubeconform` / `polaris` / `kyverno`.
- **CI/CD & IaC Auditing**: `actionlint`, `zizmor` (GitHub Actions security scanner!), `pinact`, `tflint`, `checkov` / `tfsec`.
- **Rollout Testing**: Zero-downtime check (`hey -z 30s -c 20 https://staging/healthz` during `kubectl rollout restart`).
