import { API_BASE, state } from "./app_state.js";
import {
  createPill,
  escapeHtml,
  normalizeTone,
  renderTableRows,
  setBanner,
  setFeedText,
  setFlow,
  setHtml,
  setMetricCount,
  setMetricStatus,
  setText,
} from "./dom.js";
import {
  parsePollProfile,
  withPollGate,
  scheduleRefresh,
  clearScheduledRefresh,
} from "./polling.js";
import {
  renderCasesFeed,
  renderInterop,
  renderPriorityQueue,
  renderSourceTables,
  renderSubjectDetails,
  filterInventoryRows,
  selectedSubject,
  setSelectedSubject,
  sortIncidents,
  sortSkills,
  sortSources,
  summarizeInventory,
} from "./inventory_view.js";
import {
  renderAgentRuntimePayload,
  renderCollaborationError,
  renderCoreAppEvidence,
  renderCoreAppEvidenceError,
  renderCoreCheckpointResult,
  renderSkillGameError,
  renderSubagentPayload,
  renderSupportChannels,
} from "./runtime_view.js";
import { renderLoadedDfpCard } from "./loaded_dfp_card.js";
import { renderCapabilityPackError, renderCapabilityPacks } from "./capability_pack_view.js";

let coreEvidenceRefreshInFlight = null;

