'use strict';

function backendStatusPayload(state, childPid = null) {
  return {
    ...state,
    actions: state.status === 'ready' ? 'enabled' : 'disabled-fail-closed',
    child_pid: childPid,
  };
}

function transitionBackendStatus(previous, next, options = {}) {
  const now = typeof options.now === 'function' ? options.now : () => new Date().toISOString();
  const state = {
    ...previous,
    ...next,
    last_transition_at: now(),
  };
  const payload = backendStatusPayload(state, options.childPid ?? null);
  if (typeof options.publish === 'function') {
    options.publish(payload);
  }
  return { state, payload };
}

module.exports = { backendStatusPayload, transitionBackendStatus };
