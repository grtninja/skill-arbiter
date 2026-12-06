---
name: "qwen-training-checkpoint-eval"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Evaluate saved Qwen training checkpoints against batch-aligned samples and trained-adapter evaluation lanes. Use for checkpoint.eval.json review, saved-adapter validation on the Radeon evaluation lane, baseline comparison, regression analysis, and promotion evidence."
---

# Qwen Training Checkpoint Evaluation

Use this skill for thorough checkpoint validation during or after staggered student training.

## Operating posture

- Apply high effort and thorough reasoning across source provenance, artifact integrity, adapter loading, behavior evaluation, regression review, and promotion evidence.
- Route checkpoint execution through the admitted local Qwen and Radeon evaluation worker.
- Probe loopback health, load the exact saved adapter, and capture direct runtime responses.
- Preserve the selected checkpoint, source batch, baseline identity, model route, hardware placement, and exact evaluation evidence.
- Repair or bridge the intended local route when it reports degraded state, then resume the same checkpoint evaluation.
- Use report files as supporting evidence alongside direct adapter-loaded runtime execution.

## Workflow

1. Start from the saved batch artifacts and exact source identity.
2. Read `checkpoint.eval.json`, `trainer.report.json`, and the batch source manifest.
3. Verify exact source references in `batch_sources.json` or `batch_sources.txt`.
4. Verify checkpoint and adapter hashes, batch identity, trainer configuration, and lineage.
5. Point the Radeon evaluation lane at the saved adapter and prove successful loading.
6. Run the complete task-relevant sample set through the loaded adapter.
7. Compare the trained checkpoint against the pinned baseline student after both routes report healthy exact identities.
8. Capture behavior deltas, regressions, strengths, open coverage, and promotion evidence.
9. Reconcile the evaluation result into the training campaign lifecycle.

## Canonical checks

Batch artifact review:

```bash
type <batch-dir>\checkpoint.eval.json
type <batch-dir>\trainer.report.json
type <batch-dir>\batch_sources.json
```

Evaluation lane launch:

```powershell
powershell -ExecutionPolicy Bypass -File `
  <training-workbench-root>\tools\start_qwen35_4b_radeon_eval.ps1 `
  -Config <eval-config-pointing-at-batch-adapter>
```

Evaluation lane health and identity:

```bash
curl <loopback-eval-lane>/health
curl <loopback-eval-lane>/v1/models
```

## Acceptance criteria

1. `checkpoint.eval.json` exists and parses successfully.
2. `trainer.report.json` binds the expected batch, model, adapter, and training configuration.
3. The batch source manifest resolves every evaluated source record.
4. Checkpoint and adapter hashes match the saved artifacts.
5. The evaluation lane reports the expected model and `adapter_loaded = true`.
6. Every required sample returns a valid response through the adapter-loaded local route.
7. `adult_context` and `penny_affinity` evaluations cover the requested sample set and produce recorded results.
8. Baseline and checkpoint comparisons use pinned identities and equivalent prompts.
9. Regressions, strengths, uncertainties, and open coverage are documented precisely.
10. Promotion status is backed by direct runtime evidence, exact hashes, and campaign lineage.

## Scope

Use this skill for checkpoint validation, trained-adapter smoke and regression testing, baseline comparison, and promotion evidence.
Use dataset-factory, long-running training-supervision, and LM Studio teacher-recovery skills for their respective lanes.

## High-effort completion gate

- Complete every task-relevant evaluation and provenance check.
- Preserve exact artifacts, identities, routes, and evidence.
- Reserve completion for direct adapter-loaded execution, recorded behavior results, regression analysis, exact-head evidence, and a clear promotion decision.

## References

- `references/checkpoint-contract.md`
