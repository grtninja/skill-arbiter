const electronModule = require('electron');
const { spawn } = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { pathToFileURL } = require('node:url');
const {
  agentRequestHeaders,
  isTrustedRendererUrl,
  isTrustedMainFrame,
  normalizeAgentRequest,
} = require('./agent_bridge.cjs');
const {
  atomicWriteJson,
  boundedString,
  sanitizeCoreEvidenceCheckpoint,
} = require('./core_checkpoint.cjs');
const {
  backendStatusPayload: buildBackendStatusPayload,
  transitionBackendStatus,
} = require('./backend_status.cjs');
const ROOT = path.resolve(__dirname, '..', '..', '..');

let app;
let BrowserWindow;
let ipcMain;

if (typeof electronModule === 'string') {
  if (process.env.SKILL_ARBITER_ELECTRON_BOOTSTRAPPED) {
    throw new Error('Electron main process unavailable after bootstrap.');
  }
  const env = { ...process.env, SKILL_ARBITER_ELECTRON_BOOTSTRAPPED: '1' };
  delete env.ELECTRON_RUN_AS_NODE;
  const spawnBinary =
    /SkillArbiterSecurityConsole\.exe$/i.test(String(process.execPath || ''))
      ? process.execPath
      : electronModule;
  const child = spawn(spawnBinary, process.argv.slice(1), {
    stdio: 'ignore',
    env,
    detached: true,
    windowsHide: true,
  });
  child.unref();
  process.exit(0);
  return;
}

({ app, BrowserWindow, ipcMain } = electronModule);

const APP_TITLE = 'Skill Arbiter · Local Operator Console';
const APP_ID = 'grtninja.SkillArbiterLocalOperatorConsole';
const AGENT_HOST = process.env.SKILL_ARBITER_AGENT_HOST || '127.0.0.1';
const AGENT_PORT = Number.parseInt(process.env.SKILL_ARBITER_AGENT_PORT || '17665', 10);
const UI_INDEX = path.resolve(__dirname, '..', 'ui', 'index.html');
const ICON_PATH = path.resolve(__dirname, '..', 'assets', 'skill_arbiter_ntm_v4.ico');
const ELECTRON_LOG = path.join(os.tmpdir(), 'skill-arbiter-electron.log');
const AGENT_SCRIPT = path.resolve(ROOT, 'scripts', 'nullclaw_agent.py');
const PRELOAD_SCRIPT = path.resolve(__dirname, 'preload.cjs');
const BACKEND_STDOUT_LOG = path.join(os.tmpdir(), 'skill-arbiter-backend.stdout.log');
const BACKEND_STDERR_LOG = path.join(os.tmpdir(), 'skill-arbiter-backend.stderr.log');
const BACKEND_WATCHDOG_MS = Number.parseInt(process.env.SKILL_ARBITER_BACKEND_WATCHDOG_MS || '10000', 10);
const BACKEND_RESTART_BACKOFF_MS = Number.parseInt(process.env.SKILL_ARBITER_BACKEND_RESTART_BACKOFF_MS || '30000', 10);
const CORE_CHECKPOINT_SCHEMA = 'skill-arbiter-console-checkpoint/v1';

let mainWindow = null;
let revealTimer = null;
let ownedBackend = null;
let backendWatchdog = null;
let backendWatchdogBusy = false;
let backendRestartAfterMs = 0;

const BACKEND_RETRY_DELAYS_MS = Object.freeze([750, 1500, 3000]);
let backendRuntimeState = {
  status: 'starting',
  reason: 'initializing',
  attempt: 0,
  retry_count: 0,
  max_retries: BACKEND_RETRY_DELAYS_MS.length,
  next_retry_at: null,
  last_error: null,
};
let backendRetryTimer = null;
let backendRetryBusy = false;

function readConsoleCheckpoint() {
  try {
    const checkpoint = JSON.parse(fs.readFileSync(coreCheckpointPath(), 'utf8'));
    return checkpoint && checkpoint.schema === CORE_CHECKPOINT_SCHEMA ? checkpoint : null;
  } catch {
    return null;
  }
}

