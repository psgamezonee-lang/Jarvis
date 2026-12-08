const { app, BrowserWindow, ipcMain, globalShortcut, Tray, Menu, nativeImage, screen, dialog, shell } = require('electron');
const path = require('path');
const { autoUpdater } = require('electron-updater');
const Store = require('electron-store');
const { spawn } = require('child_process');

// Initialize store
const store = new Store({
  name: 'jarvis-config',
  defaults: {
    windowBounds: { width: 1400, height: 900 },
    alwaysOnTop: false,
    startMinimized: false,
    autoLaunch: false,
    voiceEnabled: true,
    wakeWord: 'hey jarvis',
    theme: 'dark',
  },
});

let mainWindow = null;
let tray = null;
let backendProcess = null;
const isDev = process.env.NODE_ENV === 'development';

// Backend URL
const BACKEND_URL = isDev ? 'http://localhost:8000' : 'http://localhost:8000';
const FRONTEND_URL = isDev ? 'http://localhost:5173' : `file://${path.join(__dirname, '../renderer/index.html')}`;

function createWindow() {
  const bounds = store.get('windowBounds');
  const alwaysOnTop = store.get('alwaysOnTop');

  mainWindow = new BrowserWindow({
    x: bounds.x,
    y: bounds.y,
    width: bounds.width,
    height: bounds.height,
    minWidth: 1000,
    minHeight: 700,
    show: false,
    alwaysOnTop,
    frame: false, // Frameless for custom title bar
    titleBarStyle: 'hidden',
    titleBarOverlay: {
      color: '#0a0e17',
      symbolColor: '#e5e7eb',
      height: 40,
    },
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: !isDev,
    },
    icon: path.join(__dirname, '../assets/icon.png'),
    backgroundColor: '#0a0e17',
  });

  // Load URL
  mainWindow.loadURL(FRONTEND_URL);

  // Show window when ready
  mainWindow.once('ready-to-show', () => {
    if (!store.get('startMinimized')) {
      mainWindow.show();
    }
  });

  // Save window bounds
  mainWindow.on('resize', () => saveBounds());
  mainWindow.on('move', () => saveBounds());

  // Handle close - minimize to tray instead
  mainWindow.on('close', (event) => {
    if (!app.isQuitting) {
      event.preventDefault();
      mainWindow.hide();
    }
  });

  // Open external links in browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: 'deny' };
  });

  // DevTools in development
  if (isDev) {
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }

  return mainWindow;
}

function saveBounds() {
  if (mainWindow && !mainWindow.isMinimized() && !mainWindow.isMaximized()) {
    store.set('windowBounds', mainWindow.getBounds());
  }
}

