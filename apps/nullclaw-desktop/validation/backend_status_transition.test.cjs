'use strict';

const assert = require('node:assert/strict');
const {
  backendStatusPayload,
  transitionBackendStatus,
} = require('../electron/backend_status.cjs');

const received = [];
let state = {
  status: 'starting',
  reason: 'initializing',
  retry_count: 0,
};

assert.equal(backendStatusPayload(state).actions, 'disabled-fail-closed');

const transition = transitionBackendStatus(
  state,
  { status: 'ready', reason: 'backend-ready', last_error: null },
  {
    childPid: 321,
    now: () => '2026-08-22T00:00:00.000Z',
    publish: (payload) => received.push(payload),
  },
);
state = transition.state;

assert.equal(state.status, 'ready');
assert.equal(received.length, 1, 'subscribed status callback must fire exactly once');
assert.equal(received[0].status, 'ready');
assert.equal(received[0].actions, 'enabled');
assert.equal(received[0].child_pid, 321);
assert.equal(received[0].last_transition_at, '2026-08-22T00:00:00.000Z');

console.log('BACKEND_STATUS_TRANSITION_OK');