function checkpointWindowBounds(checkpoint) {
  const bounds = checkpoint?.window?.bounds;
  if (!bounds || !Number.isFinite(bounds.x) || !Number.isFinite(bounds.y) || !Number.isFinite(bounds.width) || !Number.isFinite(bounds.height)) {
    return null;
  }
  return {
    x: Math.round(bounds.x), y: Math.round(bounds.y),
    width: Math.max(1120, Math.round(bounds.width)), height: Math.max(760, Math.round(bounds.height)),
  };
}

function restoreOrRevealConsole() {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  if (mainWindow.isMinimized()) mainWindow.restore();
  if (!mainWindow.isVisible()) mainWindow.show();
  mainWindow.focus();
  publishConsoleCheckpoint('reused-visible-console');
}

function backendStatusPayload() {
  return buildBackendStatusPayload(backendRuntimeState, ownedBackend?.pid ?? null);
}

function renderBackendStatus() {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  const payload = JSON.stringify(backendStatusPayload());
  const titleSuffix =
    backendRuntimeState.status === 'ready'
      ? ''
      : backendRuntimeState.status === 'retrying'
        ? ' · Backend retrying'
        : backendRuntimeState.status === 'degraded'
          ? ' · Backend degraded'
          : ' · Backend starting';
  mainWindow.setTitle(APP_TITLE + titleSuffix);
  const script = "(() => { const state = " + payload + "; const label = state.status === 'ready' ? 'READY' : state.status === 'retrying' ? 'RETRYING' : state.status === 'degraded' ? 'DEGRADED' : 'STARTING'; const detail = state.last_error ? state.reason + ': ' + state.last_error : (state.reason || 'backend state'); const banner = document.getElementById('status-banner'); if (banner) { banner.textContent = state.status === 'ready' ? 'Backend reachable. Agent attachment and fresh inventory are still required; mutation actions stay disabled until both gates pass.' : 'Backend ' + label.toLowerCase() + ': ' + detail + '. Actions stay disabled until the backend is ready.'; banner.dataset.backendState = state.status; banner.setAttribute('aria-busy', state.status === 'retrying' ? 'true' : 'false'); } const backend = document.getElementById('backend-status'); const backendDetail = document.getElementById('backend-detail'); const agent = document.getElementById('agent-status'); const nav = document.getElementById('mx3-nav-state'); if (backend) { backend.textContent = label; backend.dataset.state = state.status; } if (backendDetail) backendDetail.textContent = detail; if (agent) agent.textContent = state.status === 'ready' ? 'ready' : state.status + ' (actions disabled)'; if (nav) nav.textContent = state.status === 'ready' ? 'Live backend' : 'Backend ' + label.toLowerCase(); })();";
  void mainWindow.webContents.executeJavaScript(script, true).catch((error) => {
    appendElectronLog('backend status render deferred: ' + (error?.message || String(error)));
  });
}

function publishBackendStatus(next) {
  const transition = transitionBackendStatus(backendRuntimeState, next, {
    childPid: ownedBackend?.pid ?? null,
    publish: (payload) => {
      if (mainWindow && !mainWindow.isDestroyed() && !mainWindow.webContents.isDestroyed()) {
        mainWindow.webContents.send('skill-arbiter-backend-status', payload);
      }
    },
  });
  backendRuntimeState = transition.state;
  appendElectronLog(
    'backend-state status=' +
      backendRuntimeState.status +
      ' reason=' +
      backendRuntimeState.reason +
      ' retry_count=' +
      backendRuntimeState.retry_count,
  );
  renderBackendStatus();
}

function assertBackendActionReady(method) {
  if (String(method || 'GET').toUpperCase() === 'GET' || backendRuntimeState.status === 'ready') return;
  const error = new Error('backend-degraded-actions-disabled');
  error.code = 'BACKEND_DEGRADED';
  error.statusCode = 503;
  error.backend = backendStatusPayload();
  throw error;
}