function createTray() {
  const iconPath = path.join(__dirname, '../assets/tray-icon.png');
  const icon = nativeImage.createFromPath(iconPath).resize({ width: 16, height: 16 });

  tray = new Tray(icon);

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Show JARVIS',
      click: () => mainWindow?.show(),
    },
    {
      label: 'Voice Mode',
      type: 'checkbox',
      checked: store.get('voiceEnabled'),
      click: (item) => {
        store.set('voiceEnabled', item.checked);
        mainWindow?.webContents.send('voice-toggle', item.checked);
      },
    },
    { type: 'separator' },
    {
      label: 'Settings',
      click: () => {
        mainWindow?.show();
        mainWindow?.webContents.send('navigate', '/settings');
      },
    },
    { type: 'separator' },
    {
      label: 'Quit',
      click: () => {
        app.isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setToolTip('JARVIS - AI Assistant');
  tray.setContextMenu(contextMenu);

  // Double-click to show
  tray.on('double-click', () => mainWindow?.show());
}

function registerGlobalShortcuts() {
  // Toggle window visibility
  globalShortcut.register('CommandOrControl+Shift+J', () => {
    if (mainWindow?.isVisible()) {
      mainWindow.hide();
    } else {
      mainWindow?.show();
      mainWindow?.focus();
    }
  });

  // Voice activation
  globalShortcut.register('CommandOrControl+Shift+Space', () => {
    mainWindow?.webContents.send('voice-activate');
  });

  // Quick command
  globalShortcut.register('CommandOrControl+K', () => {
    mainWindow?.show();
    mainWindow?.focus();
    mainWindow?.webContents.send('focus-search');
  });
}

function startBackend() {
  if (isDev) return; // Backend runs separately in dev

  const backendPath = path.join(process.resourcesPath, 'backend');
  const pythonPath = process.platform === 'win32'
    ? path.join(backendPath, 'venv', 'Scripts', 'python.exe')
    : path.join(backendPath, 'venv', 'bin', 'python');

  backendProcess = spawn(pythonPath, ['-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000'], {
    cwd: backendPath,
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  backendProcess.stdout.on('data', (data) => {
    console.log('[Backend]', data.toString());
  });

  backendProcess.stderr.on('data', (data) => {
    console.error('[Backend Error]', data.toString());
  });

  backendProcess.on('close', (code) => {
    console.log(`Backend exited with code ${code}`);
  });
}

function stopBackend() {
  if (backendProcess) {
    backendProcess.kill();
    backendProcess = null;
  }
}

// App event handlers
app.whenReady().then(async () => {
  // Start backend
  startBackend();

  // Wait for backend to be ready
  await waitForBackend();

  // Create window
  createWindow();

  // Create tray
  createTray();

  // Register shortcuts
  registerGlobalShortcuts();

  // Setup auto-updater
  if (!isDev) {
    autoUpdater.checkForUpdatesAndNotify();
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

function waitForBackend() {
  return new Promise((resolve) => {
    const check = async () => {
      try {
        const response = await fetch(`${BACKEND_URL}/health`);
        if (response.ok) {
          resolve();
        } else {
          setTimeout(check, 1000);
        }
      } catch {
        setTimeout(check, 1000);
      }
    };
    check();
  });
}

app.on('window-all-closed', () => {
  // Don't quit on macOS when all windows closed
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('before-quit', () => {
  app.isQuitting = true;
  stopBackend();
  globalShortcut.unregisterAll();
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});

// IPC Handlers
ipcMain.handle('get-store-value', (event, key) => store.get(key));
ipcMain.handle('set-store-value', (event, key, value) => store.set(key, value));

ipcMain.on('window-minimize', () => mainWindow?.minimize());
ipcMain.on('window-maximize', () => {
  if (mainWindow?.isMaximized()) {
    mainWindow.unmaximize();
  } else {
    mainWindow?.maximize();
  }
});
ipcMain.on('window-close', () => mainWindow?.hide());

ipcMain.handle('get-system-info', async () => {
  const { platform, arch, version, cpus, totalmem, freemem, hostname } = require('os');
  return {
    platform,
    arch,
    version,
    cpus: cpus().length,
    totalMemory: totalmem(),
    freeMemory: freemem(),
    hostname,
    electronVersion: process.versions.electron,
    nodeVersion: process.versions.node,
  };
});

ipcMain.handle('show-open-dialog', async (event, options) => {
  const result = await dialog.showOpenDialog(mainWindow, options);
  return result;
});

ipcMain.handle('show-save-dialog', async (event, options) => {
  const result = await dialog.showSaveDialog(mainWindow, options);
  return result;
});

ipcMain.handle('open-external', async (event, url) => {
  await shell.openExternal(url);
});

ipcMain.handle('run-command', async (event, command) => {
  return new Promise((resolve) => {
    const child = spawn(command, { shell: true, stdio: ['pipe', 'pipe', 'pipe'] });
    let stdout = '';
    let stderr = '';

    child.stdout.on('data', (data) => stdout += data.toString());
    child.stderr.on('data', (data) => stderr += data.toString());

    child.on('close', (code) => {
      resolve({ code, stdout, stderr });
    });
  });
});

// Handle renderer process crashes
app.on('render-process-gone', (event, webContents, details) => {
  console.error('Renderer process gone:', details);
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.reload();
  }
});