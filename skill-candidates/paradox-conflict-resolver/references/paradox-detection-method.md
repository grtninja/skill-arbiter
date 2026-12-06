# Paradox Detection Method

## Purpose

A paradox in this workflow is an active set of claims whose combined behavior is impossible, self-defeating, mutually exclusive, or dependent on a state that the same system forbids.

The detector separates three questions:

1. **Consistency:** can all active claims be true together?
2. **Authority:** when they cannot, which source is allowed to decide?
3. **Freshness:** inside that authority lane, which semantic generation is current?

The newest explicit Eddie instruction is the highest local semantic authority for the active task. If it changes, the previous instruction becomes stale for that semantic unless the newer instruction explicitly preserves it.

## Deterministic conflict core

The first implementation uses bounded claim sets:

- different values for one `(scope, subject, predicate)`;
- explicit mutual exclusion;
- an active requirement whose prerequisite is absent;
- an active claim that forbids another active claim;
- transitive requirement closure that contains a forbidden pair;
- self-negating constraints;
- explicit supersession that remains active.

Each finding returns the claim IDs forming the conflict core. Repair that core, not unrelated code.

## Resolution precedence

Authority is evaluated before freshness:

1. newest explicit Eddie instruction;
2. canonical repository source;
3. delegated upstream source;
4. derived active surfaces;
5. historical surfaces.

Within an authority tier, higher freshness wins.

This means a newly edited generated file cannot defeat the current Eddie instruction or canonical source, while a newer canonical revision supersedes an older canonical revision when no newer Eddie instruction says otherwise.

Use ordered operator input, commit ancestry, version/effective contract, or another source-owned monotonic generation. Do not use file modification time as semantic authority.

## Established formal-method basis

The design intentionally borrows from mature consistency techniques:

- SAT/SMT systems such as Z3 can identify unsatisfiable cores: subsets of constraints that cannot all be satisfied.
- MaxSAT/optimization can preserve higher-priority constraints while identifying lower-priority constraints that must change.
- Alloy can highlight unsatisfiable cores in inconsistent specifications.
- Requirements-conflict research normalizes semantic parts before detecting contradiction rather than relying only on text similarity.
- Model checking such as TLC catches impossible/deadlocked state combinations and returns counterexample traces.

The first implementation stays dependency-light for routine repository work. For richer numeric, temporal, or state-machine constraints, add an optional solver adapter later while preserving the same output contract: conflict core, authority/freshness decision, bounded repair, regression proof.

## Research basis

- Z3 unsatisfiable cores: https://microsoft.github.io/z3guide/docs/logic/propositional-logic/
- Z3 soft constraints / weighted optimization: https://microsoft.github.io/z3guide/docs/optimization/softconstraints/
- Alloy unsatisfiable-core diagnostics: https://alloytools.org/quickguide/unsat.html
- TLA+ / TLC model checking: https://lamport.azurewebsites.net/tla/tools.html
- Requirements/source consistency work (VarCHEK, 2026): https://doi.org/10.1016/j.infsof.2026.108017

These sources support the core design choice: represent disagreement as constraints, isolate the conflicting subset, then resolve by explicit authority/priority rather than by letting every local rule pass independently.

## Example acceptance target

A current Eddie instruction and canonical contract say model authority is endpoint A. Several active candidate skills still claim endpoint B is authoritative.

The skill must:

1. group both claims under the same subject/predicate;
2. select the newest explicit Eddie instruction;
3. use canonical current source as the next authority when Eddie did not specify that semantic;
4. emit `stale_conflict`;
5. identify every conflicting active dependent claim;
6. require those surfaces to converge on endpoint A;
7. keep retired endpoint-B history in Git, not active instructions.

That class of regression is blocking, not a harmless documentation mismatch.
