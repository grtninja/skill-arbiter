import {
  copyText,
  setMetricCount,
  setFeedText,
  setText,
} from "./dom.js";

export function renderSubagentPayload(prefix, payload) {
  const source = payload?.source || "unknown";
  const active = payload?.active_subagents || [];
  const eventCount = payload?.observed_event_count || 0;
  setText(`${prefix}-source`, String(source));
  setText(`${prefix}-count`, String(active.length));
  setText(`${prefix}-event-count`, String(eventCount));
  setFeedText(
    `${prefix}-detail`,
    active.length
      ? active.map((row) => `${row.name} · ${row.state || "active"} (${row.event_count || 0})`).join("\n")
      : "No active subagents reported.",
  );
}

export function renderAgentRuntimePayload(payload) {
  const runtime = payload?.stack_runtime || {};
  const local = runtime?.local_supervision || {};
  const vscode = local?.vscode || {};
  const advisor = local?.advisor || {};
  const activeTasks = local?.active_tasks || [];
  const workspaceHints = vscode?.workspace_hints || [];
  const qwenModels = advisor?.qwen_models || [];
  const skillCount = Number(payload?.skill_count);
  if (Number.isFinite(skillCount) && skillCount >= 0) {
    setMetricCount("skills-card", "skill-count", skillCount, skillCount > 0 ? "ok" : "warn");
  }
  setText("runtime-vscode-count", String(vscode.window_count || 0));
  setText("runtime-task-count", String(activeTasks.length || 0));
  setText("runtime-qwen-count", String(qwenModels.length || 0));
  setText("game-vscode-count", String(vscode.window_count || 0));
  setText("game-active-task-count", String(activeTasks.length || 0));
  setText("game-qwen-count", String(qwenModels.length || 0));
  setFeedText(
    "runtime-local-detail",
    [
      `VS Code windows: ${vscode.window_count || 0}`,
      `Workspace hints: ${workspaceHints.length ? workspaceHints.join(", ") : "none"}`,
      `Active tasks: ${activeTasks.length ? activeTasks.join("; ") : "none"}`,
    ].join("\n"),
  );
  setFeedText("runtime-supervisor-note", advisor.note || payload?.advisor_note || "Local advisor model selection is required.");
  setFeedText(
    "skill-game-runtime",
    [
      `Selected advisor model: ${advisor.selected_model || "selection required"}`,
      `Advisor route: ${advisor.base_url || "not reported"} (${advisor.status || "unknown"})`,
      `Visible model inventory: ${qwenModels.length ? qwenModels.join(", ") : "none"}`,
      `Active tasks: ${activeTasks.length ? activeTasks.join("; ") : "none"}`,
      `Supervisor note: ${advisor.note || payload?.advisor_note || "none"}`,
    ].join("\n"),
  );
}

export function renderCoreAppEvidence(payload) {
  const identity = payload?.identity || {};
  const provenance = payload?.provenance || {};
  const qwen = provenance?.lmstudio_qwen_handoff || {};
  const selection = provenance?.current_operator_selection || {};
  const mx3Live = provenance?.mx3_live_status || {};
  const mx3Receipt = mx3Live?.last_verified_useful_work || {};
  const tokenlane = provenance?.mx3_tokenlane_hardware_pass || {};
  const multi = payload?.capabilities?.mx3_multiple_input_pass || {};
  const verification = multi?.verification || {};
  const sources = payload?.source_observations || {};
  const panel = document.getElementById("core-app-evidence");
  if (panel) {
    panel.dataset.state = payload?.ok ? "observed" : "degraded";
  }
  setText("core-evidence-identity", identity.application || identity.surface_id || "unknown");
  setText(
    "core-evidence-qwen",
    qwen.selected_model ? `${qwen.selected_model} · ${qwen.status || "observed"}` : "not observed",
  );
  setText(
    "core-evidence-mx3-multi",
    multi.status === "source_validated_capability"
      ? `${verification.passed_test_count || 0} tests passed`
      : "not validated",
  );
  setFeedText(
    "core-evidence-provenance",
    [
      `Surface: ${identity.surface_id || "unknown"} · ${identity.process_name || "unknown"}`,
      `Qwen handoff: ${qwen.run_id || "none"} · ${qwen.provider || "unknown"} · ${qwen.updated_at || "time unavailable"}`,
      `Current operator selection: ${selection.model_id || "selection required"} · ${selection.selection_authority || "unknown"}`,
      `Qwen is current selection: ${selection.matches_recorded_qwen_handoff ? "yes" : "no"}`,
      `MX3 tokenlane: ${tokenlane.receipt_id || "none"} · ${tokenlane.execution || "unknown"} · fallback ${tokenlane.fallback_used ? "yes" : "no"}`,
      `MX3 live last work: ${mx3Receipt.receipt_id || "none"} · ${mx3Receipt.observed_at || "time unavailable"}`,
      `MX3 multiple-input: ${multi.contract || "contract unavailable"}`,
    ].join("\n"),
  );
  const sourceLines = Object.entries(sources).map(([name, row]) => (
    `${name}: ${row?.ok ? "observed" : `degraded (${row?.failure_class || "unavailable"})`}`
  ));
  setFeedText(
    "core-evidence-sources",
    sourceLines.length ? sourceLines.join("\n") : "No evidence sources reported.",
  );
}

