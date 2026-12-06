# Local-First Checklist

Use this checklist before any local compute workflow that must avoid remote routing.

## 1) Workspace and Tooling

1. Confirm workspace is local and writable for the current task.
2. Confirm VS Code CLI is available (`code --version`).
3. Confirm required local CLIs/scripts are present in the repo.

## 2) Endpoint Locality

1. Enumerate required URLs (for example sidecar/shim, bridge, MCP, health routes).
2. Allow only local hosts by default:
   - `127.0.0.1`
   - `localhost`
   - `::1`
3. If an application/service must be consumed from the trusted LAN, explicitly admit
   the exact host or CIDR in the deployment profile and preflight (`--allow-host`);
   never use forwarded headers or arbitrary DNS as peer proof.

## 3) MemryX Shim Priority

For `<PRIVATE_REPO_B>` lanes:

1. Verify Control Center health/readiness first.
2. Verify shim/hardware endpoints on loopback.
3. Run hardware diagnostics before changing runtime routing behavior.
4. Keep bridge and MCP diagnostics local-first.

## 4) Hardware Readiness Checks

1. Define at least one local hardware probe command for the active lane.
2. For MemryX flows, default to `acclBench --hello`.
3. Treat probe failures as fail-closed when the lane requires hardware readiness; an
   approved application/service LAN route does not waive model/device checks.
4. Capture the exact command and first failure line in evidence output.
5. When the stack exposes loopback accounting, capture:
   - `TPK`
   - `authoritative_cost_state`
   - `preview_cost_state`
   - `displacement_value_preview`
   - `benchmark_api_equivalent_cost`
   - runtime latency and lane-health context

## 4.5) Heterogeneous GPU Throughput Evidence

For cooperative GPU workloads, capture topology and throughput before claiming local compute is optimized:

1. Record device order, bus/lane evidence, VRAM, and current workload owner.
2. Load live host inventory or a host-specific profile before applying topology assumptions.
3. Keep private host topology in local inventory/profile evidence, not repo-tracked checklist text.
4. Derive the first split from measured device capability, bus topology, VRAM, workload ownership, or a private host-profile placeholder ordered strongest-to-weakest.
5. Compare the winning multi-GPU profile against the actual strongest local device baseline for the active host/workload.
6. Do not call the policy better than the strongest local device unless measured aggregate throughput is higher.
7. Apply this to rendering, games, token generation, Comfy/Qwen, and other local multi-GPU workloads.

## 5) Fail-Closed Conditions

Stop and reroute before mutations if any of the following are true:

1. Required URL host is neither local nor explicitly admitted trusted-LAN application/service scope.
2. VS Code/local CLI preflight fails for a required local workflow.
3. Endpoint probe fails in a workflow that requires live local service checks.
4. Hardware readiness probe fails in a hardware-backed workflow.
5. Required stack accounting evidence cannot be fetched in a workflow that depends on local-compute economic proof.
6. Multi-GPU scheduling evidence shows any split or scheduling policy bottlenecks the measured weaker device, underuses measured stronger-device headroom, or fails to beat the strongest-local-device baseline when claiming a multi-GPU improvement.

## 6) Evidence Capture

Capture and keep:

1. Preflight JSON output.
2. Endpoint list used for locality checks.
3. Hardware probe command(s) and result summary.
4. Any fail-closed reason and the reroute target skill.
5. Loopback accounting evidence showing whether local compute is actually reducing benchmark cost exposure.
6. GPU split benchmark evidence when cooperative GPU scheduling is in scope.
