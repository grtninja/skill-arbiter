import { escapeHtml, setFeedText, setText } from "./dom.js";

function packState(row) {
  const status = String(row?.status || "unknown").toLowerCase();
  if (status === "candidate") return "candidate";
  if (status === "invalid" || status === "blocked") return "blocked";
  return "supporting";
}

export function renderCapabilityPacks(payload) {
  const rows = Array.isArray(payload?.packs) ? payload.packs : [];
  const invalid = rows.filter((row) => row?.status === "invalid").length;
  setText("capability-pack-count", String(rows.length));
  setText("capability-pack-state", invalid ? `${invalid} invalid` : rows.length ? "Templates loaded" : "No templates");
  setFeedText("capability-pack-feed", rows.length
    ? rows.map((row) => {
      const state = packState(row);
      const id = escapeHtml(row?.id || row?.path || "unknown");
      const role = escapeHtml(row?.roleRef || "role not reported");
      const version = escapeHtml(row?.version || "unversioned");
      return `${state.toUpperCase()} | ${id} | ${version} | ${role}`;
    }).join("\n")
    : "No public-safe capability-pack templates reported.");
  const surface = document.getElementById("capability-packs");
  if (surface) {
    surface.dataset.state = invalid ? "action_required" : rows.length ? "supporting" : "unknown";
  }
  return payload;
}

export function renderCapabilityPackError(error) {
  const message = error?.message || String(error);
  setText("capability-pack-state", "Unavailable");
  setFeedText("capability-pack-feed", `Capability-pack catalog unavailable: ${message}`);
  const surface = document.getElementById("capability-packs");
  if (surface) surface.dataset.state = "unavailable";
}
