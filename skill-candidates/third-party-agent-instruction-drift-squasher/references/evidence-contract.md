# Evidence Contract

Use this reference when producing the incident packet for third-party agent instruction drift.

## Evidence Classes

- `confirmed_local_drift`: a local artifact directly shows the issue. Examples: model cache entry, extension log, provider config, launch command line, or repo-local instruction conflict.
- `confirmed_corrected`: a repair script or config change applied, and a postcheck proves the local artifact is corrected.
- `binding_missing`: an installed provider surface is present but has no STARFRAME instruction binding.
- `binding_not_supported`: an installed provider surface is present, but no safe local binding point is known or exposed.
- `live_process_pending_restart`: durable config is repaired, but a still-running process has not reloaded it.
- `external_provenance_question`: public or user-supplied evidence raises a causal question outside local filesystem proof.

## Required Packet Fields

```json
{
  "incident_scope": [],
  "provider_surfaces_checked": [],
  "confirmed_local_drift": [],
  "binding_missing": [],
  "binding_not_supported": [],
  "corrective_measures_applied": [],
  "postcheck_results": [],
  "remaining_gaps": [],
  "legal_or_provenance_questions": [],
  "evidence_artifacts": []
}
```

## Rules

- Separate local file proof from public-source proof.
- Separate confirmed causality from inferred causality.
- Do not publish private paths, private repo details, screenshots, prompts, or logs outside Eddie's private stack unless Eddie explicitly asks for a public-safe export.
- Prefer file hashes, exact script names, postcheck JSON paths, and timestamps over broad prose.
