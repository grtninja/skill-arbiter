import { setBanner } from "./modules/dom.js";
import {
  acceptSelectedReview,
  bootstrap,
  planMitigationCase,
  refreshAuditLog,
  refreshCollaboration,
  refreshInventory,
  refreshOperatorSurface,
  refreshPublicReadiness,
  refreshSkillGame,
  revokeSelectedReview,
  runMitigationAction,
  runSelfChecks,
} from "./modules/app_runtime.js";
import {
  renderCollaborationError,
  renderSkillGameError,
} from "./modules/runtime_view.js";

const SURFACE_STATES = Object.freeze({
  pending: "Pending",
  requesting: "Requesting",
  supporting: "Supporting evidence",
  healthy: "Healthy evidence",
  action_required: "Action required",
  unavailable: "Unavailable",
  failed: "Failed",
  blocked: "Blocked",
  unknown: "Unknown (not reported)",
});

function normalizeSurfaceState(value) {
  const raw = String(value || "unknown").trim().toLowerCase();
  if (raw === "probe pending" || raw === "loading") return "pending";
  if (raw === "response received" || raw === "supporting response" || raw === "supporting success") return "supporting";
  if (["interactive", "busy", "attention", "review result"].includes(raw)) return "action_required";
  if (["request failed", "bootstrap failed", "error"].includes(raw)) return "failed";
  if (["ready", "healthy"].includes(raw)) return "healthy";
  if (["blocked", "denied"].includes(raw)) return "blocked";
  return Object.prototype.hasOwnProperty.call(SURFACE_STATES, raw) ? raw : "unknown";
}

function setSurfaceProof(state, detail) {
  const normalized = normalizeSurfaceState(state);
  const label = SURFACE_STATES[normalized];
  const backend = document.getElementById("backend-status");
  const backendDetail = document.getElementById("backend-detail");
  const surface = document.getElementById("surface-proof");
  if (backend) {
    backend.textContent = label;
    backend.dataset.state = normalized;
  }
  if (surface) {
    surface.dataset.state = normalized;
  }
  if (backendDetail && detail) {
    backendDetail.textContent = detail;
  }
}

function setVisibleProof(state, detail) {
  const normalized = normalizeSurfaceState(state);
  const visible = document.getElementById("visible-status");
  const visibleDetail = document.getElementById("visible-detail");
  if (visible) {
    visible.textContent = SURFACE_STATES[normalized];
    visible.dataset.state = normalized;
  }
  if (visibleDetail && detail) {
    visibleDetail.textContent = detail;
  }
}

function actionEvidence(result, label) {
  const status = String(
    result?.action_result?.state
      || result?.action_result
      || result?.state
      || result?.status
      || result?.outcome
      || "",
  ).toLowerCase();
  if (result?.ok === false || ["blocked", "failed", "error", "denied", "unavailable"].includes(status)) {
    return {
      state: "blocked",
      detail: `${label} returned a blocked or failed result (${status || "not reported"}); review causal evidence before retrying.`,
    };
  }
  if (result?.ok === true && ["ready", "healthy", "ok", "pass", "complete", "completed", "accepted", "executed"].includes(status)) {
    return {
      state: "supporting",
      detail: `${label} returned explicit backend status ${status}; inspect the rendered postcondition.`,
    };
  }
  return {
    state: "supporting",
    detail: `${label} returned supporting backend data; semantic action result and visible acceptance remain unreported.`,
  };
}

const busyActions = new Set();

const MUTATING_ACTION_IDS = Object.freeze([
  "refresh-inventory",
  "refresh-readiness",
  "plan-mitigation",
  "accept-review",
  "revoke-review",
  "mitigate-quarantine",
  "mitigate-strip",
  "mitigate-request",
  "mitigate-rebuild",
  "mitigate-blacklist",
  "mitigate-remove",
  "mitigate-repeat",
]);

// Keep backend transport, agent attachment, and inventory freshness as
// separate gates.  A ready Electron window without a live /v1/health
// observation is not an attached operator route, and a failed inventory
// refresh must not leave destructive controls enabled against stale rows.
const INVENTORY_REQUIRED_ACTION_IDS = new Set([
  "plan-mitigation",
  "accept-review",
  "revoke-review",
  "mitigate-quarantine",
  "mitigate-strip",
  "mitigate-request",
  "mitigate-rebuild",
  "mitigate-blacklist",
  "mitigate-remove",
  "mitigate-repeat",
]);

