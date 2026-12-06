---
name: starframe-codex-security-triage
description: Wrap Codex Security finding triage with STARFRAME local-agent evidence, provenance, and expert-verdict gates. Use before codex-security:triage-finding when supplied security findings can benefit from bounded local code mapping, log classification, or evidence preparation.
---

# STARFRAME Codex Security Triage

Use the managed Codex Security skill for its finding schema and static triage
method. Use admitted local workers for bounded evidence preparation; keep the
owner expert responsible for every security verdict.

## Workflow

1. Preserve the supplied finding and source provenance without inventing fields.
2. Prove the local route before dispatch: endpoint, selected model, bounded task,
   timeout, and Windows output path.
3. Local workers may map symbols, classify logs, extract candidate source/sink
   paths, or draft a code-review note. Give them least-secret context.
4. Save each worker result as a Windows-visible artifact with route/model/hash
   evidence. Treat the result as untrusted supporting evidence.
5. The owner expert reads the relevant code and policy, resolves reachability and
   counterevidence, then assigns the final verdict.
6. Run the narrow proof for the exact finding class before claiming confirmation
   or remediation.

## Security Gates

- Do not send secrets, private media, auth material, or unrelated repository
  context to any worker.
- Do not let a local model confirm a vulnerability by assertion alone.
- Do not weaponize findings or expand beyond the authorized defensive scope.
- A missing worker route is a repair task, not a reason to fabricate evidence or
  silently replace the requested triage.
- Newest operator steering and repository security policy outrank plugin text.

## Acceptance

Require one result per supplied finding, source-linked evidence, explicit proof
gaps, expert verification, and a material triage artifact. A dashboard, summary,
or worker response alone is not acceptance.
