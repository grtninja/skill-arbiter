# STARFRAME Intake Reference: taskflow-inbox-triage

- upstream_source: `openclaw`
- upstream_skill: `taskflow-inbox-triage`
- upstream_source_path: `<LOCAL_REFERENCE_PATH_REDACTED>`
- local_candidate_path: `skill-candidates/taskflow-inbox-triage`
- intake_score: `0.835`
- security: `0.85`
- quality: `0.8`
- compatibility: `0.85`

This candidate is a local STARFRAME rewrite. It preserves the useful public-shape pattern while removing direct upstream runtime assumptions. It is not active until audit and lockdown admission pass.

## Admission notes

- Keep private data local.
- Do not import or execute third-party code from the reference repo.
- Use this candidate only through Skill Arbiter admission.