let backendRouteReady = false;
let localAgentAttached = false;
let liveInventoryReady = false;
let selfChecksReady = false;

function setActionBusy(element, busy) {
  const backendReady = element.dataset.backendReady !== "false";
  element.disabled = busy || !backendReady;
  element.setAttribute("aria-busy", busy ? "true" : "false");
}

function setActionAvailability(element, available, reason = "") {
  if (!element || busyActions.has(element.id)) return;
  element.disabled = !available;
  element.dataset.backendReady = String(available);
  element.setAttribute("aria-disabled", String(!available));
  if (available) {
    element.removeAttribute("title");
  } else if (reason) {
    element.title = reason;
  }
}

function applyOperatorActionGate() {
  const routeAttached = backendRouteReady && localAgentAttached && selfChecksReady;
  for (const id of MUTATING_ACTION_IDS) {
    const requiresInventory = INVENTORY_REQUIRED_ACTION_IDS.has(id);
    const available = routeAttached && (!requiresInventory || liveInventoryReady);
    let reason = "";
    if (!backendRouteReady) {
      reason = "Disabled until the window backend reports ready; refresh live state to recheck.";
    } else if (!localAgentAttached) {
      reason = "Disabled until /v1/health confirms that the local agent is attached.";
    } else if (!selfChecksReady) {
      reason = "Disabled until current-session privacy and governance self-checks pass.";
    } else if (requiresInventory && !liveInventoryReady) {
      reason = "Disabled until a fresh local skill inventory is loaded; refresh inventory first.";
    }
    setActionAvailability(document.getElementById(id), available, reason);
  }
}

function applyBackendActionGate(status) {
  backendRouteReady = String(status || "unknown").trim().toLowerCase() === "ready";
  applyOperatorActionGate();
}

function bindAction(id, handler, label = id) {
  const element = document.getElementById(id);
  if (!element) return;
  element.addEventListener("click", async () => {
    if (busyActions.has(id)) {
      setSurfaceProof("action_required", `${label} is already running; duplicate dispatch suppressed.`);
      return;
    }
    busyActions.add(id);
    setActionBusy(element, true);
    setSurfaceProof("requesting", `${label} sent; waiting for the local route.`);
    setVisibleProof("action_required", "Action submitted; inspect the rendered result and postcondition.");
    try {
      const result = await handler();
      const evidence = actionEvidence(result, label);
      setSurfaceProof(evidence.state, evidence.detail);
      setVisibleProof("supporting", "Supporting response rendered; operator acceptance remains separate.");
    } catch (error) {
      const message = error?.message || String(error);
      setSurfaceProof("failed", `${label} did not return a usable backend response.`);
      setVisibleProof("action_required", "The shell remains available; inspect the error and choose the next bounded action.");
      setBanner(message);
    } finally {
      busyActions.delete(id);
      setActionBusy(element, false);
      applyOperatorActionGate();
    }
  });
}

function bindRefreshWithRenderer(id, handler, errorRenderer, label) {
  const element = document.getElementById(id);
  if (!element) return;
  element.addEventListener("click", async () => {
    if (busyActions.has(id)) {
      setSurfaceProof("action_required", `${label} is already running; duplicate dispatch suppressed.`);
      return;
    }
    busyActions.add(id);
    setActionBusy(element, true);
    setSurfaceProof("requesting", `${label} sent; waiting for the local route.`);
    setVisibleProof("action_required", "Refresh submitted; inspect the rendered panel after the response.");
    try {
      const result = await handler();
      const evidence = actionEvidence(result, label);
      setSurfaceProof(evidence.state, evidence.detail);
      setVisibleProof("supporting", "Refresh rendered; operator acceptance remains separate.");
    } catch (error) {
      errorRenderer(error);
      setSurfaceProof("failed", `${label} did not return a usable backend response.`);
      setVisibleProof("action_required", "The shell remains visible; inspect the error detail and keep evidence.");
      setBanner(`${label} failed: ${error?.message || String(error)}`);
    } finally {
      busyActions.delete(id);
      setActionBusy(element, false);
      applyOperatorActionGate();
    }
  });
}

