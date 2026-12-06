const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('skillArbiterAgent', {
  request: (path, method = 'GET', body = null) => ipcRenderer.invoke('skill-arbiter-api', {
    path,
    method,
    body,
  }),
  publishCoreCheckpoint: (payload) => ipcRenderer.invoke('skill-arbiter-core-checkpoint', payload),
});

contextBridge.exposeInMainWorld('skillArbiterBackend', Object.freeze({
  getStatus: () => ipcRenderer.invoke('skill-arbiter-backend-status-read'),
  onStatus: (callback) => {
    if (typeof callback !== 'function') return () => {};
    const listener = (_event, payload) => callback(payload);
    ipcRenderer.on('skill-arbiter-backend-status', listener);
    return () => ipcRenderer.removeListener('skill-arbiter-backend-status', listener);
  },
}));
