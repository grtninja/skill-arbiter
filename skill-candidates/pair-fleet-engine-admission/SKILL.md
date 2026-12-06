---
name: pair-fleet-engine-admission
description: Admit a host LM Studio engine into the PAIR cluster through a bounded evidence lane: host identity, :1235+ engine proof, quant declaration, route registration, and VRAM headroom check. One admission owner; independent lanes split explicitly.
metadata:
  author: grtninja
  canonical_source: https://github.com/grtninja/skill-arbiter
---

# PAIR Fleet Engine Admission

Use this skill when a host engine joins the PAIR cluster for the first time, is
rebuilt, changes quant, or moves port. Admission is evidence, not ceremony: an
engine is admitted only when every lane below produces a passing receipt.

## Admission lanes (independent — split, don't sequence unnecessarily)

1. **Host identity**: hostname, OS, GPU inventory, role in the fleet (worker, render, validation). No invented aliases.
2. **Engine proof**: the host's LM Studio engine responds engine (health/lifecycle) on `:1235+`; the `:1234` PAIR proxy sees it as a cluster member. One responder per port — two responders is `ambiguous`, fail closed.
3. **Quant declaration**: the declared quant of the resident model class (see `pair-model-residency-catalog` table). Declaration must match the live LM Studio model list; a mismatch blocks admission until the declaration is corrected.
4. **Route registration**: the engine's routes are registered into the residency catalog keyed by `(model_id, route)`. Cluster `:1234` routes and engine (health/lifecycle) `:1235+` routes are registered separately.
5. **Headroom check**: per the heterogeneous doctrine, admitting an engine must not burn VRAM idly — confirm `gaming-safe` / `low-vram` mode compatibility and that no model is kept hot in parallel with the metered GPT lane (fleet dial-back rule).

## Admission receipt

One JSON receipt binding: `host`, `engine_port`, `identity_evidence`, `engine_proof_ref`, `quant_declared` vs `quant_observed`, `routes_registered`, `headroom_verdict`, `admission_state` (`admitted` | `blocked` with exact failed lanes). Blocked lanes name the exact failed evidence — never a vague "not ready".

## Fail-closed rules

- No admission on ambiguity: identity drift, port conflict, or quant mismatch blocks the engine, it does not get a provisional pass.
- Admission does not reroute existing working paths. "Newest working path wins" survives admission.
- Admission evidence feeds `skill-trust-ledger`; config changes (new port, new host) feed the slot-12 config lane.

## Chain and level placement

- Level 1: functional baseline (rubric L1).
- Fills priority-chain slot 4 `multitask-orchestrator`: the five admission lanes are genuinely independent and run under one named admission owner with one lease, one privacy boundary, and one evidence lineage — exactly the orchestrator's contract.
- Runs before `pair-cluster-health-proof` covers the new engine and before `pair-model-residency-catalog` registers its routes.

## Validation

`needs-codex-verify`: every admission lane requires live Windows fleet evidence. Codex verifies on metal: engine-direct response, proxy membership, quant match, catalog registration, headroom verdict, and a blocked case (e.g. quant mismatch) failing closed.

From repo root, run the privacy gate on staged work:

```powershell
python scripts/check_private_data_policy.py --staged
```

New Skill Unlocked: PairFleetEngineAdmission
PairFleetEngineAdmission Leveled up to 1