setVisibleProof("pending", "Rendered shell loaded; visible operator acceptance has not been observed.");
setSurfaceProof("pending", "Waiting for the local agent; backend responses are supporting evidence only.");

bindAction("run-checks", runSelfChecks, "Self checks");
bindAction("refresh-inventory", refreshInventory, "Inventory refresh");
bindAction("operator-refresh", refreshOperatorSurface, "Live state refresh");
bindRefreshWithRenderer("refresh-skill-game", refreshSkillGame, renderSkillGameError, "Skill Game refresh");
bindRefreshWithRenderer("refresh-collaboration", refreshCollaboration, renderCollaborationError, "Collaboration refresh");
bindAction("refresh-readiness", refreshPublicReadiness, "Readiness refresh");
bindAction("refresh-log", refreshAuditLog, "Audit refresh");
bindAction("plan-mitigation", planMitigationCase, "Mitigation planning");
bindAction("accept-review", acceptSelectedReview, "Review acceptance");
bindAction("revoke-review", revokeSelectedReview, "Review revocation");
bindAction("mitigate-quarantine", () => runMitigationAction("quarantine"), "Quarantine");
bindAction("mitigate-strip", () => runMitigationAction("strip"), "Strip");
bindAction("mitigate-request", () => runMitigationAction("request"), "Review request");
bindAction("mitigate-rebuild", () => runMitigationAction("rebuild"), "Rebuild");
bindAction("mitigate-blacklist", () => runMitigationAction("blacklist"), "Blacklist");
bindAction("mitigate-remove", () => runMitigationAction("remove_or_refactor"), "Remove or refactor");
bindAction("mitigate-repeat", () => runMitigationAction("repeat"), "Repeat scan");

bootstrap()
  .then(() => {
    mountOperatorHomeV3();
    setSurfaceProof("supporting", "Initial bootstrap returned supporting evidence; inspect each panel for explicit state and rendered postconditions.");
    setVisibleProof("supporting", "The operator surface is rendered; backend completion is not a substitute for acceptance.");
  })
  .catch((error) => {
    const message = error?.message || String(error);
    setSurfaceProof("failed", "The local route did not complete bootstrap.");
    setVisibleProof("action_required", "The shell remains visible for bounded recovery and evidence review.");
    setBanner(message);
  });

function installBackendStateBridge() {
  const bridge = window.skillArbiterBackend;
  if (!bridge?.getStatus) {
    applyBackendActionGate("unknown");
    return;
  }
  const banner = document.getElementById('skill-arbiter-backend-state');
  if (!banner || banner.dataset.bridgeBound === 'true') return;
  banner.dataset.bridgeBound = 'true';
  const paint = (state) => {
    const status = state?.status || 'unknown';
    const label = status === 'ready' ? 'ready' : status === 'retrying' ? 'retrying' : status === 'degraded' ? 'degraded' : 'starting';
    const retry = state?.next_retry_at ? ' next retry=' + state.next_retry_at : '';
    banner.dataset.status = status;
    banner.textContent = 'Backend ' + label + ': ' + (state?.reason || 'not reported') + '. ' + (status === 'ready' ? 'Agent attachment and inventory gates still apply.' : 'Actions disabled until ready (fail-closed).') + retry;
    applyBackendActionGate(status);
    renderOperatorBackendStatus(state);
  };
  bridge.onStatus?.(paint);
  bridge.getStatus().then(paint).catch((error) => paint({ status: 'unknown', reason: error?.message || String(error) }));
}

installBackendStateBridge();

window.addEventListener("skill-arbiter:self-checks", (event) => {
  selfChecksReady = event.detail?.passed === true;
  applyOperatorActionGate();
});

window.addEventListener("skill-arbiter:self-checks-error", () => {
  selfChecksReady = false;
  applyOperatorActionGate();
});

// Candidate 2026-08-03: the operator console is a persistent, read-only
// status surface. Legacy evidence panels remain visible and keep their IDs;
// no autonomous dispatch is introduced by this layer.
const operatorSnapshot = {
  backend: { status: "pending", detail: "Electron backend state not reported." },
  health: null,
  inventory: null,
  inventoryError: null,
  lastUpdated: null,
};

function operatorConsoleElement(id) {
  return document.getElementById(id);
}

function operatorConsoleSet(id, value, state = "unknown") {
  const element = operatorConsoleElement(id);
  if (!element) return;
  element.textContent = value;
  element.dataset.state = state;
  const card = element.closest?.("[data-status-card]");
  if (card) card.dataset.state = state;
}

