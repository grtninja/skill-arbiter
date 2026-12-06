# Omni Skill Research Table

Use only the rows relevant to the missing capability. Prefer authoritative and task-local evidence before broad web discovery.

## Source confidence tiers

- **Tier A — authoritative:** official vendor documentation, specifications, official repositories, installed tool schemas, current connector/MCP contracts, repo-local authoritative instructions.
- **Tier B — implementation evidence:** maintained open-source implementations, official examples, active issue trackers, release notes, tests, and known-good production patterns.
- **Tier C — experiential evidence:** community reports, Reddit, maintainer discussions, creator videos, forums, and field reports used to identify failure modes or usability reality.
- **Tier D — discovery only:** unsourced blogs, aggregators, SEO pages, mirrors, and summaries. Use only to discover stronger sources.

## Domain research matrix

| Domain | Tier A primary sources | Tier B implementation evidence | Tier C experiential evidence | Research target |
| --- | --- | --- | --- | --- |
| Installed capability surface | live skill catalogs, installed plugin manifests, MCP/tool schemas, connector descriptions, repo-local AGENTS/SKILL files | generated catalogs and admission reports | prior task reports | prove whether capability already exists |
| Skill Arbiter / STARFRAME | private repo contracts, current admitted skills, capability-pack docs | candidate skills, tests, ledgers, MetaHarness evidence | prior operator corrections | reuse existing local architecture correctly |
| OpenAI / ChatGPT / Codex | official OpenAI docs, model/API docs, installed OpenAI developer skills | official SDK repos/examples, release notes | developer reports | current APIs, model/tool behavior, app capability |
| GitHub / source control | GitHub docs/API schemas, repository source | maintained Actions/examples, issue/PR history | maintainer discussions | repo operations, review, CI, release patterns |
| Windows / native | Microsoft Learn, Win32, PowerShell, Windows App SDK, DirectML docs | Microsoft samples, maintained Windows repos | Windows developer reports | canonical Windows-first implementation |
| NVIDIA / GPU | NVIDIA developer docs, CUDA, NVML, Nsight, published NVAPI material | NVIDIA samples and maintained GPU tooling | developer forums | GPU runtime, telemetry, profiling, acceleration |
| AMD | AMD GPUOpen, DirectML/Windows AMD docs, ROCm where applicable | official samples and maintained projects | developer forums | AMD/Windows compatibility and acceleration |
| 3D / VRM | VRM Consortium specification, VRoid/pixiv docs, three-vrm, UniVRM | Blender VRM Add-on, VSeeFace, VNyan, Warudo public material, maintained VRM repos | creator/VTuber discussions | humanoid, materials, expressions, springs, animation, interoperability |
| Blender / asset creation | Blender manual/Python API, official add-on docs, VRM Add-on docs | Modly, Hunyuan3D, TRELLIS, TripoSG, maintained mesh tooling | creator workflows | editable/generated meshes, cleanup, export, automation |
| Game engines / realtime 3D | Three.js docs, Unreal/Unity docs | official examples, maintained renderer/runtime repos | engine community reports | scenes, interaction, physics, animation, rendering |
| Voice / speech | Qwen3-TTS, Chatterbox, CosyVoice, F5-TTS, GPT-SoVITS official repos/papers | maintained integrations and inference examples | listening comparisons and deployment reports | cloning fidelity, latency, prosody, Windows viability |
| AI models / inference | official model cards, author repos, Hugging Face source, papers | inference engines and benchmark repos | community hardware tests | capability, VRAM, quantization, license, quality |
| UI / frontend | React, Electron, Three.js, browser/platform docs, shadcn docs | Vercel patterns, maintained production examples | accessibility/usability reports | UI architecture, performance, interaction, accessibility |
| Security | vendor advisories, NVD/CVE, Microsoft security docs, CISA, OWASP | maintained secure-reference implementations | incident writeups | threat model, safe defaults, mitigations, validation |
| Data / database | PostgreSQL, SQLite, Supabase/vendor docs | maintained schema/query examples | operational reports | schema, migration, consistency, performance |
| Payments / business | Stripe and payment-provider official docs/plugins | official examples | merchant implementation reports | payment flow, billing, compliance boundaries |
| Apple / mobile | Apple Developer, SwiftUI, App Intents, Expo/React Native docs | official samples and maintained apps | developer reports | native/mobile implementation and deployment |
| Testing / debugging | framework test docs, vendor profilers/debuggers | maintained test harnesses and QA repos | bug postmortems | reproducible proof, regression coverage, profiling |
| Academic / research | peer-reviewed papers, arXiv with author code, conference proceedings | reference implementations and benchmarks | expert discussion | novel methods and evidence quality |
| Community evidence | original GitHub discussions/issues, Reddit, public community threads | reproducible user reports | forums/video comments | real-world failure modes and sentiment |
| Local project history | current conversation, prior chats, private repo history, evidence packets | archived reports and accepted receipts | operator observations | avoid rediscovery and honor newest overlapping instruction |
| External skills/plugins/MCPs | official plugin/skill registries, vendor repos, package manifests | maintained community catalogs and examples | adoption reports | find reusable capability before creation |
| Documentation / standards | official standards bodies and vendor references | maintained implementation guides | practitioner notes | exact format/protocol semantics |
| Media / image / video | official model/tool repos, ComfyUI/core docs, codec/vendor docs | maintained workflows and pipelines | creator comparisons | generation, edit, QC, provenance, encoding |
| Robotics / hardware I/O | manufacturer SDK/docs, protocol standards | official samples | engineering forums | device control, telemetry, timing, safety |
| Networking / distributed systems | IETF/RFCs, Microsoft/network vendor docs | maintained distributed-system implementations | operations postmortems | transport, discovery, retries, identity, consistency |

## Domain recipes

### VRM asset authoring
Use: VRM Consortium -> Blender VRM Add-on -> UniVRM/three-vrm -> local VRM Sandbox contracts -> Modly/Hunyuan/TRELLIS/TripoSG only for missing mesh generation -> visible import/export/animation acceptance.

### Missing local automation tool
Use: current installed capabilities -> repo-local scripts -> official app CLI/API/MCP -> maintained extension/plugin -> create a narrow skill only after the callable surface is proven.

### New model/provider integration
Use: official model card/repo -> inference backend docs -> hardware requirements -> license -> known Windows runtime -> local benchmark -> task-specific acceptance.

## Research stopping rule

Stop research and return to Omni once all are true:

1. an authoritative capability definition is identified;
2. at least one viable implementation or adoption path exists, or impossibility is proven;
3. platform/runtime dependencies and compatibility limits are known;
4. material failure modes are identified;
5. licensing and provenance are understood;
6. a concrete validation recipe exists;
7. enough evidence exists to choose `ADOPT`, `ADAPT`, `CREATE`, or `CAPABILITY_UNRESOLVED` without guessing.

Do not continue browsing merely to increase source count after this threshold is met.