async function api(path, method = "GET", body = null) {
  const normalizedMethod = String(method || "GET").toUpperCase();
  if (window.skillArbiterAgent?.request) {
    const payload = await window.skillArbiterAgent.request(path, normalizedMethod, body);
    if (path === "/v1/health") {
      const banner = document.getElementById("status-banner")?.textContent || "";
      setBanner(banner, { healthPayload: payload });
    }
    return payload;
  }
  if (normalizedMethod !== "GET") {
    throw new Error("authenticated agent bridge unavailable");
  }
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 15000);
  const options = {
    method: normalizedMethod,
    headers: {},
    cache: "no-store",
    signal: controller.signal,
  };
  if (body !== null) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  try {
    const response = await fetch(`${API_BASE}${path}`, options);
    const text = await response.text();
    let payload = {};
    try {
      payload = text ? JSON.parse(text) : {};
    } catch {
      payload = { detail: text.slice(0, 240) };
    }
    if (!response.ok) {
      throw new Error(payload.error || payload.detail || `request failed: ${path}`);
    }
    if (path === "/v1/health") {
      const banner = document.getElementById("status-banner")?.textContent || "";
      setBanner(banner, { healthPayload: payload });
    }
    return payload;
  } catch (error) {
    if (path === "/v1/health") {
      const banner = document.getElementById("status-banner")?.textContent || "";
      setBanner(banner, { healthError: true });
    }
    if (error?.name === "AbortError") {
      throw new Error(`request timed out: ${path}`);
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

function publishOperatorEvent(kind, detail) {
  if (typeof window === "undefined" || typeof window.dispatchEvent !== "function" || typeof window.CustomEvent !== "function") {
    return;
  }
  window.dispatchEvent(new CustomEvent(`skill-arbiter:${kind}`, { detail }));
}

const EXPLICIT_READY_STATES = new Set(["ready", "healthy", "online", "ok", "pass", "complete", "completed"]);

function hasOwn(object, key) {
  return Object.prototype.hasOwnProperty.call(object || {}, key);
}

function explicitReady(payload) {
  if (!payload || payload.ok !== true) {
    return false;
  }
  const rawState = payload.status ?? payload.state ?? payload.result?.status ?? "";
  return EXPLICIT_READY_STATES.has(String(rawState).trim().toLowerCase());
}

function reportedCount(payload, key) {
  return hasOwn(payload, key) && payload[key] !== null && payload[key] !== undefined
    ? payload[key]
    : "Unknown (not reported)";
}

function metricTone(value, emptyTone = "neutral") {
  return typeof value === "number" && Number.isFinite(value)
    ? value > 0 ? "warn" : emptyTone
    : "warn";
}

function handleSubjectSelection(subject) {
  setSelectedSubject(subject);
  setBanner(`Selected subject: ${subject}`);
}

export async function refreshSkillGame() {
  const payload = await api("/v1/skill-game/status");
  setText("game-level", String(payload.level || 1));
  setText("game-xp", `${payload.total_xp || 0}`);
  setText("game-streak", `${payload.streak || 0}`);
  const targets = payload.recommended_targets || [];
  const originalLevels = payload.original_skill_levels || [];
  const questProgression = payload.quest_progression || {};
  const questTopSkills = questProgression.top_skills || [];
  const activeQuestChains = questProgression.active_chains || [];
  setText("game-target-count", String(targets.length));
  setText("game-original-count", String(payload.original_skill_count || originalLevels.length || 0));
  setText("game-quest-count", String(questProgression.quest_count || 0));
  setText("game-quest-completed", String(questProgression.completed_count || 0));
  setText("game-quest-chain-count", String(activeQuestChains.length));
  setText("game-quest-top-skill", questTopSkills[0]?.name || "none");
  const recentEvents = payload.recent_events || [];
  const actualUsage = payload.actual_skill_usage || {};
  const recentInvocations = actualUsage.recent_invocations || [];
  const invocationLines = recentInvocations.map((row) => {
    const governance = row.governance_outcome || "unverified";
    return `${row.created_at || ""} | USED ${row.skill_id || "unknown"} | ${row.operation || "invoke"} | ${governance}`;
  });
  const scoreLines = recentEvents.map((row) => {
    const task = row.task || "unknown";
    const delta = row.xp_delta ?? 0;
    const clearRun = row.clear_run ? "clear" : "mixed";
    return `${row.timestamp || ""} | SCORE ${task} | xp ${delta} | ${clearRun}`;
  });
  const skillFeedLines = [...invocationLines, ...scoreLines];
  setFeedText("skill-game-feed", skillFeedLines.length
    ? skillFeedLines.join("\n")
    : "No real skill invocations or score events recorded yet.");
  setFeedText("skill-game-targets", targets.length
    ? targets.map((row) => `- ${row.name} [p${row.priority}] ${row.reason}`).join("\n")
    : "No upgrade targets queued.");
  setFeedText("skill-game-levels", originalLevels.length
    ? originalLevels.map((row) => `- ${row.name} [L${row.level}] ${row.notes || ""}`).join("\n")
    : "No original skill levels mapped yet.");
  setFeedText("skill-game-quest-top-skills", questTopSkills.length
    ? questTopSkills.map((row) => `- ${row.name} [p${row.priority_rank}] xp ${row.quest_xp} :: ${row.priority_reason || "reason pending"}`).join("\n")
    : "No quest-derived skill pressure yet.");
  setFeedText("skill-game-quest-chains", activeQuestChains.length
    ? activeQuestChains.map((row) => `- ${row.label || row.chain_id} :: quests ${row.quest_count} :: loopback ${row.loopback_to || "skill-hub"}`).join("\n")
    : "No active quest chains recorded yet.");
  await refreshAgentRuntime().catch(() => null);
  return payload;
}

export async function refreshCollaboration() {
  const payload = await api("/v1/collaboration/status");
  const events = payload.recent_events || [];
  const targets = payload.recommended_skill_work || [];
  const mx3Runtime = payload.mx3_runtime || payload.stack_runtime?.mx3 || {};
  const subagents = payload.subagent_coordination || payload.stack_runtime?.subagent_coordination || {};
  setText("collaboration-count", String(payload.event_count || 0));
  setText("collaboration-stable-count", String(payload.stable_event_count || 0));
  setText("collaboration-target-count", String(targets.length));
  setText("collaboration-trust-status", payload.trust_ledger_available ? "online" : "offline");
  setText("collaboration-mx3-mode", mx3Runtime.mode || "unknown");
  setText("collaboration-mx3-feeder", mx3Runtime.feeder_state || "unknown");
  setText("collaboration-mx3-seq", mx3Runtime.active_sequence_name || "none");
  renderSubagentPayload("collaboration-subagents", subagents);
  setFeedText("collaboration-feed", events.length
    ? events.map((row) => {
      const who = (row.collaborators || []).join(", ") || "local";
      const scope = (row.repo_scope || []).join(", ") || "single-repo";
      return `${row.created_at || ""} | ${row.task || "untitled"} | ${row.outcome || "pending"} | ${who} | ${scope}`;
    }).join("\n")
    : "No collaboration events recorded yet.");
  setFeedText("collaboration-targets", targets.length
    ? targets.map((row) => `- ${row.name} :: ${row.action} [score ${row.score}] ${row.reason || "reason pending"}`).join("\n")
    : "No collaboration-derived skill work queued.");
  return payload;
}

function renderStackServiceHealth(stackRuntime) {
  const serviceHealth = stackRuntime?.service_health || {};
  const summary = serviceHealth.summary || {};
  const requiredHealthy = Number(summary.required_services_healthy || 0);
  const requiredTotal = Number(summary.required_services_total || 0);
  setText("service-health-count", String(requiredHealthy) + " / " + String(requiredTotal) + " required");
  const rows = Array.isArray(serviceHealth.services) ? serviceHealth.services : [];
  setFeedText(
    "service-health-detail",
    rows.length
      ? rows.map((row) => {
        const state = row.skipped ? "skipped" : row.ok ? "ok" : "failed";
        const error = row.error ? " :: " + row.error : "";
        return (row.service_id || "unknown") + " [" + (row.criticality || "unknown") + "] = " + state + error;
      }).join("\\n")
      : "No PC Control service rows reported.",
  );
}

export async function refreshHealth() {
  try {
    const payload = await api("/v1/health");
    setHtml("host-chip", `<span class="dot"></span> Host: ${escapeHtml(payload.host_id)}`);
    setMetricStatus("agent-card", "agent-status", payload.status);
    setText("stack-mode", payload.stack_mode || "unknown");
    setText("stack-health-url", payload.stack_health_url || "not-set");
    setText("stack-runtime-status", payload.stack_runtime?.health?.status || payload.stack_runtime?.status || "unknown");
     setText("stack-runtime-mode", payload.stack_runtime?.mx3?.mode || "unknown");
     setText("stack-runtime-feeder", payload.stack_runtime?.mx3?.feeder_state || "unknown");
     setText("stack-runtime-seq", payload.stack_runtime?.mx3?.active_sequence_name || "none");
     setText("stack-runtime-seq-path", payload.stack_runtime?.mx3?.active_dfp_path || "none");
     renderLoadedDfpCard(payload);
     renderStackServiceHealth(payload.stack_runtime);
    renderSubagentPayload("health-stack-subagents", payload.stack_runtime?.subagent_coordination || {});
    renderAgentRuntimePayload({ stack_runtime: payload.stack_runtime, advisor_note: payload.advisor_detail || "" });
    const advisorText = !payload.advisor_enabled
      ? "disabled"
      : payload.advisor_status === "selection_required"
        ? "model selection required"
        : payload.advisor_model
          ? `${payload.advisor_model} (${payload.advisor_status || "pending"})`
          : "provider unavailable";
    setHtml("model-chip", `<span class="dot"></span> Advisor: ${escapeHtml(advisorText)}`);
    // Keep the rendered fallback aligned with the governed LM Studio OpenAI-compatible route.
    // The backend remains authoritative when it reports an explicit URL.
    const routeText = payload.advisor_base_url || "http://127.0.0.1:1234/v1";
    const routeLabel = String(routeText).includes(":1234")
      ? `LM Studio ${routeText}`
      : `non-authoritative route ${routeText}`;
    setHtml("advisor-route-chip", `<span class="dot"></span> Route: ${escapeHtml(routeLabel)}`);
    setHtml("version-chip", `<span class="dot"></span> Version: ${escapeHtml(payload.version || "pending")}`);
    setFlow("agent-start");
    const banner = payload.advisor_status === "offline"
      ? "Window open. Local arbitration agent attached. Advisor offline; deterministic mode is active."
      : payload.advisor_status === "selection_required"
        ? "Window open. LM Studio is reachable, but no advisor model is selected. Choose one explicitly in LM Studio before local advice."
        : "Window open. Local arbitration agent attached.";
    setBanner(banner);
    state.pollProfile = parsePollProfile(payload);
    publishOperatorEvent("health", payload);
    void scheduleCoreAppEvidenceRefresh();
    return payload;
  } catch (error) {
    setMetricStatus("agent-card", "agent-status", "starting");
    setText("stack-mode", "error");
    setText("stack-health-url", "error");
    setText("stack-runtime-status", "error");
     setText("stack-runtime-mode", "error");
     setText("stack-runtime-feeder", "error");
     setText("stack-runtime-seq", "error");
     setText("stack-runtime-seq-path", "error");
     renderLoadedDfpCard({ loaded_dfp_status: "unavailable" });
     setText("service-health-count", "error");
    setFeedText("service-health-detail", "PC Control service health unavailable.");
    setText("health-stack-subagents-source", "error");
    setText("health-stack-subagents-count", "error");
    setText("health-stack-subagents-event-count", "error");
    setFeedText("health-stack-subagents-detail", "Stack runtime unavailable.");
    setText("runtime-vscode-count", "error");
    setText("runtime-task-count", "error");
    setText("runtime-qwen-count", "error");
    setText("game-vscode-count", "error");
    setText("game-active-task-count", "error");
    setText("game-qwen-count", "error");
    setFeedText("runtime-local-detail", "Local runtime unavailable.");
    setFeedText("runtime-supervisor-note", "Supervisor unavailable.");
    setFeedText("skill-game-runtime", "Live local supervision unavailable.");
    setBanner("Waiting for the local arbitration agent.");
    publishOperatorEvent("health-error", { message: error?.message || String(error) });
    return null;
  }
}

function coreCheckpointPayload(payload) {
  const provenance = payload?.provenance || {};
  return {
    schema: payload?.schema || "",
    status: payload?.status || "unknown",
    observed_at: payload?.observed_at || "",
    identity: {
      surface_id: payload?.identity?.surface_id || "",
      application: payload?.identity?.application || "",
    },
    lmstudio_qwen_handoff: {
      run_id: provenance?.lmstudio_qwen_handoff?.run_id || "",
      selected_model: provenance?.lmstudio_qwen_handoff?.selected_model || "",
      provider: provenance?.lmstudio_qwen_handoff?.provider || "",
      status: provenance?.lmstudio_qwen_handoff?.status || "",
      updated_at: provenance?.lmstudio_qwen_handoff?.updated_at || "",
    },
    mx3_multiple_input_pass: {
      status: payload?.capabilities?.mx3_multiple_input_pass?.status || "",
      passed_test_count: payload?.capabilities?.mx3_multiple_input_pass?.verification?.passed_test_count || 0,
    },
    mx3_last_verified_work: {
      receipt_id: provenance?.mx3_live_status?.last_verified_useful_work?.receipt_id || "",
      observed_at: provenance?.mx3_live_status?.last_verified_useful_work?.observed_at || "",
    },
  };
}

export async function refreshCoreAppEvidence() {
  const payload = await api("/v1/core-app/evidence");
  renderCoreAppEvidence(payload);
  if (window.skillArbiterAgent?.publishCoreCheckpoint) {
    const result = await window.skillArbiterAgent.publishCoreCheckpoint(coreCheckpointPayload(payload));
    renderCoreCheckpointResult(result);
  } else {
    renderCoreCheckpointResult({ status: "browser-only" });
  }
  return payload;
}

function scheduleCoreAppEvidenceRefresh() {
  if (coreEvidenceRefreshInFlight) {
    return coreEvidenceRefreshInFlight;
  }
  coreEvidenceRefreshInFlight = refreshCoreAppEvidence()
    .catch((error) => {
      renderCoreAppEvidenceError(error);
      return null;
    })
    .finally(() => {
      coreEvidenceRefreshInFlight = null;
    });
  return coreEvidenceRefreshInFlight;
}

async function refreshAgentRuntime() {
  const payload = await api("/v1/agent-runtime/status");
  renderAgentRuntimePayload(payload);
  publishOperatorEvent("agent-runtime", payload);
  return payload;
}

function renderSelfCheckSummary(payload) {
  const governance = payload.self_governance || {};
  const privacyFindings = Array.isArray(payload.privacy_findings) ? payload.privacy_findings : [];
  const governanceFindings = Array.isArray(governance.findings) ? governance.findings : [];
  const findings = [
    ...privacyFindings.map((finding) => ({ ...finding, domain: "Privacy" })),
    ...governanceFindings.map((finding) => ({ ...finding, domain: "Governance" })),
  ];
  const privacyPassed = payload.privacy_passed === true;
  const governancePassed = governance.passed === true;
  const summary = document.getElementById("privacy-summary");
  const guidance = document.getElementById("privacy-guidance");
  const list = document.getElementById("privacy-findings-list");
  const evidence = document.getElementById("privacy-feed");
  if (summary) {
    summary.textContent = `Privacy ${privacyPassed ? "passed" : "needs review"} · Governance ${governancePassed ? "passed" : "needs review"} · ${findings.length} finding${findings.length === 1 ? "" : "s"}`;
    summary.dataset.state = privacyPassed && governancePassed ? "ready" : "degraded";
  }
  if (guidance) {
    guidance.textContent = findings.length
      ? "Review the classified findings below, then use the governed action path. No remediation is dispatched from this panel."
      : "No classified privacy or governance findings were returned. Keep rendered acceptance and release review separate.";
  }
  if (list) {
    list.replaceChildren();
    if (!findings.length) {
      const item = document.createElement("li");
      item.className = "privacy-findings-empty";
      item.textContent = "No findings returned by the latest self-check.";
      list.appendChild(item);
    } else {
      for (const finding of findings.slice(0, 24)) {
        const item = document.createElement("li");
        const severity = String(finding.severity || finding.level || "review").toUpperCase();
        const subject = String(finding.subject || finding.path || finding.kind || "Unspecified finding");
        const detail = String(finding.detail || finding.message || finding.description || "No additional detail reported.");
        item.dataset.severity = severity.toLowerCase();
        const heading = document.createElement("strong");
        heading.textContent = `${finding.domain} · ${severity} · ${subject}`;
        const copy = document.createElement("span");
        copy.textContent = detail;
        item.append(heading, copy);
        list.appendChild(item);
      }
    }
  }
  if (evidence) {
    evidence.textContent = JSON.stringify({
      privacy_passed: privacyPassed,
      privacy_finding_count: privacyFindings.length,
      governance_passed: governancePassed,
      governance_critical_count: governance.critical_count || 0,
      governance_high_count: governance.high_count || 0,
      findings: findings.slice(0, 24),
    }, null, 2);
  }
}

export async function runSelfChecks() {
  setFlow("checks");
  setBanner("Running privacy and self-governance checks.");
  publishOperatorEvent("self-checks", { passed: false, state: "pending" });
  try {
    const payload = await api("/v1/self-checks/run", "POST", {});
    setMetricStatus("privacy-card", "privacy-status", payload.privacy_passed ? "pass" : "fail");
    const governance = payload.self_governance || {};
    const governanceText = governance.passed ? "pass" : `${governance.critical_count || 0} critical`;
    setMetricStatus("governance-card", "governance-status", governanceText);
    renderSelfCheckSummary(payload);
    publishOperatorEvent("self-checks", {
      passed: payload.privacy_passed === true && governance.passed === true,
    });
    return payload;
  } catch (error) {
    publishOperatorEvent("self-checks-error", { message: error?.message || String(error) });
    throw error;
  }
}

export async function refreshInventory() {
  setFlow("loads");
  setBanner("Refreshing local skill and source inventory.");
  const payload = await api("/v1/inventory/refresh", "POST", {});
  state.inventoryState = payload;

  const incidents = sortIncidents(payload.incidents || []);
  const skills = sortSkills(payload.skills || []);
  const sources = sortSources(payload.sources || []);
  state.inventoryRows = { skills, incidents, sources };
  const skillCount = reportedCount(payload, "skill_count");
  const sourceCount = reportedCount(payload, "source_count");
  const incidentCount = hasOwn(payload, "incident_count")
    ? payload.incident_count
    : Array.isArray(payload.incidents) ? incidents.length : "Unknown (not reported)";

  setMetricCount("skills-card", "skill-count", skillCount, metricTone(skillCount));
  setMetricCount("sources-card", "source-count", sourceCount, metricTone(sourceCount));
  setMetricCount("incidents-card", "incident-count", incidentCount, metricTone(incidentCount));
  document.getElementById("advisor-note").textContent = payload.advisor_note || "Local advisor unavailable. Running deterministic-only inventory.";

  renderInventoryTables();
  summarizeInventory(payload);
  renderPriorityQueue(payload);
  renderInterop(payload);
  publishOperatorEvent("inventory", payload);
  const readyEvidence = explicitReady(payload);
  setFlow(readyEvidence ? "ready" : "loads");
  setBanner(readyEvidence
    ? "Inventory returned explicit readiness evidence; verify source, freshness, and rendered postcondition."
    : "Inventory loaded as supporting evidence; readiness and operator actions remain gated.");
  await refreshCases();
  const currentSubject = selectedSubject();
  const subjectStillKnown = skills.some((row) => row.name === currentSubject)
    || incidents.some((row) => row.subject === currentSubject);
  renderSubjectDetails(subjectStillKnown ? currentSubject : "");
  return payload;
}

/**
 * Refresh the operator-facing read model without dispatching autonomous work.
 * Health is always attempted; inventory is a guarded POST and may remain
 * unavailable while the Electron backend is degraded. The partial result is
 * still useful to the operator and is surfaced by the status console.
 */
export async function refreshOperatorSurface() {
  const health = await refreshHealth();
  if (!health) {
    return {
      ok: false,
      status: "unavailable",
      health: null,
      inventory: null,
      inventoryError: "local agent unavailable",
    };
  }
  try {
    return { health, inventory: await refreshInventory(), inventoryError: null };
  } catch (error) {
    const inventoryError = error?.message || String(error);
    publishOperatorEvent("inventory-error", { message: inventoryError });
    return {
      ok: false,
      status: "failed",
      health,
      inventory: null,
      inventoryError,
    };
  }
}

export function bindInventorySearch() {
  const input = document.getElementById("inventory-search");
  const clear = document.getElementById("clear-inventory-search");
  if (!input || !clear || input.dataset.inventorySearchBound === "true") return;
  input.dataset.inventorySearchBound = "true";
  input.addEventListener("input", (event) => {
    state.inventoryQuery = String(event.target?.value || "").trim();
    renderInventoryTables();
  });
  clear.addEventListener("click", () => {
    state.inventoryQuery = "";
    input.value = "";
    renderInventoryTables();
    input.focus();
  });
}

export function renderInventoryTables() {
  const rows = state.inventoryRows || { skills: [], incidents: [], sources: [] };
  const skills = filterInventoryRows(rows.skills || [], state.inventoryQuery).slice(0, 240);
  const incidents = filterInventoryRows(rows.incidents || [], state.inventoryQuery).slice(0, 120);
  const sources = filterInventoryRows(rows.sources || [], state.inventoryQuery);
  renderTableRows("skills-body", skills, [
    (row) => escapeHtml(row.name),
    (row) => escapeHtml(row.source_type),
    (row) => createPill(row.local_presence || "pending", normalizeTone(row.local_presence)),
    (row) => createPill(row.risk_class || "pending", row.legitimacy_status === "blocked_hostile" ? "blocked" : row.risk_class, "severity-pill"),
    (row) => createPill(row.recommended_action || "review", normalizeTone(row.recommended_action)),
  ], {
    subjectKey: "name",
    onSubjectSelected: handleSubjectSelection,
  });
  renderTableRows("incidents-body", incidents, [
    (row) => createPill(row.severity || "review", row.severity, "severity-pill"),
    (row) => escapeHtml(row.subject),
    (row) => escapeHtml(row.summary),
  ], {
    subjectKey: "subject",
    onSubjectSelected: handleSubjectSelection,
  });
  renderSourceTables(sources);
  setText("inventory-search-status", state.inventoryQuery
    ? `Filter “${state.inventoryQuery}”: ${skills.length} skills, ${incidents.length} incidents, ${sources.length} sources`
    : `Showing ${rows.skills?.length || 0} skills, ${rows.incidents?.length || 0} incidents, ${rows.sources?.length || 0} sources`);
}

async function passiveRefreshInventory() {
  if (typeof document !== "undefined" && document.visibilityState === "hidden") {
    return;
  }
  const now = Date.now();
  if (now - state.lastPassiveInventoryRefreshAt < 5000) {
    return;
  }
  state.lastPassiveInventoryRefreshAt = now;
  await refreshInventory().catch(() => null);
}

export async function refreshCapabilityPacks() {
  const payload = await api("/v1/capability-packs");
  renderCapabilityPacks(payload);
  return payload;
}

export async function refreshPublicReadiness() {
  const payload = await api("/v1/public-readiness/run", "POST", {});
  document.getElementById("readiness-status").textContent = payload.passed
    ? "Payload passed; operator/public-release review remains separate"
    : `${payload.critical_count || 0} critical / ${payload.high_count || 0} high`;
  document.getElementById("readiness-feed").textContent = JSON.stringify(payload, null, 2);
  return payload;
}

async function refreshAbout() {
  const payload = await api("/v1/about");
  setText("about-application", payload.application || "Skill Arbiter Security Console");
  setText("about-version", payload.version || "pending");
  setText("about-developer", payload.developer || "grtninja");
  setText("about-license", payload.license || "MIT");
  setText("about-description", payload.description || "No description available.");
  state.pollProfile = parsePollProfile(payload);
  renderSupportChannels(payload.support_channels || []);
}

export async function refreshAuditLog() {
  const payload = await api("/v1/audit-log");
  document.getElementById("audit-feed").textContent = JSON.stringify(payload.events || [], null, 2);
}

async function refreshCases() {
  const payload = await api("/v1/mitigation/cases");
  state.casesState = payload.cases || [];
  renderCasesFeed();
  renderSubjectDetails(selectedSubject());
}

async function hydrateDeferredPanels() {
  await refreshSkillGame().catch((error) => {
    renderSkillGameError(error);
  });
  await refreshCollaboration().catch((error) => {
    renderCollaborationError(error);
  });
  await refreshPublicReadiness().catch(() => null);
  await refreshAuditLog().catch(() => null);
  await refreshCapabilityPacks().catch((error) => {
    renderCapabilityPackError(error);
  });
}

async function completeBootstrap(healthPayload = null) {
  if (state.bootstrapHydrated) {
    return;
  }
  state.bootstrapHydrated = true;
  clearScheduledRefresh("bootstrap-recover");
  // Hydrate read-only runtime facts before authenticated mutation routes.
  // This keeps live skill counts visible when the Electron bridge is still attaching.
  await refreshAgentRuntime().catch(() => null);
  await runSelfChecks().catch(() => null);
  await refreshInventory().catch((error) => {
    setBanner("Inventory refresh unavailable; live runtime facts remain visible (" + error.message + ").");
  });
  const profileFromHealth = parsePollProfile(healthPayload || {});
  const profile = state.pollProfile;
  state.pollProfile = {
    health_ms: Math.max(60000, profile.health_ms || profileFromHealth.health_ms),
    passive_inventory_ms: Math.max(300000, profile.passive_inventory_ms || profileFromHealth.passive_inventory_ms),
    skill_game_ms: 0,
    collaboration_ms: 0,
    stack_runtime_ms: 0,
  };
  scheduleRefresh("health", state.pollProfile.health_ms, () => refreshHealth(), {
    initialDelayMs: 0,
    visibleOnly: false,
  });
  scheduleRefresh("inventory", state.pollProfile.passive_inventory_ms, () => passiveRefreshInventory(), {
    initialDelayMs: Math.min(300000, state.pollProfile.health_ms + 5000),
    visibleOnly: true,
  });
  window.addEventListener("focus", () => {
    withPollGate("health", () => refreshHealth(), { minGapMs: 10000, visibleOnly: false });
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") {
      withPollGate("health", () => refreshHealth(), { minGapMs: 10000, visibleOnly: false });
    }
  });
  window.setTimeout(() => {
    hydrateDeferredPanels().catch(() => null);
  }, 250);
}

export async function planMitigationCase() {
  const subject = selectedSubject();
  if (!subject) {
    throw new Error("select or enter a subject first");
  }
  const payload = await api("/v1/mitigation/plan", "POST", { subject });
  state.currentCaseId = payload.case.case_id;
  state.casesState = [payload.case, ...state.casesState.filter((row) => row.case_id !== payload.case.case_id)];
  setBanner(`Mitigation case planned for ${subject}`);
  renderSubjectDetails(subject);
  await refreshCases();
}

export async function runMitigationAction(action) {
  const confirmationMap = {
    strip: "Strip suspicious artifacts for the selected subject?",
    rebuild: "Rebuild the selected subject from a trusted source?",
    remove_or_refactor: "Remove the installed subject or mark the candidate for refactor?",
  };
  if (confirmationMap[action] && !window.confirm(confirmationMap[action])) {
    setBanner(`Mitigation action cancelled: ${action}`);
    return;
  }
  if (!state.currentCaseId) {
    await planMitigationCase();
  }
  const payload = await api("/v1/mitigation/execute", "POST", { case_id: state.currentCaseId, action });
  state.currentCaseId = payload.case.case_id;
  state.casesState = [payload.case, ...state.casesState.filter((row) => row.case_id !== payload.case.case_id)];
  setBanner(`Mitigation action returned supporting backend evidence for ${action}; inspect the rendered postcondition.`);
  renderSubjectDetails(payload.case.subject);
  await refreshCases();
  await refreshAuditLog();
  if (action === "repeat" || action === "rebuild" || action === "remove_or_refactor") {
    await refreshInventory();
  }
}

export async function acceptSelectedReview() {
  const subject = selectedSubject();
  if (!subject) {
    throw new Error("select a reviewed subject first");
  }
  const payload = await api("/v1/review/accept", "POST", { subject });
  setBanner(`Accepted review response received for ${subject}; verify the rendered postcondition.`);
  await refreshInventory();
  await refreshCases();
  await refreshAuditLog();
  return payload;
}

export async function revokeSelectedReview() {
  const subject = selectedSubject();
  if (!subject) {
    throw new Error("select a reviewed subject first");
  }
  const payload = await api("/v1/review/revoke", "POST", { subject });
  setBanner(`Revoke response received for ${subject}; verify the rendered postcondition.`);
  await refreshInventory();
  await refreshCases();
  await refreshAuditLog();
  return payload;
}

export async function bootstrap() {
  bindInventorySearch();
  setFlow("app-open");
  await refreshAbout().catch(() => null);
  let healthPayload = null;
  let attached = false;
  for (let attempt = 0; attempt < 30; attempt += 1) {
    healthPayload = await refreshHealth();
    attached = Boolean(healthPayload);
    if (attached) {
      break;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  if (!attached) {
    setBanner("Agent unavailable. Review the local Python/runtime state.");
    scheduleRefresh("bootstrap-recover", 5000, async () => {
      const recovered = await refreshHealth();
      if (recovered) {
        await completeBootstrap(recovered);
      }
    }, {
      initialDelayMs: 1000,
      visibleOnly: false,
    });
    return;
  }
  await completeBootstrap(healthPayload);
}