function operatorConsoleTimestamp() {
  return new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date());
}

function renderOperatorConsole() {
  const health = operatorSnapshot.health;
  const backendStatus = String(operatorSnapshot.backend.status || "unknown").toLowerCase();
  const agentStatus = health ? String(health.status || "unknown").toLowerCase() : "unavailable";
  const runtime = health?.stack_runtime || {};
  const serviceSummary = runtime?.service_health?.summary || {};
  const requiredTotal = Number(serviceSummary.required_services_total || 0);
  const requiredHealthy = Number(serviceSummary.required_services_healthy || 0);
  const servicesReported = Number.isFinite(requiredTotal) && requiredTotal > 0;
  const servicesReady = servicesReported && requiredHealthy >= requiredTotal;
  const inventory = operatorSnapshot.inventory;
  const inventoryRows = inventory && Array.isArray(inventory.skills) ? inventory.skills.length : 0;
  const backendReady = backendStatus === "ready";
  const agentReady = agentStatus === "ok";
  const inventoryReady = Boolean(
    inventory
      && !operatorSnapshot.inventoryError
      && Array.isArray(inventory.skills)
      && Array.isArray(inventory.sources),
  );
  backendRouteReady = backendReady;
  localAgentAttached = agentReady;
  liveInventoryReady = inventoryReady;
  applyOperatorActionGate();
  const overall = !backendReady
    ? (backendStatus === "degraded" || backendStatus === "retrying" ? backendStatus : "pending")
    : !agentReady
      ? "unavailable"
      : !servicesReady || !inventoryReady
        ? "degraded"
        : "ready";
  const root = operatorConsoleElement("operator-console");
  if (root) root.dataset.state = overall;
  const stateLabel = overall === "ready" ? "READY" : overall === "unavailable" ? "UNAVAILABLE" : overall.toUpperCase();
  operatorConsoleSet("operator-console-state", stateLabel, overall);

  const backendLabel = backendReady ? "READY" : backendStatus.toUpperCase();
  operatorConsoleSet("operator-backend-state", backendLabel, backendStatus);
  operatorConsoleSet("operator-backend-detail", operatorSnapshot.backend.detail || "Backend state not reported.", backendStatus);

  const agentLabel = health ? (agentReady ? "ATTACHED" : agentStatus.toUpperCase()) : "NO RESPONSE";
  const agentDetail = health
    ? `${health.application || "nullclaw-agent"} · host ${health.host_id || "not reported"} · /v1/health ${agentReady ? "confirmed" : "not ready"}`
    : "GET /v1/health did not return a live observation.";
  operatorConsoleSet("operator-agent-state", agentLabel, agentReady ? "ready" : "unavailable");
  operatorConsoleSet("operator-agent-detail", agentDetail, agentReady ? "ready" : "unavailable");

  const serviceLabel = servicesReported ? `${requiredHealthy} / ${requiredTotal} healthy` : "NOT REPORTED";
  const serviceDetail = servicesReported
    ? (servicesReady ? "All required services reported healthy." : `${requiredTotal - requiredHealthy} required service(s) need review.`)
    : "No required-service summary was reported by the local agent.";
  operatorConsoleSet("operator-services-state", serviceLabel, servicesReady ? "ready" : "degraded");
  operatorConsoleSet("operator-services-detail", serviceDetail, servicesReady ? "ready" : "degraded");

  const inventoryLabel = !inventory
    ? "NOT LOADED"
    : inventoryReady
      ? `${inventoryRows} skills · ${Array.isArray(inventory.incidents) ? inventory.incidents.length : 0} incidents`
      : `STALE · ${inventoryRows} skills`;
  const inventoryDetail = !inventory
    ? operatorSnapshot.inventoryError || "No inventory refresh has completed."
    : inventoryReady
      ? `${Array.isArray(inventory.sources) ? inventory.sources.length : 0} sources · refreshed from local agent`
      : `Last successful snapshot shown; latest refresh failed: ${operatorSnapshot.inventoryError || "inventory shape was not reported"}`;
  operatorConsoleSet("operator-inventory-state", inventoryLabel, inventoryReady ? "ready" : inventory ? "stale" : "degraded");
  operatorConsoleSet("operator-inventory-detail", inventoryDetail, inventoryReady ? "ready" : inventory ? "stale" : "degraded");

  const advisorStatus = String(health?.advisor_status || "").toLowerCase();
  const advisorLabel = !health ? "NOT REPORTED" : !health.advisor_enabled ? "DISABLED" : health.advisor_model || advisorStatus || "UNAVAILABLE";
  const advisorState = advisorStatus === "selection_required" || advisorStatus === "offline" ? "degraded" : health ? "ready" : "unknown";
  const advisorDetail = !health
    ? "Model selection and route state are evidence-only."
    : health.advisor_detail || health.advisor_base_url || "Advisor route detail not reported.";
  operatorConsoleSet("operator-advisor-state", advisorLabel, advisorState);
  operatorConsoleSet("operator-advisor-detail", advisorDetail, advisorState);

  let nextAction = "Review critical queue";
  let nextDetail = "No autonomous action is scheduled; choose a bounded operator action below.";
  if (!backendReady) {
    nextAction = "Wait for backend ready";
    nextDetail = "Refresh live state; mutation controls remain fail-closed until the window backend reports ready.";
  } else if (!health) {
    nextAction = "Refresh live state";
    nextDetail = "The local agent has not returned health evidence.";
  } else if (advisorStatus === "selection_required") {
    nextAction = "Select advisor model";
    nextDetail = "Choose a model through the local operator surface before requesting advice.";
  } else if (!servicesReady) {
    nextAction = "Review service health";
    nextDetail = serviceDetail;
  } else if (!inventoryReady) {
    nextAction = "Refresh inventory";
    nextDetail = operatorSnapshot.inventoryError || "Inventory evidence is not loaded yet.";
  }
  operatorConsoleSet("operator-next-action", nextAction, overall);
  operatorConsoleSet("operator-next-detail", nextDetail, overall);
  const summary = overall === "ready"
    ? "Live agent, required services, and inventory evidence are present. Review before acting."
    : overall === "unavailable"
      ? "The local agent is unavailable; no readiness or action capability is inferred."
      : "The surface is usable for evidence review, but one or more readiness gates remain unresolved.";
  const summaryElement = operatorConsoleElement("operator-console-summary");
  if (summaryElement) summaryElement.textContent = summary;
  const updated = operatorConsoleElement("operator-last-updated");
  if (updated && operatorSnapshot.lastUpdated) updated.textContent = `Last observation: ${operatorSnapshot.lastUpdated}`;
}