function scheduleBackendRetry(reason) {
  if (backendRetryTimer || backendRetryBusy) return;
  const index = backendRuntimeState.retry_count;
  if (index >= BACKEND_RETRY_DELAYS_MS.length) {
    publishBackendStatus({ status: 'degraded', reason: 'retry_exhausted', next_retry_at: null });
    return;
  }
  const delay = BACKEND_RETRY_DELAYS_MS[index];
  publishBackendStatus({
    status: 'retrying',
    reason,
    retry_count: index + 1,
    next_retry_at: new Date(Date.now() + delay).toISOString(),
  });
  backendRetryTimer = setTimeout(async () => {
    backendRetryTimer = null;
    backendRetryBusy = true;
    try {
      await ensureBackend();
      publishBackendStatus({
        status: 'ready',
        reason: 'backend-ready',
        attempt: backendRuntimeState.attempt + 1,
        retry_count: 0,
        next_retry_at: null,
        last_error: null,
      });
      startBackendWatchdog();
    } catch (error) {
      publishBackendStatus({
        status: 'degraded',
        reason: 'spawn_unknown',
        attempt: backendRuntimeState.attempt + 1,
        last_error: error?.message || String(error),
      });
      backendRetryBusy = false;
      scheduleBackendRetry('spawn_unknown');
    } finally {
      backendRetryBusy = false;
    }
  }, delay);
  backendRetryTimer.unref?.();
}

function tokenStateRoot() {
  if (process.env.LOCALAPPDATA) {
    return path.join(process.env.LOCALAPPDATA, 'SkillArbiterNullClaw');
  }
  return path.join(os.homedir(), 'AppData', 'Local', 'SkillArbiterNullClaw');
}

function coreCheckpointPath() {
  return path.join(tokenStateRoot(), 'security-console-checkpoint.json');
}

function publishConsoleCheckpoint(reason, coreEvidence = null) {
  if (!mainWindow || mainWindow.isDestroyed()) {
    return { ok: false, status: 'window_unavailable' };
  }
  const publishedAt = new Date().toISOString();
  const checkpoint = {
    schema: CORE_CHECKPOINT_SCHEMA,
    published_at: publishedAt,
    reason: boundedString(reason, 80),
    identity: {
      surface_id: 'skill_arbiter_security_console',
      application: APP_TITLE,
      process_name: 'SkillArbiterSecurityConsole.exe',
      app_user_model_id: APP_ID,
    },
    process: {
      pid: process.pid,
      backend_host: AGENT_HOST,
      backend_port: AGENT_PORT,
    },
    backend: backendStatusPayload(),
    window: {
      visible: mainWindow.isVisible(),
      minimized: mainWindow.isMinimized(),
      maximized: mainWindow.isMaximized(),
      bounds: mainWindow.getBounds(),
    },
    core_evidence: coreEvidence ? sanitizeCoreEvidenceCheckpoint(coreEvidence) : null,
  };
  try {
    atomicWriteJson(coreCheckpointPath(), checkpoint);
    appendElectronLog(`core checkpoint published reason=${checkpoint.reason}`);
    return {
      ok: true,
      status: 'published',
      schema: CORE_CHECKPOINT_SCHEMA,
      published_at: publishedAt,
    };
  } catch (error) {
    appendElectronLog(`core checkpoint publish failed: ${error?.message || String(error)}`);
    return { ok: false, status: 'write_failed' };
  }
}

