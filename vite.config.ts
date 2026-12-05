import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { VitePWA } from 'vite-plugin-pwa';

/**
 * Prevents Vite 8's injected `/@vite/client` module from opening `vite-hmr`
 * WebSocket connections when HMR/WebSockets are disabled behind a reverse proxy,
 * while keeping `updateStyle`, `removeStyle`, and `createHotContext` intact.
 */
function disableViteClientWebSocketPlugin(): Plugin {
  return {
    name: 'shaadivastra:disable-vite-client-ws',
    enforce: 'post',
    transform(code, id) {
      if (
        id.includes('vite/dist/client/client.mjs') ||
        id.includes('vite/dist/client/bundledDevClient.mjs')
      ) {
        return {
          code: code
            .replace('console.debug("[vite] connecting...");', '')
            .replace(
              'const createWebSocketModuleRunnerTransport = (options) => {',
              'const createWebSocketModuleRunnerTransport = (options) => { void options; return { async connect() {}, disconnect() {}, send() {} };',
            ),
          map: null,
        };
      }
      return null;
    },
  };
}

export default defineConfig({
  plugins: [
    disableViteClientWebSocketPlugin(),
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      injectRegister: false,
      includeAssets: [
        'icon.svg',
        'apple-touch-icon.png',
        'pwa-192x192.png',
        'pwa-512x512.png',
        'pwa-maskable-512x512.png',
      ],
      manifest: {
        id: '/',
        name: 'ShaadiVastra — Indian Virtual Try-On & Showroom Mirror',
        short_name: 'ShaadiVastra',
        description:
          'Indian bridal & saree virtual try-on studio, 3-tap counter saree unfolder, and 9:16 showroom smart mirror.',
        theme_color: '#88192b',
        background_color: '#faf6ef',
        display: 'standalone',
        orientation: 'portrait-primary',
        start_url: '/',
        scope: '/',
        icons: [
          {
            src: '/pwa-192x192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: '/pwa-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: '/pwa-maskable-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
        shortcuts: [
          {
            name: 'Try-On Studio',
            short_name: 'Studio',
            description: 'Open Royal Shaadi Virtual Fitting Room',
            url: '/studio',
            icons: [{ src: '/pwa-192x192.png', sizes: '192x192', type: 'image/png' }],
          },
          {
            name: 'Dukaan Counter Mode',
            short_name: 'Counter',
            description: '3-tap folded saree & thaan counter scanner',
            url: '/counter',
            icons: [{ src: '/pwa-192x192.png', sizes: '192x192', type: 'image/png' }],
          },
          {
            name: '9:16 Kiosk TV Mirror',
            short_name: 'Kiosk TV',
            description: 'Full-screen vertical showroom smart mirror',
            url: '/kiosk?tv=1',
            icons: [{ src: '/pwa-192x192.png', sizes: '192x192', type: 'image/png' }],
          },
          {
            name: 'Salesman Phone Remote',
            short_name: 'TV Remote',
            description: 'Pair staff phone to showroom Kiosk TV',
            url: '/remote',
            icons: [{ src: '/pwa-192x192.png', sizes: '192x192', type: 'image/png' }],
          },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff,woff2}'],
        navigateFallbackDenylist: [/^\/api\//, /^\/uploads\//, /^\/static\//],
        runtimeCaching: [
          {
            urlPattern: /^https:\/\/fonts\.googleapis\.com\/.*/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'google-fonts-cache',
              expiration: {
                maxEntries: 10,
                maxAgeSeconds: 60 * 60 * 24 * 365,
              },
              cacheableResponse: {
                statuses: [0, 200],
              },
            },
          },
          {
            urlPattern: /^https:\/\/fonts\.gstatic\.com\/.*/i,
            handler: 'CacheFirst',
            options: {
              cacheName: 'gstatic-fonts-cache',
              expiration: {
                maxEntries: 10,
                maxAgeSeconds: 60 * 60 * 24 * 365,
              },
              cacheableResponse: {
                statuses: [0, 200],
              },
            },
          },
        ],
      },
      devOptions: {
        enabled: true,
        type: 'classic',
      },
    }),
  ],
  server: {
    hmr: false,
    ws: false,
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
});
