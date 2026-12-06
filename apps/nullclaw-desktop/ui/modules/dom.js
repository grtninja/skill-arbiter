import { flowStages, toneClasses } from "./app_state.js";

export function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function createPill(label, variant = "neutral", kind = "status-pill") {
  return `<span class="${kind} ${escapeHtml(variant)}">${escapeHtml(label)}</span>`;
}

export function normalizeTone(value) {
  const raw = String(value || "").toLowerCase();
  if (["ok", "pass", "ready", "enabled", "on", "trusted", "keep", "observe"].includes(raw)
    || raw.includes("trusted")) {
    return "ok";
  }
  if (["accepted", "accepted_review", "official_accepted", "owned_accepted", "manual_accepted"].includes(raw)
    || raw.includes("accepted")) {
    return "neutral";
  }
  if (["critical", "fail", "blocked", "hostile", "deny", "disabled", "off"].includes(raw)
    || raw.includes("critical")
    || raw.includes("blocked")
    || raw.includes("hostile")
    || raw.includes("fail")) {
    return "bad";
  }
  if (["high", "warn", "warning", "pending", "review", "manual_review", "manual review", "starting", "monitor"].includes(raw)
    || raw.includes("high")
    || raw.includes("review")
    || raw.includes("pending")
    || raw.includes("warn")
    || raw.includes("watch")
    || raw.includes("monitor")) {
    return "warn";
  }
  return "neutral";
}

export function setFlow(stage) {
  flowStages.forEach((id) => {
    const el = document.getElementById(`flow-${id}`);
    if (el) {
      const active = flowStages.indexOf(id) <= flowStages.indexOf(stage);
      el.classList.toggle("active", active);
    }
  });
}

const NAV_TONES = new Set(["good", "warn", "bad"]);

function navUpdatedLabel(updatedAt = new Date()) {
  return `Updated ${new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
  }).format(updatedAt)}`;
}

export function setNavStatus({ state = "Live status rail", tone = "warn", updatedAt = new Date() } = {}) {
  const normalizedTone = NAV_TONES.has(String(tone)) ? String(tone) : "warn";
  const led = document.getElementById("mx3-nav-led");
  if (led) {
    led.dataset.tone = normalizedTone;
  }
  const stateNode = document.getElementById("mx3-nav-state");
  if (stateNode) {
    stateNode.textContent = String(state);
  }
  const updatedNode = document.getElementById("mx3-nav-updated");
  if (updatedNode) {
    updatedNode.textContent = navUpdatedLabel(updatedAt);
  }
}

export function setNavStatusFromHealth(payload, { error = false, updatedAt = new Date() } = {}) {
  if (error || !payload || typeof payload !== "object") {
    setNavStatus({ state: "Unavailable", tone: "bad", updatedAt });
    return;
  }

  const advisorStatus = String(payload.advisor_status || "").trim().toLowerCase();
  const agentStatus = String(payload.status || "").trim().toLowerCase();
  const stackStatus = String(
    payload.stack_runtime?.health?.status || payload.stack_runtime?.status || "",
  ).trim().toLowerCase();

  if (["selection_required", "model_selection_required"].includes(advisorStatus)) {
    setNavStatus({ state: "Advisor model selection required", tone: "warn", updatedAt });
    return;
  }
  if (advisorStatus === "offline") {
    setNavStatus({ state: "Advisor offline; deterministic mode active", tone: "warn", updatedAt });
    return;
  }
  if (
    ["offline", "unavailable", "error", "failed"].includes(advisorStatus) ||
    ["offline", "unavailable", "error", "failed"].includes(stackStatus) ||
    ["offline", "unavailable", "error", "failed"].includes(agentStatus)
  ) {
    setNavStatus({ state: "Unavailable", tone: "bad", updatedAt });
    return;
  }

  const reported = payload.advisor_status || payload.status || payload.stack_runtime?.health?.status;
  setNavStatus({
    state: reported ? `Live status: ${String(reported)}` : "Live payload received; readiness unverified",
    tone: "warn",
    updatedAt,
  });
}

export function setBanner(text, options = {}) {
  const normalizedOptions = options && typeof options === "object" ? options : {};
  const el = document.getElementById("status-banner");
  if (el) {
    el.textContent = text;
    el.setAttribute("aria-busy", "false");
  }
  const updated = document.getElementById("status-updated");
  if (updated) {
    updated.textContent = navUpdatedLabel();
  }
  if (
    Object.prototype.hasOwnProperty.call(normalizedOptions, "healthPayload") ||
    normalizedOptions.healthError
  ) {
    setNavStatusFromHealth(
      normalizedOptions.healthPayload,
      { error: Boolean(normalizedOptions.healthError) },
    );
  }
}

export function setText(id, value) {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = value;
  }
}

export function setHtml(id, value) {
  const el = document.getElementById(id);
  if (el) {
    el.innerHTML = value;
  }
}

export function setFeedText(id, value) {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = value;
  }
}

export function setCardTone(cardId, tone) {
  const el = document.getElementById(cardId);
  if (!el) {
    return;
  }
  toneClasses.forEach((name) => el.classList.remove(name));
  el.classList.add(`tone-${tone}`);
}

export function setMetricStatus(cardId, valueId, value) {
  const tone = normalizeTone(value);
  setCardTone(cardId, tone);
  setHtml(valueId, createPill(value, tone));
}

export function setMetricCount(cardId, valueId, count, tone = "neutral") {
  setCardTone(cardId, tone);
  setText(valueId, String(count));
}

export function renderTableRows(targetId, rows, cellRenderers, options = {}) {
  const root = document.getElementById(targetId);
  if (!root) {
    return;
  }
  const subjectKey = options.subjectKey || "";
  const onSubjectSelected = options.onSubjectSelected || null;
  root.innerHTML = "";
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    const subject = subjectKey ? String(row[subjectKey] || "") : "";
    if (subject && typeof onSubjectSelected === "function") {
      tr.dataset.subject = subject;
      tr.tabIndex = 0;
      tr.setAttribute("role", "button");
      tr.setAttribute("aria-label", `Select ${subject}`);
      const select = () => onSubjectSelected(subject);
      tr.addEventListener("click", () => {
        select();
      });
      tr.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          select();
        }
      });
    }
    cellRenderers.forEach((renderCell) => {
      const td = document.createElement("td");
      td.innerHTML = renderCell(row);
      tr.appendChild(td);
    });
    root.appendChild(tr);
  });
}

export function renderEmptyRow(targetId, colspan, message, tone = "neutral") {
  const root = document.getElementById(targetId);
  root.innerHTML = "";
  const tr = document.createElement("tr");
  tr.innerHTML = `<td colspan="${colspan}">${createPill(message, tone)}</td>`;
  root.appendChild(tr);
}

export async function copyText(value) {
  if (!value) {
    return;
  }
  if (navigator.clipboard && navigator.clipboard.writeText) {
    await navigator.clipboard.writeText(value);
    setBanner(`Copied: ${value}`);
    return;
  }
  const area = document.createElement("textarea");
  area.value = value;
  area.style.position = "fixed";
  area.style.left = "-1000px";
  document.body.appendChild(area);
  area.select();
  document.execCommand("copy");
  document.body.removeChild(area);
  setBanner(`Copied: ${value}`);
}
