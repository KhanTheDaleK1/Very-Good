# Very Good Designs — Acoustic Engineering Labs

Project hub / landing page for **Very Good Designs** (also styled "Very Good
Audio Labs" in earlier material): multi-head tape delay, a granular
processing engine, analog hardware labs, and Omnichord archives.

Live site: <https://khanthedalek1.github.io/Very-Good/>

This repository is a **static site only** — `index.html`, `app.js`,
`projects.json`, and `styles.css`, with no build step or package manifest.
The actual plugins live in the separate, nested repositories described
below; they are not part of this hub's deploy (GitHub Pages serves the
hub root).

---

## How the hub works

### Views & hash routing (`index.html` + `app.js`)

- Five CRT "views" — `home`, `cosmic`, `echo`, `archive`, `partners` —
  implemented as `.page-view` sections inside `#main-screen`, toggled by
  the `active` class. Nav buttons (`data-id`) in the walnut header switch
  views; there are **no inline event handlers** — all binding is via
  `addEventListener` in `app.js`.
- `VALID_VIEWS = ['home', 'cosmic', 'echo', 'archive', 'partners']` in
  `app.js` is the allowlist: `navigate(pageId)` falls back to `home` for
  any unknown or missing id, and sets `aria-current="page"` on the active
  nav button.
- Routing is hash-based (`#cosmic`, `#echo`, …). `navigate()` writes the
  hash, and a `hashchange` listener calls `navigate()` on back/forward
  navigation, so the browser history works. On load, a deep-linked hash
  is honoured (with a 100 ms defer); with no hash, `home` is shown.

### Project cards (`#project-grid`, rendered from `projects.json`)

- Cards are built entirely with DOM APIs (`createElement` / `textContent`)
  in `loadProjects()` — no `innerHTML` parsing of JSON data, so project
  fields are treated as plain text. There are no inline `onclick`
  attributes.
- Each card in `projects.json` carries plain fields: `id`, `name`,
  `status`, `statusClass` (`status-released` / `status-dev`), `version`,
  `description`, `tags`, `color`, plus **one** destination field:
  - `view` — an internal hub view to navigate to (`cosmic`, `echo`,
    `home`, `archive`), or
  - `url` — an external `https://` (or `http://`) link opened in a new tab
    with `noopener`.
  A `PROJECT_VIEWS` id→view map in `app.js` remains as a fallback for
  entries without a `view` field.
- The card header displays the project's `status` text, coloured green
  (`#44ff44`) for released, orange (`#ff7700`) for under-construction.
- The Nixie-tube action display is an accessible button
  (`role="button"`, `tabindex="0"`, Enter/Space activation, `aria-label`).
- If `fetch('projects.json')` fails (network error, non-OK status,
  invalid JSON), an error card (`SYSTEM_FAILURE`) is rendered with a
  **RETRY_INIT** button that re-runs `loadProjects()`.

### Animation guards

- The CRT oscilloscope (`#oscilloscope`, canvas) and the VU-meter needles
  (`#needle-l` / `#needle-r`) both pause when the tab is hidden
  (`document.hidden` + `visibilitychange`) and when the user prefers
  reduced motion (`prefers-reduced-motion` media query, including live
  `change` events). Animations resume only when visible and motion is
  allowed.

### Styling: Tailwind CDN (honest note)

- Layout utilities come from the **Tailwind CDN play script**
  (`https://cdn.tailwindcss.com` in `index.html`). This is intentionally
  kept as-is for this static hub, but note the trade-offs: the CDN build
  compiles classes in the browser at runtime, warns in the console that
  it is not for production, and requires network access — the page is
  unstyled if the CDN or Google Fonts (`styles.css` `@import`) cannot be
  reached. A future upgrade path is a precompiled Tailwind build (or
  plain CSS) committed as a static asset; nothing in the markup depends
  on the CDN beyond utility classes.
- Custom styling lives in `styles.css` (walnut texture, mounting plate,
  CRT bezel, phosphor readout, Nixie tubes, VU paper).

### Favicon

- `index.html` declares an inline SVG data-URI favicon (a walnut square
  with "VGD"), so no `favicon.ico` request 404s and no binary asset is
  needed.

---

## Repository structure

| Path | What it is |
| --- | --- |
| `index.html` | Page shell: header/nav, five CRT views, `#project-grid`, footer. |
| `app.js` | `VALID_VIEWS` hash router, DOM-API project rendering, oscilloscope + VU animation with visibility/reduced-motion guards. |
| `projects.json` | Project catalog: 6 entries with `view` or `url` destinations and displayed `status`. |
| `styles.css` | Retro lab styling (wood texture, CRT, Nixie, VU meter). |
| `Tape-Echo/`, `Cosmic-Rays/` | **Independent nested git repositories, gitignored here** (see `.gitignore`). Not committed to this hub repo and not deployed by its GitHub Pages build. |

---

## Nested projects (separate repos — do not edit from here)

### Tape Echo — `Tape-Echo/` (private: `KhanTheDaleK1/Tape-echo-project`)

Professional-grade multi-head tape delay plugin for macOS, Linux, and
Windows: up to 20 playback heads, mass-spring-damper (Verlet) loose-tape
physics, `tanh` preamp saturation, 3-band EQ, and spring-reverb
simulation, in a C++23 / JUCE 8 DSP engine.

- Build & test instructions live in `Tape-Echo/README.md` (CMake/Ninja,
  `DSPTests` target).
- **CI note (honest):** Tape-Echo's GitHub Actions runs currently fail at
  `startup_failure` (0s, before any job starts) because the GitHub
  account is billing-locked. That is an account/billing issue, not a code
  defect, and it is **not** claimed here that Tape-Echo CI passes. Local
  CMake builds/tests are unaffected.

### Cosmic Rays — `Cosmic-Rays/` (public: `KhanTheDaleK1/cosmic-rays`)

Cross-platform AU/VST3/LV2 granular audio processor with real-time
spectral dispersal and kinematic motion modeling.

- Release download: [verygoodideas.gumroad.com/l/Cosmic-Rays](https://verygoodideas.gumroad.com/l/Cosmic-Rays)
- Source: [github.com/KhanTheDaleK1/cosmic-rays](https://github.com/KhanTheDaleK1/cosmic-rays)

### Omnichord archive & partners

- Awesome Omnichord (curated Suzuki Omnichord specs/repair docs):
  <https://khanthedalek1.github.io/Awesome-Omichord/> — note the
  historical single-'h' spelling in the URL.
- Casa Occidente (Western House / RaiderPro partner):
  <https://casaoccidente.com>

---

## Local preview

Serve over HTTP — `fetch('projects.json')` will not work from `file://`
due to CORS:

```bash
python3 -m http.server 8080
# open http://localhost:8080
```

---

## License

This hub (static site files) is MIT. The nested projects carry their own
terms: **Tape-Echo is proprietary** (`Tape-Echo/LICENSE.txt`) and
**Cosmic-Rays is GPL v3** (`Cosmic-Rays/LICENSE.txt`). Do not assume MIT
for plugin binaries.