function renderOperatorBackendStatus(status) {
  operatorSnapshot.backend = {
    status: status?.status || "unknown",
    detail: status?.last_error ? `${status.reason || "backend state"}: ${status.last_error}` : (status?.reason || "Backend state not reported."),
  };
  const backendStatus = String(status?.status || "unknown").toLowerCase();
  if (backendStatus !== "ready") {
    // A window-backend transition invalidates the inventory freshness gate,
    // even if the last health payload is still cached in the renderer.
    operatorSnapshot.inventoryError = status?.last_error
      || `window backend ${backendStatus}; inventory freshness cannot be confirmed`;
  }
  operatorSnapshot.lastUpdated = operatorConsoleTimestamp();
  renderOperatorConsole();
}

function installOperatorConsoleBridge() {
  const root = operatorConsoleElement("operator-console");
  if (!root || root.dataset.bridgeBound === "true") return;
  root.dataset.bridgeBound = "true";
  window.addEventListener("skill-arbiter:health", (event) => {
    operatorSnapshot.health = event.detail || null;
    operatorSnapshot.lastUpdated = operatorConsoleTimestamp();
    renderOperatorConsole();
  });
  window.addEventListener("skill-arbiter:health-error", (event) => {
    operatorSnapshot.health = null;
    // A failed health observation invalidates the last inventory freshness
    // gate. Keep the rows visible for diagnosis, but never leave the card in
    // a READY state after the agent route has disappeared.
    operatorSnapshot.inventoryError = event.detail?.message || "local agent unavailable";
    operatorSnapshot.lastUpdated = operatorConsoleTimestamp();
    operatorConsoleSet("operator-agent-detail", event.detail?.message || "GET /v1/health failed.", "unavailable");
    renderOperatorConsole();
  });
  window.addEventListener("skill-arbiter:inventory", (event) => {
    operatorSnapshot.inventory = event.detail || null;
    operatorSnapshot.inventoryError = null;
    operatorSnapshot.lastUpdated = operatorConsoleTimestamp();
    renderOperatorConsole();
  });
  window.addEventListener("skill-arbiter:inventory-error", (event) => {
    operatorSnapshot.inventoryError = event.detail?.message || "inventory refresh failed";
    operatorSnapshot.lastUpdated = operatorConsoleTimestamp();
    renderOperatorConsole();
  });
  renderOperatorConsole();
}

