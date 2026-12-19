import assert from 'node:assert/strict'
import { readFile, readdir } from 'node:fs/promises'
import { test } from 'node:test'

const dist = new URL('../dist/', import.meta.url)

test('production manifest declares valid install icons and matching PNG sizes', async () => {
  const manifest = JSON.parse(await readFile(new URL('manifest.webmanifest', dist), 'utf8'))
  assert.equal(manifest.display, 'standalone')
  assert.equal(manifest.start_url, '/#welcome')
  assert.ok(manifest.icons.some(icon => icon.purpose === 'maskable' && icon.sizes === '512x512'))
  for (const icon of [...manifest.icons, { src: '/apple-touch-icon.png', sizes: '180x180' }]) {
    const png = await readFile(new URL(icon.src.slice(1), dist))
    assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a')
    assert.equal(`${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`, icon.sizes)
  }
})

test('worker precaches shell, every lazy route asset, fonts and icons', async () => {
  const worker = await readFile(new URL('sw.js', dist), 'utf8')
  assert.ok(worker.includes('precacheAndRoute'))
  assert.ok(worker.includes('index.html'))
  for (const file of await readdir(new URL('assets/', dist))) {
    assert.ok(worker.includes(`assets/${file}`), `${file} missing from precache`)
  }
  for (const icon of ['icon-192.png', 'icon-512.png', 'maskable-512.png', 'apple-touch-icon.png']) {
    assert.ok(worker.includes(icon), `${icon} missing from precache`)
  }
})