export function renderCoreAppEvidenceError(error) {
  const message = error?.message || String(error);
  const panel = document.getElementById("core-app-evidence");
  if (panel) {
    panel.dataset.state = "degraded";
  }
  setText("core-evidence-identity", "unavailable");
  setText("core-evidence-qwen", "unavailable");
  setText("core-evidence-mx3-multi", "unavailable");
  setText("core-evidence-checkpoint", "not published");
  setFeedText("core-evidence-provenance", `Core app evidence refresh failed.\n${message}`);
  setFeedText("core-evidence-sources", "Evidence sources are unavailable until refresh succeeds.");
}

export function renderCoreCheckpointResult(payload) {
  if (payload?.ok) {
    setText("core-evidence-checkpoint", `published · ${payload.published_at || "now"}`);
    return;
  }
  setText("core-evidence-checkpoint", payload?.status || "not published");
}

export function renderSupportChannels(channels) {
  const root = document.getElementById("support-links");
  root.innerHTML = "";
  (channels || []).forEach((item) => {
    const row = document.createElement("div");
    row.className = "support-item";

    const label = document.createElement("strong");
    label.textContent = item.label || "Link";

    const value = document.createElement("code");
    value.textContent = item.value || "";

    const action = document.createElement("button");
    action.className = "copy-btn ghost";
    action.type = "button";
    action.textContent = "Copy";
    action.addEventListener("click", () => {
      copyText(item.value || "").catch(() => null);
    });

    row.appendChild(label);
    row.appendChild(value);
    row.appendChild(action);
    root.appendChild(row);
  });
}

export function renderSkillGameError(error) {
  const message = error?.message || String(error);
  setText("game-level", "error");
  setText("game-xp", "error");
  setText("game-streak", "error");
  setText("game-target-count", "error");
  setText("game-original-count", "error");
  setText("game-quest-count", "error");
  setText("game-quest-completed", "error");
  setText("game-quest-chain-count", "error");
  setText("game-quest-top-skill", "error");
  setFeedText("skill-game-feed", `Skill Game refresh failed.\n${message}`);
  setFeedText("skill-game-targets", "Skill Game targets unavailable until refresh succeeds.");
  setFeedText("skill-game-levels", "Original skill levels unavailable until refresh succeeds.");
  setFeedText("skill-game-quest-top-skills", "Quest skill pressure is unavailable until refresh succeeds.");
  setFeedText("skill-game-quest-chains", "Quest chain data is unavailable until refresh succeeds.");
  setText("game-vscode-count", "error");
  setText("game-active-task-count", "error");
  setText("game-qwen-count", "error");
  setFeedText("skill-game-runtime", "Live local supervision unavailable.");
}

export function renderCollaborationError(error) {
  const message = error?.message || String(error);
  setText("collaboration-count", "error");
  setText("collaboration-stable-count", "error");
  setText("collaboration-target-count", "error");
  setText("collaboration-trust-status", "error");
  setText("collaboration-mx3-mode", "error");
  setText("collaboration-mx3-feeder", "error");
  setText("collaboration-mx3-seq", "error");
  setText("collaboration-subagents-source", "error");
  setText("collaboration-subagents-count", "error");
  setText("collaboration-subagents-event-count", "error");
  setFeedText("collaboration-subagents-detail", `Collaboration subagent refresh failed.\n${message}`);
  setFeedText("collaboration-feed", `Collaboration refresh failed.\n${message}`);
  setFeedText("collaboration-targets", "Collaboration-derived skill work is unavailable until refresh succeeds.");
}
