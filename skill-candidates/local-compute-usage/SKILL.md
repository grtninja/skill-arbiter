---
name: local-compute-usage
description: Enforce safe admitted use of local agents, programs, models, MX3, GPU/VRAM,
  Qwen, reference repos, and foreground-safe/headroom routes with host-profile-derived
  local and explicitly trusted-LAN boundaries.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# Local Compute Usage

Use this skill when work must stay on local compute across service and hardware surfaces.

## Workflow

1. Run local preflight to validate workspace, VS Code CLI availability, endpoint host locality, hardware readiness commands, and live loopback accounting where available.
2. Derive runtime URLs and roots from the active host profile. Keep model/control-plane defaults local, while admitting explicitly configured trusted-LAN application/service clients without keys or new accounts. Cybertron repo work uses `$env:USERPROFILE\Documents\Github`; do not import another machine's drive policy.
3. Route execution through existing local service and hardware skills, including MemryX
   shim lanes when the active host profile assigns them.
4. Fail closed if a host is neither local nor explicitly admitted for trusted-LAN
   application/service use, or when required live-stack/hardware evidence is missing.

## Admitted Local Compute Tool Contract

Local compute is an active tool surface, not a fragile exception. Do not block local agents, programs, models, MX3/GPU workers, PC Control workers, Qwen/Comfy workflows, or reference repos merely because they are powerful. Admit them deliberately, keep them local, and measure useful work.

MetaRanker and GuardianTrace are mandatory for high-impact local-compute routing. MetaRanker supplies the consensus flow: split the question across subagents, local agents, local models, deterministic scripts, and reference-repo probes when fanout is appropriate. GuardianTrace supplies the provenance firewall: preserve source authority, privacy boundary, runtime boundary, route locality, and operator-visible acceptance evidence before admission, quarantine, disabling, or broad fallback decisions are treated as valid.

Required admission fields:

1. `tool_surface`: local agent, repo program, model endpoint, MX3/MemryX device, GPU/VRAM lane, Qwen/Comfy workflow, or reference repo.
2. `route`: Windows path, loopback URL, explicitly admitted trusted-LAN application/service
   URL, device id, queue id, or repo-owned command proving the route is authorized.
3. `scope`: read-only/probe, candidate patch, bounded run, benchmark, or heavy job.
4. `budget`: time limit, queue limit, CPU/RAM/VRAM limit, GPU target, and foreground-preservation rule.
5. `useful_work`: expected output such as reviewed diff, generated candidate, TPK/sample result, benchmark, patch note, or validated artifact.
6. `stop_condition`: concrete unsafe-action exception or measured budget breach.

Local reference repos and datasets may be used as private tools when the task is inside the local enclave. Public/export lanes require redaction and explicit scope before carrying private reference material outward.

## Local LLM / Subagent Evidence Contract

When a lane uses LM Studio, Qwen, PC Control local-agent chat-runs, or another
local OpenAI-compatible worker as a subagent, route through
`$subagent-local-admission` and record the worker as support evidence only until
the owner expert verifies it.

Required fields:

1. endpoint/model proof from the Windows-authoritative route, including whether
   the endpoint is the canonical PAIR-proxied model front door (`:1234`), an explicitly
   selected optional hosted lane (`:2337`), an MX3 service (`:9000`), or a PC Control queued worker,
2. bounded task type: QC text, prompt critique, defect checklist, log triage,
   planning, code-review draft, source/reference summary, or rubric fill,
3. privacy guard: no secrets, credentials, auth/session/cookie/API-key material,
   or unnecessary private source bytes in the prompt/output artifact,
4. durable output artifact or queue run id,
5. owner-expert verification against deterministic tests, repo evidence,
   visible/operator proof, and lane-specific acceptance gates,
6. explicit acceptance boundary: model text cannot by itself approve a visual,
   MetaHuman, app surface, security finding, public action, or installed-skill
   promotion.

Historical PC Control/LM Studio caveat (retain as evidence, not a current routing
default): a 9B Qwen route has shown
reasoning-only/empty final output for strict JSON tasks, while a smaller host
model can return final content with lower-quality reasoning. Until PC Control
fixes selected-model routing, output extraction, or reprompt policy, use the 9B
route only for non-final support or manually reviewed drafts, and prefer a
verified non-reasoning/coder route for strict JSON support packets.

An archival or offline lane must never be auto-reloaded or promoted as a fallback.
Reload requires explicit operator selection and fresh health/throughput evidence.

## Foreground-Safe And Keep-Unloaded Headroom

Foreground headroom and post-game keep-unloaded orders change routing, not
admission. Local agents, PC Control workers, Qwen/open-source models, MX3/GPU
workers, local programs, and third-party reference repos remain valid tools, but
execution must use the least disruptive safe route while the headroom contract is
active.

When Eddie says a GPU/model lane must remain unloaded, treat that as an active
local-compute route constraint until Eddie explicitly asks to reload it. For the
current protected-worker pattern, do not impose device-priority or model-loading rules
from another host profile. Use current inventory and explicit operator selection for
`:2337` overflow, and preserve any active keep-unloaded order.

During a foreground-safe command window:

1. Prefer WSL-native static/read-only validation, candidate text patches,
   single-skill audits, and workstream/dashboard packets.
2. Do not launch raw Windows console helpers from Codex or WSL, including
   `cmd.exe`, `powershell.exe`, `pwsh.exe`, Windows `node`/`pnpm`, `tasklist`,
   `where.exe`, or similar helpers that can flash or remain visible.
