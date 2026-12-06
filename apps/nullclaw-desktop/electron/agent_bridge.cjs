const { pathToFileURL } = require('node:url');

function trustedRendererUrl(uiIndex) {
  return pathToFileURL(uiIndex).toString();
}

function isTrustedRendererUrl(senderUrl, uiIndex) {
  const url = String(senderUrl || '');
  return url === trustedRendererUrl(uiIndex);
}

function isTrustedMainFrame(senderFrame, sender, uiIndex) {
  return Boolean(
    senderFrame &&
      sender &&
      sender.mainFrame &&
      senderFrame === sender.mainFrame &&
      isTrustedRendererUrl(senderFrame.url, uiIndex),
  );
}

function normalizeAgentRequest(apiPath, method = 'GET') {
  const normalizedPath = String(apiPath || '').trim();
  const normalizedMethod = String(method || 'GET').trim().toUpperCase();
  if (!normalizedPath.startsWith('/v1/')) {
    throw new Error('unsupported agent path');
  }
  if (!['GET', 'POST'].includes(normalizedMethod)) {
    throw new Error('unsupported agent method');
  }
  return { path: normalizedPath, method: normalizedMethod };
}

function agentRequestHeaders({ method, token, payload }) {
  return {
    Accept: 'application/json',
    ...(payload ? { 'Content-Type': 'application/json', 'Content-Length': String(payload.length) } : {}),
    ...(method === 'POST' ? { Authorization: `Bearer ${token}` } : {}),
  };
}

module.exports = {
  agentRequestHeaders,
  isTrustedRendererUrl,
  isTrustedMainFrame,
  normalizeAgentRequest,
  trustedRendererUrl,
};