installOperatorConsoleBridge();

function operatorHomeV3Text(id, fallback = "Not reported") {
  const value = document.getElementById(id)?.textContent?.trim();
  return value || fallback;
}

function operatorHomeV3ReportedMetric(status) {
  const metric = status?.mx3_metric || status?.device_metric;
  if (!metric || metric.reported !== true || typeof metric.value !== "number" || !Number.isFinite(metric.value)) {
    return null;
  }
  if (typeof metric.unit !== "string" || !metric.unit.trim()) return null;
  if (typeof metric.source !== "string" || !metric.source.trim()) return null;
  return { label: metric.label || "Reported metric", value: metric.value, unit: metric.unit, source: metric.source };
}

function operatorHomeV3Snapshot(status) {
  const state = status?.status || "unknown";
  return {
    status: state,
    degraded: ["degraded", "retrying"].includes(state),
    active: state === "ready",
    active_work: {
      label: "Local runtime",
      detail: operatorHomeV3Text("stack-runtime-status", state),
      source: "existing rendered runtime status",
    },
    cause: status?.reason || "Not reported",
    next_action: status?.next_action || "Not reported",
    skills: [{ name: "Skills", state: operatorHomeV3Text("skill-count"), source: "existing rendered inventory" }],
    inventory: [
      { name: "Sources", state: operatorHomeV3Text("source-count"), source: "existing rendered inventory" },
      { name: "Incidents", state: operatorHomeV3Text("incident-count"), source: "existing rendered inventory" },
    ],
    metric: operatorHomeV3ReportedMetric(status),
  };
}

function operatorHomeV3Card(title, value, source) {
  const card = document.createElement("section");
  card.className = "operator-home-v3-card";
  const heading = document.createElement("h3");
  heading.textContent = title;
  const detail = document.createElement("p");
  detail.textContent = value;
  const evidence = document.createElement("small");
  evidence.textContent = `Source: ${source}`;
  card.append(heading, detail, evidence);
  return card;
}

function operatorHomeV3Render(host, detail, model) {
  const detailWasVisible = detail.hidden === false;
  while (host.firstChild) host.removeChild(host.firstChild);
  while (detail.firstChild) detail.removeChild(detail.firstChild);
  host.hidden = false;
  host.setAttribute("aria-hidden", "false");
  detail.hidden = !detailWasVisible;
  detail.setAttribute("aria-hidden", String(detail.hidden));
  host.dataset.state = model.status;
  const header = document.createElement("header");
  header.className = "operator-home-v3-header";
  header.textContent = model.status;
  const active = document.createElement("p");
  active.textContent = `${model.active_work.label}: ${model.active_work.detail}`;
  host.append(header, active);
  host.append(
    operatorHomeV3Card("Cause", model.cause, "existing backend status helper"),
    operatorHomeV3Card("Next action", model.next_action, "existing backend status helper"),
  );
  const lists = document.createElement("div");
  lists.className = "operator-home-v3-lists";
  for (const [title, values] of [["Skills", model.skills], ["Inventory", model.inventory]]) {
    const card = document.createElement("section");
    card.className = "operator-home-v3-card";
    const heading = document.createElement("h3");
    heading.textContent = title;
    const list = document.createElement("ul");
    for (const item of values) {
      const row = document.createElement("li");
      row.textContent = `${item.name}: ${item.state} (Source: ${item.source})`;
      list.appendChild(row);
    }
    card.append(heading, list);
    lists.appendChild(card);
  }
  host.appendChild(lists);
  if (model.metric) {
    host.appendChild(operatorHomeV3Card(model.metric.label, `${model.metric.value} ${model.metric.unit}`, model.metric.source));
  }
  detail.append(
    operatorHomeV3Card("Active work", model.active_work.detail, model.active_work.source),
    operatorHomeV3Card("Cause", model.cause, "existing backend status helper"),
    operatorHomeV3Card("Next action", model.next_action, "existing backend status helper"),
  );
}

