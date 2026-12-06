# Search And Repair Playbook

Use bounded probes only. Do not run broad drive-root scans.

## Bounded Discovery

Start with PC Control:

```bash
python3 scripts/audit_third_party_agent_provider_surfaces.py \
  --json-out evidence/third_party_agent_provider_surfaces.current_surface.json
```

Then inspect only surfaces reported by the JSON. Group by provider before deciding what to repair.

## Local Binding Strategy

1. Codex/OpenAI:
   - require `model_instructions_file` in both Windows and WSL config paths
   - guard every `models_cache.json` entry
   - clear stale personality fields from local model-cache records
2. GitHub Copilot:
   - prefer repo-local `.github/copilot-instructions.md` and VS Code user/profile settings where supported
   - bind repo-local instructions back to `%USERPROFILE%\.codex\starframe-model-instructions.md`
3. Anthropic/Claude:
   - prefer repo-local `CLAUDE.md` or provider-supported project instructions when installed
   - bind repo-local instructions back to `%USERPROFILE%\.codex\starframe-model-instructions.md`
4. Continue:
   - prefer Continue config/rules surfaces and repo-local instruction references
   - keep local model routing subordinate to STARFRAME instructions
5. Other providers:
   - inventory installed surfaces first
   - use provider-supported local instruction or settings files where available
   - if no safe binding point exists, record `binding_not_supported`

## Postcheck

- Re-run provider-surface audit.
- Re-run Codex automation readiness.
- Re-run latest VS Code log bucket scan.
- Re-run live process authority check when available.
- Confirm evidence packet lists every provider family discovered.
