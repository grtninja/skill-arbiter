const DISPLAY_DEFAULTS = Object.freeze({
  path: "None reported",
  sha256: "Unknown (not reported)",
  requested_model: "Unknown (not reported)",
  resolved_model: "Unknown (not reported)",
  source: "Unknown (not reported)",
  alignment: "Unknown (not reported)",
  sequence: "None reported",
  loaded_at: "Unknown (not reported)",
  owner_job: "Unknown (not reported)",
  fallback_reason: "None reported",
});

const NON_READY_STATES = new Set([
  "selection_required",
  "unknown",
  "unavailable",
  "pending",
  "loading",
  "stale",
  "failed",
  "blocked",
]);

const STATE_LABELS = Object.freeze({
  reported_ready: "Reported ready; acceptance unverified",
  selection_required: "Selection required",
  unknown: "Unknown (not reported)",
  unavailable: "Unavailable",
  pending: "Pending",
  loading: "Loading",
  stale: "Stale evidence",
  failed: "Failed",
  blocked: "Blocked",
});

function text(value, fallback) {
  if (value === null || value === undefined) return fallback;
  const normalized = String(value).trim();
  return normalized ? normalized : fallback;
}

function firstValue(...values) {
  return values.find((value) => value !== null && value !== undefined && String(value).trim() !== "");
}

function objectOrEmpty(value) {
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}

export function extractLoadedDfp(payload) {
  const root = objectOrEmpty(payload);
  const stack = objectOrEmpty(root.stack_runtime);
  const mx3 = objectOrEmpty(root.mx3_runtime || stack.mx3);
  const loaded = objectOrEmpty(root.loaded_dfp || mx3.loaded_dfp || stack.loaded_dfp || root.dfp);

  return {
    path: firstValue(
      loaded.path,
      loaded.active_dfp_path,
      loaded.dfp_path,
      mx3.active_dfp_path,
      root.active_dfp_path,
    ),
    sha256: firstValue(
      loaded.sha256,
      loaded.sha256_hash,
      loaded.artifact_sha256,
      loaded.hash,
      root.loaded_dfp_sha256,
    ),
    requested_model: firstValue(
      loaded.requested_model,
      loaded.requested_model_id,
      root.requested_model,
    ),
    resolved_model: firstValue(
      loaded.resolved_model,
      loaded.resolved_model_id,
      loaded.model,
      root.resolved_model,
    ),
    source: firstValue(loaded.source, loaded.feeder, mx3.feeder_state, root.feeder),
    alignment: firstValue(loaded.alignment, loaded.source_alignment, root.alignment),
    sequence: firstValue(
      loaded.active_sequence_name,
      loaded.sequence_name,
      loaded.sequence,
      mx3.active_sequence_name,
      root.active_sequence_name,
    ),
    loaded_at: firstValue(
      loaded.loaded_at,
      loaded.load_time,
      loaded.last_loaded_at,
      loaded.timestamp,
      root.loaded_dfp_loaded_at,
    ),
    owner_job: firstValue(loaded.owner_job, loaded.job_id, loaded.lease_id, root.owner_job),
    fallback_reason: firstValue(loaded.fallback_reason, loaded.fallback, root.fallback_reason),
    evidence_state: firstValue(
      loaded.evidence_state,
      loaded.provenance_state,
      loaded.status,
      root.loaded_dfp_status,
    ),
  };
}

function normalizeState(value, hasIdentity) {
  const raw = String(value || "").trim().toLowerCase();
  if (["ready", "healthy", "ok", "pass", "complete", "loaded"].includes(raw)) {
    // A backend report is supporting evidence only. Never expose local readiness here.
    return "reported_ready";
  }
  if (NON_READY_STATES.has(raw)) return raw;
  return hasIdentity ? "unknown" : "unavailable";
}

function setText(id, value) {
  const element = document.getElementById(id);
  if (element) element.textContent = value;
}

function setStateText(id, value, state) {
  const element = document.getElementById(id);
  if (!element) return;
  element.textContent = value;
  element.dataset.state = state;
}

export function normalizeLoadedDfp(payload) {
  const record = extractLoadedDfp(payload);
  const values = Object.fromEntries(
    Object.entries(DISPLAY_DEFAULTS).map(([key, fallback]) => [key, text(record[key], fallback)]),
  );
  const hasIdentity = values.path !== DISPLAY_DEFAULTS.path || values.sha256 !== DISPLAY_DEFAULTS.sha256;
  const state = normalizeState(record.evidence_state, hasIdentity);
  return {
    ...values,
    evidence_state: state,
    evidence_label: STATE_LABELS[state] || STATE_LABELS.unknown,
    local_ready: false,
    has_identity: hasIdentity,
  };
}

export function renderLoadedDfpCard(payload) {
  const card = document.getElementById("loaded-dfp-provenance");
  if (!card) return null;

  const record = normalizeLoadedDfp(payload);
  card.dataset.state = record.evidence_state;
  card.dataset.localReady = "false";
  card.dataset.provenance = record.has_identity ? "reported" : "unavailable";

  setStateText("loaded-dfp-state", record.evidence_label, record.evidence_state);
  setText(
    "loaded-dfp-summary",
    record.has_identity
      ? "Loaded DFP identity reported; provenance is visible, while local acceptance remains unverified."
      : "No loaded DFP identity reported; provenance is unavailable until the local route reports it.",
  );
  setText("loaded-dfp-artifact", record.path);
  setText("loaded-dfp-sha256", record.sha256);
  setText("loaded-dfp-requested-model", record.requested_model);
  setText("loaded-dfp-resolved-model", record.resolved_model);
  setText("loaded-dfp-source", record.source);
  setText("loaded-dfp-alignment", record.alignment);
  setText("loaded-dfp-sequence", record.sequence);
  setText("loaded-dfp-loaded-at", record.loaded_at);
  setText("loaded-dfp-owner-job", record.owner_job);
  setText("loaded-dfp-fallback", record.fallback_reason);
  setStateText("loaded-dfp-evidence", record.evidence_label, record.evidence_state);
  return record;
}