function mountOperatorHomeV3() {
  const staticConsole = document.getElementById("operator-console");
  if (staticConsole) {
    installOperatorConsoleBridge();
    return;
  }
  const bridge = window.skillArbiterBackend;
  const main = document.querySelector("main");
  if (!bridge?.getStatus || !main) return;
  if (document.querySelector("[data-skill-arbiter-operator-home-v3]")) return;
  const root = document.createElement("section");
  root.dataset.skillArbiterOperatorHomeV3 = "true";
  root.setAttribute("aria-label", "Operator home");
  const home = document.createElement("div");
  home.dataset.operatorHomeV3Mount = "home";
  const detail = document.createElement("div");
  detail.dataset.operatorHomeV3Mount = "detail";
  detail.id = "operator-home-v5-details";
  detail.hidden = true;
  detail.setAttribute("aria-hidden", "true");
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.setAttribute("aria-expanded", "false");
  toggle.textContent = "Review details";
  root.append(toggle, home, detail);
  main.prepend(root);
  const legacyPanels = Array.from(main.children)
    .filter((child) => child !== root && child.classList?.contains("panel"));
  const legacyPanelState = legacyPanels.map((panel) => ({
    panel,
    hidden: panel.hidden,
    hasAriaHidden: panel.hasAttribute("aria-hidden"),
    ariaHidden: panel.getAttribute("aria-hidden"),
  }));
  const panelIds = legacyPanels.map((panel) => panel.id).filter(Boolean);
  toggle.setAttribute("aria-controls", [detail.id, ...panelIds].join(" "));
  let detailsVisible = false;
  const setDetailsVisible = (visible) => {
    detailsVisible = visible;
    detail.hidden = !visible;
    detail.setAttribute("aria-hidden", String(detail.hidden));
    toggle.setAttribute("aria-expanded", String(visible));
    toggle.textContent = visible ? "Hide details" : "Review details";
    for (const state of legacyPanelState) {
      if (!visible) {
        state.panel.hidden = true;
        state.panel.setAttribute("aria-hidden", "true");
        continue;
      }
      state.panel.hidden = state.hidden;
      if (state.hasAriaHidden) state.panel.setAttribute("aria-hidden", state.ariaHidden);
      else state.panel.removeAttribute("aria-hidden");
    }
  };
  const legacyPanelById = new Map(legacyPanelState.map((state) => [state.panel.id, state.panel]));
  for (const link of main.querySelectorAll("a.mx3-nav-link[href^='#']")) {
    const targetId = link.getAttribute("href")?.slice(1);
    if (!targetId || !legacyPanelById.has(targetId)) continue;
    link.addEventListener("click", () => setDetailsVisible(true));
  }
  toggle.addEventListener("click", () => setDetailsVisible(!detailsVisible));
  setDetailsVisible(false);
  let lastStatus = null;
  const renderStatus = (status) => {
    lastStatus = status || lastStatus;
    operatorHomeV3Render(home, detail, operatorHomeV3Snapshot(lastStatus || { status: "unknown" }));
  };
  const renderStatusError = (error) => {
    const fallback = lastStatus
      ? { ...lastStatus, reason: lastStatus.reason || error?.message || "Not reported" }
      : { status: "unknown", reason: error?.message || "Not reported" };
    operatorHomeV3Render(home, detail, operatorHomeV3Snapshot(fallback));
  };
  const refreshStatus = () => bridge.getStatus().then(renderStatus).catch(renderStatusError);
  const statusBanner = document.getElementById("status-banner");
  if (statusBanner && typeof MutationObserver === "function" && root.dataset.operatorHomeV3ObserverBound !== "true") {
    root.dataset.operatorHomeV3ObserverBound = "true";
    const observer = new MutationObserver(() => {
      if (root.dataset.operatorHomeV3RefreshBusy === "true") return;
      root.dataset.operatorHomeV3RefreshBusy = "true";
      refreshStatus().finally(() => { delete root.dataset.operatorHomeV3RefreshBusy; });
    });
    observer.observe(statusBanner, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ["data-state", "data-backend-state"],
    });
    root.__operatorHomeV3Observer = observer;
  }
  refreshStatus();
}