function randomUrlToken() {
  return crypto.randomBytes(32).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

function ensureAgentToken() {
  const envToken = String(process.env.SKILL_ARBITER_AGENT_TOKEN || '').trim();
  if (envToken) {
    return envToken;
  }
  const root = tokenStateRoot();
  const tokenPath = path.join(root, 'agent-token');
  fs.mkdirSync(root, { recursive: true });
  try {
    const existing = String(fs.readFileSync(tokenPath, 'utf8') || '').trim();
    if (existing) {
      return existing;
    }
  } catch {
    // Create a fresh per-user token below.
  }
  const token = randomUrlToken();
  fs.writeFileSync(tokenPath, `${token}\n`, { encoding: 'utf8', mode: 0o600 });
  return token;
}

const AGENT_TOKEN = ensureAgentToken();

function appendElectronLog(message) {
  const line = `[${new Date().toISOString()}] ${message}\n`;
  fs.appendFileSync(ELECTRON_LOG, line, 'utf8');
}

function healthUrl() {
  return `http://${AGENT_HOST}:${AGENT_PORT}/v1/ready`;
}

function requestJson(url, timeoutMs = 1500) {
  return new Promise((resolve, reject) => {
    const req = http.get(url, { timeout: timeoutMs }, (response) => {
      const chunks = [];
      response.on('data', (chunk) => chunks.push(chunk));
      response.on('end', () => {
        const body = Buffer.concat(chunks).toString('utf8');
        if (response.statusCode !== 200) {
          reject(new Error(`status ${response.statusCode}`));
          return;
        }
        try {
          resolve(JSON.parse(body));
        } catch (error) {
          reject(error);
        }
      });
    });
    req.on('timeout', () => req.destroy(new Error('timeout')));
    req.on('error', reject);
  });
}

function requestAgentJson(apiPath, method = 'GET', body = null, timeoutMs = 15000) {
  let normalized;
  try {
    normalized = normalizeAgentRequest(apiPath, method);
  } catch (error) {
    return Promise.reject(error);
  }
  return new Promise((resolve, reject) => {
    const payload = body === null || body === undefined ? null : Buffer.from(JSON.stringify(body), 'utf8');
    const req = http.request(
      {
        host: AGENT_HOST,
        port: AGENT_PORT,
        path: normalized.path,
        method: normalized.method,
        timeout: timeoutMs,
        headers: agentRequestHeaders({ method: normalized.method, token: AGENT_TOKEN, payload }),
      },
      (response) => {
        const chunks = [];
        response.on('data', (chunk) => chunks.push(chunk));
        response.on('end', () => {
          const text = Buffer.concat(chunks).toString('utf8');
          let parsed = {};
          try {
            parsed = text ? JSON.parse(text) : {};
          } catch (error) {
            reject(error);
            return;
          }
          if ((response.statusCode || 0) < 200 || (response.statusCode || 0) >= 300) {
            reject(new Error(parsed.error || `status ${response.statusCode}`));
            return;
          }
          resolve(parsed);
        });
      },
    );
    req.on('timeout', () => req.destroy(new Error('timeout')));
    req.on('error', reject);
    if (payload) {
      req.write(payload);
    }
    req.end();
  });
}

function assertTrustedIpcSender(event) {
  const senderUrl = String(event.senderFrame?.url || '');
  if (
    !isTrustedRendererUrl(senderUrl, UI_INDEX) ||
    !isTrustedMainFrame(event.senderFrame, event.sender, UI_INDEX)
  ) {
    throw new Error('untrusted renderer');
  }
}

function registerIpcHandlers() {
  ipcMain.handle('skill-arbiter-backend-status-read', async (event) => {
    assertTrustedIpcSender(event);
    return backendStatusPayload();
  });
  ipcMain.handle('skill-arbiter-api', async (event, request) => {
    assertTrustedIpcSender(event);
    assertBackendActionReady(request?.method);
    return requestAgentJson(request?.path, request?.method, request?.body);
  });
  ipcMain.handle('skill-arbiter-core-checkpoint', async (event, payload) => {
    assertTrustedIpcSender(event);
    return publishConsoleCheckpoint('core-evidence-refresh', payload);
  });
}

async function isBackendHealthy() {
  try {
    await requestJson(healthUrl(), 1500);
    return true;
  } catch {
    return false;
  }
}

async function waitForBackend(timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (await isBackendHealthy()) {
      return true;
    }
    await new Promise((resolve) => setTimeout(resolve, 400));
  }
  return false;
}

function stopOwnedBackend(reason, timeoutMs = 3000) {
  const child = ownedBackend;
  if (!child) {
    return Promise.resolve();
  }

  appendElectronLog(`stopping owned backend before restart: ${reason}`);
  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) {
        return;
      }
      settled = true;
      clearTimeout(timer);
      if (ownedBackend === child) {
        ownedBackend = null;
      }
      resolve();
    };
    const timer = setTimeout(() => {
      try {
        child.kill('SIGKILL');
      } catch {
        // best effort
      }
      finish();
    }, timeoutMs);
    timer.unref?.();
    child.once('exit', finish);
    try {
      child.kill();
    } catch {
      finish();
    }
  });
}

