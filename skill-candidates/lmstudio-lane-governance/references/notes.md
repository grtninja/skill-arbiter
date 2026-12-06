# Lane Governance Notes

- Shared port contract: `../pair-port-topology-guard/references/pair-port-contract.md` (one authority).
- The working `:1235` engine 4B lane is protected: governance never moves a working lane to satisfy a document.
- Role check: `:1234` answers as proxy, `:1235+` answers as engine. Swapped roles = misconfiguration, fail closed.
- Headroom rules defer to `local-compute-usage` and `local-ai-gpu-vram-governor`; this skill owns lane ownership truth, not VRAM math.
- Stale lane entries are purged and re-proven, never patched over.