3. If a Windows helper is unavoidable, use `$foreground-game-headroom` and defer
   unless the helper can run through an approved hidden/no-window guard with
   captured output and timeout evidence.
4. Preserve useful local work by returning `admit`, `guarded`, `deferred`, or
   `block` with the exact route reason instead of falling back to cloud or
   disabling local workers.

## Local Preflight

Run from the active workspace root:

```bash
python3 "$CODEX_HOME/skills/local-compute-usage/scripts/local_compute_preflight.py" \
  --workspace-root . \
  --require-vscode \
  --url http://127.0.0.1:1234/v1/models \
  --url http://127.0.0.1:10000 \
  --probe-http \
  --strict-probe \
  --hardware-check "acclBench --hello" \
  --stack-health-url http://127.0.0.1:1234/v1/models \
  --stack-summary-url http://127.0.0.1:1234/api/accounting/summary \
  --json-out /tmp/local-compute-preflight.json
```
For non-MemryX hardware lanes, replace `--hardware-check` with lane-appropriate local hardware commands.

## Heterogeneous GPU Throughput Policy

When a local workload can use multiple GPUs, do not interpret "spread evenly" as equal-looking utilization. The target is maximum useful contribution to final throughput.

The scheduler must be parameterized by live host inventory or a private
host-specific profile. Repo-tracked guidance must describe the evidence shape,
not one workstation's private topology. If a local host profile exists, load it
as `<HOST_PROFILE_ID>` evidence and treat the profile's strongest-to-weakest
device ordering as a starting hypothesis unless fresher live inventory or
benchmarks disprove it.

Default starting splits for cooperative workloads must come from measured device
capability, bus topology, VRAM, current workload ownership, or a private
host-profile value such as `<STRONGEST>/<MID>/<SUPPORT>` ordered
strongest-to-weakest. Every starting split is a hypothesis, not final proof; the
validator must benchmark and persist the measured best split per workload class.

Required acceptance evidence for rendering, token generation, games, Comfy/Qwen, and other multi-GPU lanes:

1. Capture a single-strongest-GPU baseline for the workload, such as tokens/sec, frames/sec, images/hour, or render time.
2. Sweep asymmetric candidates around the host-profile or inventory-derived starting split.
3. Choose the split that maximizes aggregate useful throughput while preserving Eddie's foreground workload.
4. Fail closed on any policy that bottlenecks the measured weaker device, leaves measured stronger-device headroom unused, or fails to beat the strongest-local-device baseline when claiming improvement.
5. Record device topology, split, workload class, benchmark metric, host profile, and winning profile in repo-owned evidence.

This applies to all local GPU workloads, not just LLM services.

## MemryX Support-Plane Routing

When the user is actively working on MemryX shim flows:

1. Use `$repo-b-control-center-ops` for service startup/restart and endpoint readiness.
2. Use `$repo-b-hardware-first` for real-hardware diagnostics and deterministic probe evidence.
3. Use `$memryx-official-hardware-check` when official service checks fail (`127.0.0.1:10000` path).
4. Use `$repo-b-thin-waist-routing` and `$repo-b-mcp-comfy-bridge` for API/MCP routing diagnostics.
5. Use `$repo-b-local-bridge-orchestrator` for read-only bridge orchestration.

## Local Environment Defaults (PowerShell)

```powershell
$env:REPO_B_SIDECAR_URL = "http://127.0.0.1:1234"
$env:REPO_B_FORCE_LOCAL_ONLY = "1"
$env:REPO_B_CONTINUE_BRIDGE_ENABLED = "1"
$env:REPO_B_CONTINUE_MODE = "read_only"
$env:REPO_B_CONTINUE_ALLOWED_ROOTS = "<repo-root>"
```

## Guardrails

1. Keep model and device control traffic local by default. Trusted-LAN application/service
   consumption is admitted only when the host/CIDR is explicitly configured and authorized;
   it does not require a new key or account.
2. Do not skip required hardware checks for hardware-backed workflows.
3. Prefer local scripts, local MCP adapters, local service endpoints, and local hardware probes over cloud-hosted alternatives.
4. Treat hostname drift or hardware-check failure as a policy violation and stop before mutation steps.
5. If the stack publishes positive displacement preview or healthy TPK, use that as evidence for stronger local-first routing rather than an optional hint.
6. Treat `http://127.0.0.1:1234/v1` as the canonical PAIR-proxied model front door (LM Studio engine on `:1235` is lifecycle/health only — never a client endpoint). Admit `:2337` only when explicitly selected, and never use MX3 `:9000` as a model route or fallback.
7. When `$foreground-game-headroom` declares a keep-unloaded order for `2338`, `2337`, or another worker/model lane, preserve that order until explicit reload approval; use WSL-native/static or queued work instead of starting the protected lane.

## Scope Boundary

Use this skill when the task is primarily about enforcing local compute usage policy and local service/hardware routing.

Do not use this skill for:

1. Deep repo-specific debugging that already has a dedicated skill lane.
2. Remote cluster/cloud execution plans.

For those lanes, route through `$skill-hub` and the most specific matching skill.

## Companion skills

- `$foreground-game-headroom`
- `$subagent-local-admission`
- `$metaranker-consensus`
- `$guardiantrace-provenance`

## References

- `references/local-first-checklist.md`
- `scripts/local_compute_preflight.py`

## Loopback

If this lane is unresolved, blocked, or ambiguous:

1. Capture current evidence and failure context.
2. Route back through `$skill-hub` for chain recalculation.
3. Resume only after the updated chain returns a deterministic next step.

- `$third-party-reference-admission`
- `$subagent-local-admission`