async function ensureBackend() {
  if (await isBackendHealthy()) {
    return;
  }
  await stopOwnedBackend('health probe failed');
  const pythonwPath = resolvePythonwPath();
  if (!pythonwPath || !fs.existsSync(pythonwPath)) {
    throw new Error(`Pinned Skill Arbiter backend runtime missing: ${pythonwPath || 'unset'}`);
  }
  if (!fs.existsSync(AGENT_SCRIPT)) {
    throw new Error(`Skill Arbiter backend entrypoint missing: ${AGENT_SCRIPT}`);
  }
  appendElectronLog(`starting pinned backend runtime ${pythonwPath}`);
  const childEnv = { ...process.env };
  for (const key of ['PYTHONHOME', 'PYTHONPATH', 'PYTHONEXECUTABLE', 'VIRTUAL_ENV', 'UV_PYTHON']) {
    delete childEnv[key];
  }
  childEnv.SKILL_ARBITER_AGENT_TOKEN = AGENT_TOKEN;
  let stdoutFd = null;
  let stderrFd = null;
  try {
    stdoutFd = fs.openSync(BACKEND_STDOUT_LOG, 'a');
    stderrFd = fs.openSync(BACKEND_STDERR_LOG, 'a');
    const child = spawn(
      pythonwPath,
      [AGENT_SCRIPT, '--host', AGENT_HOST, '--port', String(AGENT_PORT)],
      {
        cwd: ROOT,
        env: childEnv,
        detached: false,
        stdio: ['ignore', stdoutFd, stderrFd],
        windowsHide: true,
      },
    );
    ownedBackend = child;
  } finally {
    for (const fd of [stdoutFd, stderrFd]) {
      if (typeof fd === 'number') {
        try {
          fs.closeSync(fd);
        } catch {
          // best effort
        }
      }
    }
  }
  const spawnedBackend = ownedBackend;
  spawnedBackend.on('exit', (code, signal) => {
    appendElectronLog(`owned backend exited code=${code ?? 'null'} signal=${signal ?? 'null'}`);
    if (ownedBackend === spawnedBackend) {
      ownedBackend = null;
    }
  });
  if (await waitForBackend(30000)) {
    appendElectronLog('backend became healthy after pinned spawn');
    backendRestartAfterMs = 0;
    return;
  }
  await stopOwnedBackend('backend failed readiness after spawn');
  throw new Error('Skill Arbiter backend unavailable after pinned startup.');
}

function startBackendWatchdog() {
  if (!Number.isFinite(BACKEND_WATCHDOG_MS) || BACKEND_WATCHDOG_MS <= 0) {
    appendElectronLog('backend watchdog disabled');
    return;
  }
  if (backendWatchdog) {
    return;
  }
  appendElectronLog(`starting backend watchdog every ${BACKEND_WATCHDOG_MS}ms`);
  backendWatchdog = setInterval(() => {
    if (backendWatchdogBusy) {
      return;
    }
    backendWatchdogBusy = true;
    void isBackendHealthy()
      .then((healthy) => {
        if (healthy) {
          return undefined;
        }
        if (backendRestartAfterMs > Date.now()) {
          appendElectronLog('backend watchdog restart skipped during backoff');
          return undefined;
        }
        appendElectronLog('backend watchdog detected unhealthy backend; attempting restart');
        return ensureBackend().then(() => {
          appendElectronLog('backend watchdog restart succeeded');
          publishBackendStatus({
            status: 'ready',
            reason: 'watchdog-restart-ready',
            retry_count: 0,
            next_retry_at: null,
            last_error: null,
          });
        });
      })
      .catch((error) => {
        appendElectronLog(`backend watchdog error: ${error?.message || String(error)}`);
        backendRestartAfterMs = Date.now() + BACKEND_RESTART_BACKOFF_MS;
        publishBackendStatus({
          status: 'degraded',
          reason: 'watchdog_failure',
          last_error: error?.message || String(error),
        });
        scheduleBackendRetry('watchdog_failure');
      })
      .finally(() => {
        backendWatchdogBusy = false;
      });
  }, BACKEND_WATCHDOG_MS);
  backendWatchdog.unref?.();
}

