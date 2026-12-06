---
name: paradox-conflict-resolver
description: Detect, explain, and resolve paradoxical or nonsensical disagreement across code, configuration, tests, docs, skills, runtime assumptions, and versioned policy. Use when fixes oscillate, two active rules cannot both be true, stale code overrides newer working behavior, read/write or trust/network rules defeat the requested operation, or current semantic state disagrees with older dependent surfaces.
---

# Paradox Conflict Resolver

Use this skill before editing through a contradictory state. The goal is not to make both sides coexist. Identify the smallest conflicting claim set, determine which state is actually current, reject stale active state, and repair dependents toward one coherent contract.

## Authority and freshness

The newest explicit Eddie instruction is the authoritative semantic state for the active task.

Resolve active disagreement in this order:

1. newest explicit Eddie instruction;
2. current canonical source on the target branch/head when Eddie has not overridden that semantic;
3. current authoritative upstream specification or version when the repository delegates that authority;
4. active derived code, configuration, tests, docs, generated artifacts, compatibility layers, and cached copies;
5. historical examples, changelogs, archived evidence, retired behavior, and superseded instructions.

Within one authority tier, the newer semantic generation wins.

"Newer" means ordered operator input, commit ancestry, version/effective contract, or another source-owned monotonic generation. Filesystem modification time alone is not semantic authority.

An active lower-tier or older claim that contradicts the selected current contract is a blocking stale defect. Reject it before normal implementation continues. Do not keep it alive as a fallback, compatibility path, read-only mode, loopback-only restriction, old endpoint, old model authority, or test expectation unless the current Eddie instruction or current contract explicitly requires that compatibility.

## Workflow

1. Preserve the failing behavior and the exact requested outcome.
2. Preserve the newest explicit Eddie instruction as the task's top semantic authority.
3. Inventory every task-relevant active claim from code, config, tests, docs, skills, generated surfaces, runtime state, and current operator instruction.
4. Normalize each claim as:
   - `subject`
   - `predicate`
   - `value`
   - `scope`
   - `source`
   - `authority`
   - `freshness`
   - `active`
   - optional `superseded_by`
5. Add explicit relations for constraints that are not simple value disagreement:
   - `mutually_exclusive`
   - `requires`
   - `forbids`
6. Run the normalized claim detector:

   ```powershell
   python scripts/detect_paradox_conflicts.py <packet.json> --json-out <result.json>
   ```

   For candidate/install lifecycle disagreement, also run the live parity audit so source stage, deployment state, and admission state remain separate:

   ```powershell
   python scripts/audit_repo_skill_admission_parity.py --candidate-root skill-candidates --live-root "$env:USERPROFILE\.codex\skills" --fail-on-semantic-conflict
   ```

7. Treat every high/critical result as blocking. Do not continue normal implementation through an unresolved paradox.
8. For `stale_conflict`, repair the lower-authority/older active surfaces to the selected current claim.
9. For `superseded_claim_active`, retire the stale execution path and keep history in Git rather than active control flow.
10. For `unresolved_paradox`, stop dependent edits and repair the source-of-truth or add explicit supersession. Never guess between equal current authorities.
11. Re-run the original failing path plus focused tests proving the stale state cannot regain authority.

## Required explanation

For every detected paradox, report:

- the minimal conflict core;
- why the claims cannot all be true or executable together;
- which claim is current and why;
- which claim is stale, lower-authority, or unresolved;
- the smallest repair that restores one coherent contract;
- the regression that prevents old state from returning.

## Common paradox classes

- current endpoint authority vs retired endpoint authority;
- LAN/trusted-network requirement vs loopback-only binding;
- required remote mutation vs read-only policy;
- selected model preservation vs automatic replacement;
- process must remain resident vs cleanup rule that kills it;
- newest instruction vs delayed stale duplicate;
- canonical source vs generated or copied surface retaining an older value;
- candidate authoring source vs installed/admitted deployment state: the path may remain under `skill-candidates/`, but an admitted live skill must not still claim it is unadmitted, inactive, or forbidden to install;
- test fixture requiring behavior the current implementation forbids;
- "must write" plus "forbids write";
- a claim that directly or indirectly forbids itself.

## Boundaries

Do not solve contradiction by broadening scope, inventing a compatibility requirement, or reviving historical behavior.

Do not use "newest" to let a newly edited dependent copy outrank the newest Eddie instruction or its canonical source. Authority selects the source family; freshness selects the current generation inside that family.

Do not auto-resolve two equally authoritative and equally fresh conflicting claims. Return `unresolved_paradox` and repair the authority definition first.

## Validation

```powershell
python scripts/detect_paradox_conflicts.py skill-candidates/paradox-conflict-resolver/references/example-packet.json --expect-code stale_conflict
python -m pytest -q tests/test_paradox.py
python -m py_compile skill_arbiter/paradox.py scripts/detect_paradox_conflicts.py
git diff --check
```

## Reference

Read `references/paradox-detection-method.md` when classifying a new conflict family or extending the detector.

New Skill Unlocked: ParadoxConflictResolver
ParadoxConflictResolver Leveled up to 1
