---
name: ci-runner-infrastructure-expert
description: Self-hosted/ephemeral CI runner fleets: ARC scale sets, VM-per-job, autoscaling, spot, isolation for untrusted code, images, caching, Windows/macOS.
digest_of: knowledge/ci-runner-infrastructure-expert.md
---
# CI runner infrastructure digest

**Authority:** GitHub Docs and changelog > source/release notes of actions/runner, ARC, actions/scaleset and infra components > observed logs, events, metrics, `_diag` > public post-mortems and security research > recall.

## Key facts
- Ephemeral by default (`--ephemeral` or JIT config): one job, then deregister. Non-ephemeral runners leak workspace, tool caches, Docker images and credentials between jobs. JIT config avoids long-lived registration tokens on machines.
- Runners make outbound HTTPS long-polls only; no inbound ports. Runner groups restrict which repos/workflows use which runners.
- ARC scale sets: controller, `AutoscalingRunnerSet`, listener pod per scale set, `EphemeralRunnerSet` > `EphemeralRunner`. Desired = assigned jobs bounded by `minRunners`/`maxRunners`; scales to zero; no webhook.
- ARC 0.14.0 (Mar 2026) multi-label; 0.15.0 (Sept/Oct 2026) in-place patch upgrades, configurable `terminationGracePeriodSeconds`, listener QPS/burst, `max-concurrent-reconciles`. Legacy `RunnerDeployment`/HRA mode: never for new fleets. `actions/scaleset` (Go, preview Feb 2026) for autoscaling outside Kubernetes.
- Helm does not upgrade CRDs; pin chart versions; canary a scale set first.
- `dind` mode is privileged; `kubernetes` mode cannot `docker build` (use Kaniko/rootless BuildKit/Buildah).
- The $0.002/min self-hosted charge was postponed; recheck before cost modelling.
- Bake the runner binary, set `--disableupdate`, rebuild on each release within GitHub's support window.
- Isolation ladder: shared host (never for PRs) < container on shared node (trusted only) < gVisor/Kata < Firecracker/VM per job (untrusted fork PRs) < dedicated host.
- Public-repo fork PRs on self-hosted only if ephemeral AND VM-isolated AND network-restricted; GitHub advises against self-hosted on public repos.
- PR runners: block IMDS or IMDSv2 hop limit 1 with no role, `automountServiceAccountToken: false`, deny-cluster NetworkPolicies, no privileged pods or Docker socket, egress allowlist, OIDC/short-lived creds only.
- Caches: PR jobs read-only, only trusted jobs write; a writable shared cache is a poisoning channel. NAT egress can dominate bills.
- Capacity: runners ~= arrival rate x mean duration (Little's law) + burst headroom. Node scale-up 30-120 s. Scale on queued jobs, not CPU.
- Spot: jobs under ~15-20 min, idempotent; notice 2 min AWS, ~30 s GCP/Azure **[recall]**. GitHub does not reschedule jobs whose runner died. On-demand for release, deploy, merge-queue gates.
- Avoid CPU limits on builds (throttling); set ephemeral-storage requests.
- Windows: VM per job; containers need matching host build; Defender exclusions or Dev Drive; session 0 has no desktop. macOS: Apple hardware only, 2 VMs per host **[recall]**, EC2 Mac 24 h minimum **[recall]**.

## Wrong premises
- "Containers isolate untrusted PRs." Shared kernel, often privileged; escape or mounted socket owns the node.
- "Persistent runners are better because faster." State leaks and poisoning; ephemeral plus caching gets most of the speed.
- "Spot is free money." Interruptions and retries can exceed savings.
- "Self-hosting is always cheaper." Ops labor, idle capacity, image and security work; compare at measured utilization.

## Check before claiming
- Staging scale set with N synthetic jobs; measure queue time and startup duration percentiles.
- Red-team from a PR job: can it reach IMDS, the cluster API, write the cache bucket, see another workspace?
- Debug from queued > assigned > started timestamps, then listener/controller logs, then pod/VM events; classify routing, capacity, startup or runtime.
- Security claims name the attacker, what they run, what they reach.