function resolvePythonwPath() {
  const candidates = [];
  const envPinned = String(process.env.SKILL_ARBITER_PYTHONW || '').trim();
  if (envPinned) {
    candidates.push(envPinned);
  }
  const localAppData = process.env.LOCALAPPDATA || '';
  if (localAppData) {
    const pythonRoot = path.join(localAppData, 'Programs', 'Python');
    candidates.push(path.join(pythonRoot, 'Python313', 'pythonw.exe'));
    candidates.push(path.join(pythonRoot, 'Python312', 'pythonw.exe'));
    candidates.push(path.join(pythonRoot, 'Python311', 'pythonw.exe'));
    candidates.push(path.join(pythonRoot, 'Python310', 'pythonw.exe'));
  }
  candidates.push(path.join(ROOT, '.venv', 'Scripts', 'pythonw.exe'));

  for (const candidate of candidates) {
    const normalized = String(candidate || '').trim();
    if (normalized && fs.existsSync(normalized)) {
      return normalized;
    }
  }

  try {
    const lookedUp = spawnSync('where', ['pythonw.exe'], {
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'ignore'],
      shell: false,
      timeout: 1500,
    });
    if (lookedUp.status === 0 && lookedUp.stdout) {
      const first = String(lookedUp.stdout).split(/\r?\n/).map((line) => line.trim()).find(Boolean);
      if (first && fs.existsSync(first)) {
        return first;
      }
    }
  } catch {
    // Keep startup deterministic: fall through to missing-runtime error.
  }

  return envPinned || '';
}

function showStartupFailure(message) {
  const text = String(message);
  appendElectronLog('startup failure: ' + text);
  publishBackendStatus({
    status: 'degraded',
    reason: 'startup_failure',
    attempt: backendRuntimeState.attempt + 1,
    last_error: text,
  });
  if (!mainWindow || mainWindow.isDestroyed()) {
    return;
  }
  const escaped = JSON.stringify(text);
  void mainWindow.webContents.executeJavaScript(
    `(() => { const pre = document.createElement('pre'); pre.textContent = ${escaped}; pre.style.cssText = 'white-space:pre-wrap;font:14px Consolas,monospace;padding:24px;color:#f5d8d8;background:#16090b;min-height:100vh;margin:0'; document.body.replaceChildren(pre); })();`,
    true
  );
}

