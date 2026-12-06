---
name: host-digital-immunology
description: "Use when treating local AI, Windows host, app, driver, repo, memory, agent, or security findings as Host Digital Immunology work: clean operating room baselines, Defender/AV maintenance, app/driver/CVE approval packets, synthetic disease cards, body-part mapping, treatment simulation, and healthcare-safe control-principle translation."
---

# Host Digital Immunology

Use this skill for STARFRAME host-body security maintenance and defensive diagnosis.

## Core rule

Do not claim the operating room is clean until measured. Unknown vitals stay `unknown`.

## Workflow

1. **Scope the body part**: classify the affected surface as nervous system, immune system, memory system, circulatory system, musculoskeletal system, digestive/supply system, skin/barrier, voice/avatar interface, or whole host.
2. **Collect clean-room vitals first** using repo-owned read-only collectors when available:
   - `<repo-root>\<control-repo>\scripts\Collect-HostDigitalImmunologyBaseline.ps1`
   - `<repo-root>\<control-repo>\scripts\Collect-HostImmuneMaintenanceCandidates.ps1`
3. **Classify disease class**: infection, epidemic spread, metabolic dysregulation, tumor-like malfunction, autoimmune overreaction, chronic reservoir, toxic exposure, trauma, communication disorder, or baseline unclean.
4. **Use safe substrates only**: telemetry replay, synthetic fixtures, mock alerts, mock dependency metadata, synthetic prompt-injection text, read-only containers, Windows Sandbox with network off, or Hyper-V checkpoint with approval.
5. **Pick treatment candidates by risk tier**:
   - `read_only`: collect vitals, parse logs, inspect state.
   - `low`: local report, synthetic fixture, unit validation.
   - `medium`: private repo patch or bounded local test.
   - `high`: service restart, scan/remediation, firewall change, driver/app install, memory trust mutation.
   - `critical`: device isolation, credential rotation, data deletion/quarantine, VM rollback, public push.
6. **Approval gate high/critical treatments** before execution. Always record rollback plan and postconditions.
7. **Chart honestly**: confirmed evidence, inference, stale memory, hypothesis, unknowns, contraindications, and what would falsify the diagnosis.
8. **Update the visible operator surface** when evidence changes: MetaHarness live progress, approval packet, PR notes, or <persona-app> plain-language status.

## Computer-use expectation

Computer-use is a real actuator layer for Windows Security, NVIDIA App, AMD Software, Microsoft Store, Steam, ComfyUI, VRM Sandbox, and STARFRAME apps. Use it when available and foreground-safe. If GUI computer-use is unavailable, hidden read-only Windows collectors and approval packets are fallback evidence only, not the final product goal.

## Safety boundaries

- No real malware, no live infection, no exploit weaponization, no unauthorized access.
- No operational biotech, wet-lab protocol, clinical advice, diagnosis, or dosing.
- No auth/PIN/2FA/API-key flows.
- No app/driver install, reboot, device isolation, firewall/exclusion change, live quarantine, memory deletion, or public/third-party mutation without explicit approval.
- Keep private STARFRAME machine details out of public-safe exports unless Eddie approves a scoped export.

## Reference files

- `references/body-map.md`: body parts, disease classes, and routine maintenance lanes.
- `references/approval-packet.md`: required fields for app/driver/CVE/treatment packets.

## Loopback

If clean-room status is unknown or degraded:

1. Keep work read-only.
2. Create an approval/treatment packet for the next safe action.
3. Resume through `skill-hub` and `skill-enforcer` before live mutation.
