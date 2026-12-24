/**
 * Prerender: writes the page text into dist/index.html after `vite build`.
 *
 * Without this, the HTML is empty until JavaScript runs, so some search engines
 * and link previews see no content. In the browser, React replaces this text
 * with the normal interactive page as soon as it starts.
 *
 * Runs automatically as part of `npm run build`. Nothing to maintain here:
 * the text comes from the same components as the site.
 */
import { readFile, writeFile } from 'node:fs/promises'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

const HTML_FILE = new URL('../dist/index.html', import.meta.url)
const EMPTY_ROOT = '<div id="root"></div>'

// Vite is used only to load the TypeScript components; no web server is opened.
const vite = await createServer({
  appType: 'custom',
  logLevel: 'error',
  server: { middlewareMode: true, ws: false },
  optimizeDeps: { noDiscovery: true },
})

try {
  const { default: App } = await vite.ssrLoadModule('/src/App.tsx')
  const pageHtml = renderToStaticMarkup(createElement(App))

  const html = await readFile(HTML_FILE, 'utf8')
  if (!html.includes(EMPTY_ROOT)) {
    throw new Error(`Prerender: ${EMPTY_ROOT} not found in dist/index.html`)
  }
  // A function as replacement keeps "$" characters in the text untouched.
  await writeFile(HTML_FILE, html.replace(EMPTY_ROOT, () => `<div id="root">${pageHtml}</div>`))
  console.log(`✓ page text written into dist/index.html (${pageHtml.length} characters)`)
} finally {
  await vite.close()
}