function createWindow() {
  appendElectronLog('createWindow called');
  const checkpoint = readConsoleCheckpoint();
  const restoredBounds = checkpointWindowBounds(checkpoint);
  const revealWindow = () => {
    if (!mainWindow || mainWindow.isDestroyed()) {
      appendElectronLog('revealWindow skipped: no mainWindow');
      return;
    }
    if (revealTimer) {
      clearTimeout(revealTimer);
      revealTimer = null;
    }
    if (!mainWindow.isVisible()) {
      appendElectronLog('revealWindow show()');
      mainWindow.show();
    }
    appendElectronLog('revealWindow focus()');
    mainWindow.focus();
  };

  mainWindow = new BrowserWindow({
    width: restoredBounds?.width || 1380,
    height: restoredBounds?.height || 920,
    ...(restoredBounds ? { x: restoredBounds.x, y: restoredBounds.y } : {}),
    minWidth: 1120,
    minHeight: 760,
    show: false,
    backgroundColor: '#08101A',
    title: APP_TITLE,
    autoHideMenuBar: true,
    icon: fs.existsSync(ICON_PATH) ? ICON_PATH : undefined,
    webPreferences: {
      contextIsolation: true,
      sandbox: true,
      devTools: false,
      nodeIntegration: false,
      preload: PRELOAD_SCRIPT,
      backgroundThrottling: false,
    },
  });
  mainWindow.once('ready-to-show', () => {
    appendElectronLog('ready-to-show');
    if (checkpoint?.window?.maximized) mainWindow.maximize();
    revealWindow();
    publishConsoleCheckpoint('ready-to-show');
  });
  mainWindow.webContents.once('did-finish-load', () => {
    appendElectronLog('did-finish-load');
    revealWindow();
    renderBackendStatus();
    publishConsoleCheckpoint('did-finish-load');
  });
  mainWindow.webContents.on('did-fail-load', (_event, errorCode, errorDescription) => {
    appendElectronLog(`did-fail-load ${errorCode} ${errorDescription}`);
    process.stderr.write(`[${APP_TITLE}] window load failed: ${errorCode} ${errorDescription}\n`);
    revealWindow();
  });
  mainWindow.webContents.on('render-process-gone', (_event, details) => {
    appendElectronLog(`render-process-gone reason=${details?.reason || 'unknown'} exitCode=${details?.exitCode ?? 'null'}`);
  });
  mainWindow.webContents.on('unresponsive', () => {
    appendElectronLog('webContents unresponsive');
  });
  mainWindow.on('closed', () => {
    publishConsoleCheckpoint('window-closed');
    appendElectronLog('window closed');
    if (revealTimer) {
      clearTimeout(revealTimer);
      revealTimer = null;
    }
    mainWindow = null;
  });
  mainWindow.on('resize', () => publishConsoleCheckpoint('window-resized'));
  mainWindow.on('move', () => publishConsoleCheckpoint('window-moved'));
  mainWindow.on('maximize', () => publishConsoleCheckpoint('window-maximized'));
  mainWindow.on('unmaximize', () => publishConsoleCheckpoint('window-unmaximized'));
  mainWindow.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  mainWindow.webContents.on('will-navigate', (event, targetUrl) => {
    if (!isTrustedRendererUrl(targetUrl, UI_INDEX)) {
      event.preventDefault();
    }
  });
  revealTimer = setTimeout(() => {
    appendElectronLog('reveal timer fired');
    revealWindow();
  }, 3000);
  appendElectronLog(`loading UI ${UI_INDEX}`);
  void mainWindow.loadURL(pathToFileURL(UI_INDEX).toString());
}

async function main() {
  appendElectronLog('main start');
  if (!app.requestSingleInstanceLock()) {
    appendElectronLog('healthy console reuse requested; existing process retains UI state');
    app.quit();
    return;
  }
  app.on('second-instance', () => {
    appendElectronLog('second-instance: reusing healthy visible console');
    restoreOrRevealConsole();
  });
  app.setName(APP_TITLE);
  if (process.platform === 'win32') {
    app.setAppUserModelId(APP_ID);
  }
  await app.whenReady();
  appendElectronLog('app ready');
  registerIpcHandlers();
  createWindow();
  publishConsoleCheckpoint('window-created');
  void ensureBackend()
    .then(() => {
      appendElectronLog('backend ensured');
      publishBackendStatus({
        status: 'ready',
        reason: 'backend-ready',
        attempt: backendRuntimeState.attempt + 1,
        retry_count: 0,
        next_retry_at: null,
        last_error: null,
      });
      startBackendWatchdog();
    })
    .catch((error) => {
      process.stderr.write(`[${APP_TITLE}] ${error.message}\n`);
      showStartupFailure(error.message);
      scheduleBackendRetry('startup_failure');
    });

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
      void ensureBackend().then(() => {
        appendElectronLog('activate ensureBackend resolved');
      }).catch((error) => {
        appendElectronLog(`activate ensureBackend failed: ${error.message}`);
        process.stderr.write(`[${APP_TITLE}] ${error.message}\n`);
      });
    }
  });
}

app.on('window-all-closed', () => {
  appendElectronLog('window-all-closed');
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('will-quit', () => {
  appendElectronLog('will-quit');
  publishConsoleCheckpoint('will-quit');
  if (backendWatchdog) {
    try {
      clearInterval(backendWatchdog);
    } catch {
      // best effort
    }
    backendWatchdog = null;
  }
  void stopOwnedBackend('app shutdown', 1000);
});

main().catch((error) => {
  process.stderr.write(`[${APP_TITLE}] ${error.message}\n`);
  showStartupFailure(error.message);
  app.exit(1);
});
