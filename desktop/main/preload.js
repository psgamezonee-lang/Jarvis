const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
  // Window controls
  minimize: () => ipcRenderer.send('window-minimize'),
  maximize: () => ipcRenderer.send('window-maximize'),
  close: () => ipcRenderer.send('window-close'),

  // Store
  getStoreValue: (key) => ipcRenderer.invoke('get-store-value', key),
  setStoreValue: (key, value) => ipcRenderer.invoke('set-store-value', key, value),

  // System info
  getSystemInfo: () => ipcRenderer.invoke('get-system-info'),

  // File dialogs
  showOpenDialog: (options) => ipcRenderer.invoke('show-open-dialog', options),
  showSaveDialog: (options) => ipcRenderer.invoke('show-save-dialog', options),

  // External links
  openExternal: (url) => ipcRenderer.invoke('open-external', url),

  // Commands
  runCommand: (command) => ipcRenderer.invoke('run-command', command),

  // Event listeners
  onVoiceToggle: (callback) => {
    ipcRenderer.on('voice-toggle', (event, enabled) => callback(enabled));
    return () => ipcRenderer.removeListener('voice-toggle', callback);
  },

  onNavigate: (callback) => {
    ipcRenderer.on('navigate', (event, path) => callback(path));
    return () => ipcRenderer.removeListener('navigate', callback);
  },

  onVoiceActivate: (callback) => {
    ipcRenderer.on('voice-activate', callback);
    return () => ipcRenderer.removeListener('voice-activate', callback);
  },

  onFocusSearch: (callback) => {
    ipcRenderer.on('focus-search', callback);
    return () => ipcRenderer.removeListener('focus-search', callback);
  },
});

// Notify renderer that Electron is available
contextBridge.exposeInMainWorld('isElectron', true);

// Platform info
contextBridge.exposeInMainWorld('platform', process.platform);

// Version info
contextBridge.exposeInMainWorld('versions', {
  electron: process.versions.electron,
  node: process.versions.node,
  chrome: process.versions.chrome,
});