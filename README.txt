VIRAL RADAR — PHASE 1 UI PROTOTYPE

Files:
- index.html: mobile-first dashboard UI
- manifest.webmanifest: PWA install metadata
- sw.js: basic offline shell cache

How to preview:
1. Extract the ZIP.
2. Open index.html in a browser for a basic local preview.
3. PWA installation and push notifications require HTTPS hosting.
4. This prototype intentionally contains no fabricated trend items and no live data connector yet.

Next phase:
- Deploy these files to an HTTPS static host (e.g. GitHub Pages or Cloudflare Pages).
- Build a secure backend/worker for RSS and official APIs.
- Never put private API keys in index.html.
- Add real source links, timestamps, country, language, deduplication and source attribution.
- Add push notification permission and a push service after HTTPS deployment.

Important:
"Near real-time" means frequent polling where a source permits it; platform access, rate limits and indexing delays apply.
