import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'
import { localAuth } from './scripts/local-auth.mjs'

declare const process: { env: Record<string, string | undefined> }

// Without CloudFront, set RAAHAT_API_ORIGIN to the stack's ApiUrl so /api reaches API Gateway.
const apiOrigin = process.env.RAAHAT_API_ORIGIN
const proxy = apiOrigin ? { '/api': { target: apiOrigin, changeOrigin: true, secure: true } } : undefined

export default defineConfig({
  server: { proxy },
  preview: { proxy },
  plugins: [
    localAuth(),
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['apple-touch-icon.png'],
      manifest: {
        id: '/',
        name: 'Raahat: winter relief',
        short_name: 'Raahat',
        description: 'Ask for or offer help when snow, avalanches or road closures cut off Kashmir villages. Demo build with simulated Sonamarg data.',
        lang: 'en',
        start_url: '/#welcome',
        scope: '/',
        display: 'standalone',
        orientation: 'portrait',
        theme_color: '#eaf1f4',
        background_color: '#eaf1f4',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
          { src: '/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: { globPatterns: ['**/*.{js,css,html,svg,png,jpg,jpeg,webp,avif,woff,woff2}'], navigateFallback: '/index.html' },
    }),
  ],
})
