# Very Good Audio Labs

Web portal and project hub for **Very Good Audio Labs** — home of custom audio plugins, analog/digital hardware builds, and Omnichord instrumentation archives.

## Projects Featured

- **Cosmic Rays** — Cross-platform AU/VST3/LV2 granular audio processor with kinematic motion modeling (`Cosmic-Rays/`).
- **Tape Echo** — 20-head physics-modeled virtual tape loop engine built with JUCE 8 and Metal acceleration (`Tape-Echo/`).
- **Physical Hardware** — Custom analog/MCU guitar effects and signal processors.
- **Omnichord Mods & Awesome Omnichord** — MIDI/CV retrofit services and curated Suzuki Omnichord technical documentation.

## Structure

- `index.html`: CRT-styled lab dashboard shell.
- `app.js`: Client-side view routing and dynamic project catalog rendering.
- `projects.json`: Structured project metadata and status entries.
- `styles.css`: Retro lab terminal styling.

## Local Preview

```bash
python3 -m http.server 8080
```

Open `http://localhost:8080` in a browser.

## License

See individual sub-project repositories for license terms.
