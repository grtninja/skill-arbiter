const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

function boundedString(value, limit = 240) {
  return String(value || '').trim().slice(0, limit);
}

function sanitizeCoreEvidenceCheckpoint(payload) {
  const identity = payload?.identity || {};
  const qwen = payload?.lmstudio_qwen_handoff || {};
  const multi = payload?.mx3_multiple_input_pass || {};
  const mx3Work = payload?.mx3_last_verified_work || {};
  return {
    schema: boundedString(payload?.schema, 120),
    status: boundedString(payload?.status, 40),
    observed_at: boundedString(payload?.observed_at, 80),
    identity: {
      surface_id: boundedString(identity.surface_id, 120),
      application: boundedString(identity.application, 160),
    },
    lmstudio_qwen_handoff: {
      run_id: boundedString(qwen.run_id, 100),
      selected_model: boundedString(qwen.selected_model, 180),
      provider: boundedString(qwen.provider, 80),
      status: boundedString(qwen.status, 40),
      updated_at: boundedString(qwen.updated_at, 80),
    },
    mx3_multiple_input_pass: {
      status: boundedString(multi.status, 80),
      passed_test_count: Math.max(0, Number.parseInt(multi.passed_test_count || 0, 10) || 0),
    },
    mx3_last_verified_work: {
      receipt_id: boundedString(mx3Work.receipt_id, 120),
      observed_at: boundedString(mx3Work.observed_at, 80),
    },
  };
}

function atomicWriteJson(targetPath, payload) {
  const root = path.dirname(targetPath);
  fs.mkdirSync(root, { recursive: true, mode: 0o700 });
  const temporaryPath = `${targetPath}.tmp-${process.pid}-${crypto.randomBytes(6).toString('hex')}`;
  try {
    fs.writeFileSync(temporaryPath, `${JSON.stringify(payload, null, 2)}\n`, {
      encoding: 'utf8',
      mode: 0o600,
      flag: 'wx',
    });
    fs.renameSync(temporaryPath, targetPath);
  } finally {
    try {
      fs.rmSync(temporaryPath, { force: true });
    } catch {
      // Best-effort cleanup of an unpublished temporary checkpoint.
    }
  }
}

module.exports = {
  atomicWriteJson,
  boundedString,
  sanitizeCoreEvidenceCheckpoint,
};
