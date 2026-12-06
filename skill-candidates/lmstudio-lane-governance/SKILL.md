---
name: lmstudio-lane-governance
description: Govern each fleet host's LM Studio engine lane on :1235+: proxy-vs-engine-direct ownership, no silent port reassignment, VRAM headroom preservation, and quant truth. Never reroute a working engine path to match docs.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# LM Studio Lane Governance

Use this skill when an engine lane needs discipline: a port is disputed, an
engine was restarted or moved, a model was loaded unprompted, or lane behavior
must be checked against the operator's intent before dispatch.

## Lane ownership contract

- Each host owns exactly one LM Studio engine lane on `:1235+`.
- PAIR Port Takeover arrangement: PAIR launches each engine on the backend port and binds its proxy to the engine's normal port (`:1234`). The engine behind the proxy and the working engine path are both real; which one a route uses is operator-selected, not inferred.
- The 4B worker lane running `:1235` engine-direct works today — it stays. Newest working path wins over any doc that says otherwise.
- No two services may claim the same port on one host. A dispute is `ambiguous` and fails closed until resolved with evidence.

## Governance checks

1. **Port ownership**: the engine on `:1235+` answers as an engine, not as the PAIR proxy. The proxy on `:1234` answers as the proxy. Swapped roles = misconfiguration, fail closed.
2. **No silent reassignment**: an engine that moved port or was restarted must re-prove before dispatch (see `pair-cluster-health-proof`); stale catalog entries are purged, not patched over.
3. **Headroom preservation**: lanes respect `gaming-safe` and `low-vram` modes. No lane loads a model unprompted, keeps one hot idly, or consumes VRAM the operator's foreground workload (render, game test, Qwen image gen) needs. This is the heterogeneous doctrine: role-separated silicon, headroom on purpose.
4. **Quant truth**: the lane's declared quant matches the resident model (see `pair-model-residency-catalog`). Drift blocks dispatch until re-declared.
5. **No doc-driven rerouting**: a lane that is working is never moved to satisfy a topology document. Source precedence: Eddie's directive > NVIDIA PAIR docs > LM Studio docs.

## Chain and level placement

- Level 1: functional baseline (rubric L1).
- No forced priority-chain slot: this skill is a lane gate that produces evidence *for* slot 3 `session-logs` (lane state history) and slot 8 `skill-cold-start-warm-path-optimizer` (what is actually hot per lane), and gates `model-route-selection` dispatch with lane-truth evidence.
- Sits under `local-compute-usage` (local hardware discipline) and beside `local-ai-gpu-vram-governor` (VRAM truth).

## Validation

`needs-codex-verify`: lane behavior is only observable on the Windows fleet hosts. Codex verifies on metal: proxy-vs-engine role answers on `:1234`/`:1235+`, a port-dispute case failing closed, and a working engine lane left untouched (no reroute to match docs).

From repo root, run the privacy gate on staged work:

```powershell
python scripts/check_private_data_policy.py --staged
```

New Skill Unlocked: LmStudioLaneGovernance
LmStudioLaneGovernance Leveled up to 1
