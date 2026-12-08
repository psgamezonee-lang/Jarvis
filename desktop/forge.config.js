module.exports = {
  packagerConfig: {
    asar: true,
    icon: path.join(__dirname, 'assets/icon'),
    executableName: 'JARVIS',
    appBundleId: 'com.jarvis.desktop',
    appCategoryType: 'public.app-category.productivity',
    ignore: [
      /\.git/,
      /node_modules/,
      /\.vscode/,
      /\.idea/,
      /dist/,
      /out/,
      /\.env/,
      /\.env\./,
      /src/,
      /tests/,
      /\.md$/,
      /yarn\.lock/,
      /pnpm-lock\.yaml/,
    ],
  },
  rebuildConfig: {},
  makers: [
    {
      name: '@electron-forge/maker-squirrel',
      config: {
        name: 'JARVIS',
        setupIcon: path.join(__dirname, 'assets/icon.ico'),
        loadingGif: path.join(__dirname, 'assets/loading.gif'),
      },
    },
    {
      name: '@electron-forge/maker-zip',
      platforms: ['darwin', 'linux'],
    },
    {
      name: '@electron-forge/maker-deb',
      config: {
        options: {
          icon: path.join(__dirname, 'assets/icon.png'),
          categories: ['Utility'],
        },
      },
    },
    {
      name: '@electron-forge/maker-rpm',
      config: {
        options: {
          icon: path.join(__dirname, 'assets/icon.png'),
          categories: ['Utility'],
        },
      },
    },
  ],
  plugins: [
    {
      name: '@electron-forge/plugin-auto-unpack-natives',
      config: {},
    },
    {
      name: '@electron-forge/plugin-vite',
      config: {
        build: [
          {
            entry: 'main/index.js',
            config: 'vite.main.config.js',
            target: 'main',
          },
          {
            entry: 'main/preload.js',
            config: 'vite.preload.config.js',
            target: 'preload',
          },
        ],
        renderer: [
          {
            name: 'main_window',
            config: 'vite.renderer.config.js',
          },
        ],
      },
    },
  ],
};

const path = require('path');