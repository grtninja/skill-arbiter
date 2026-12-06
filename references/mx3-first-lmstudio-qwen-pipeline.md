# Capability-owned MX3-to-LM Studio handoff

Skill Arbiter is the admission and provenance layer for the local inference pipeline.

- **MX3 only for its owned stage:** when a request requires supported semantic, perception, reflexive, or DFP signals, the PCIe MemryX MX3 produces those signals before generation.
- **No global accelerator priority:** text-only and other capability-owned routes do not detour through MX3.
- **LM Studio generation:** the operator-selected Qwen model at `http://127.0.0.1:1234/v1` produces final text/tokens.
- **Service separation:** `http://127.0.0.1:9000` is only an MX3/OpenJarvis device, telemetry, and compatibility service. It is never a model authority or fallback.
- **Explicit hosted selection:** `http://127.0.0.1:2337/v1` is a separate hosted lane and is never selected implicitly.
- **No emulation:** missing MX3 evidence is unavailable; host CPU activity cannot be promoted to an MX3 result.

Admission records should preserve the selected model, MX3 DFP/device provenance, and available tokens-per-second, time-to-first-token, utilization, temperature, and voltage metrics.
