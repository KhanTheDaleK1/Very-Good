# Very Good Audio Labs

Web portal and project hub for **Very Good Audio Labs** — home of custom audio plugins, analog/digital hardware builds, and Omnichord instrumentation archives.

---

## Featured Projects

### 1. Tape Echo (`Tape-Echo/`)
Professional-grade multi-head tape delay plugin for macOS, Linux, and Windows. Blending the mechanical soul of the **Echo Fix EF-X3** with the classic grit and saturation of the **Roland RE-201**, powered by a high-performance **C++23 / JUCE 8** DSP engine.

- **DSP Architecture:**
  - **Multi-Head Delay Engine:** Supports up to 20 discrete playback heads with precision smoothing (`LinearSmoothedValue`), physics-modeled Wow & Flutter modulation, and variable motor speed.
  - **Preamp & Saturation:** Soft-clipping input saturation stage (`tanh`-based vintage warmth).
  - **3-Band EQ:** High-fidelity Low Shelf (250Hz), Mid Peak (1kHz), and High Shelf (4kHz) filters.
  - **Spring Reverb:** Authentic spring tank simulation with dedicated volume and width controls.
- **UI & Physics Engine:**
  - **Loose Tape Physics:** Real-time tape chamber visualization powered by a Mass-Spring-Damper (Verlet) physics engine.
  - **Hardware Acceleration:** Native Metal (macOS) and Direct2D (Windows) rendering pipelines.
- **Build Instructions (JUCE 8 / CMake):**
  ```bash
  cd Tape-Echo
  cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
  cmake --build build --config Release
  ```
- **Testing:**
  ```bash
  cd Tape-Echo
  cmake -B build_tests -G Ninja
  cmake --build build_tests --target DSPTests
  ./build_tests/DSPTests   # All DSP tests passed!
  ```
  (`DSPTests` is an unconditional CMake target in `Tape-Echo/CMakeLists.txt`; there is no `BUILD_TESTS` option.)

### 2. Cosmic Rays (`Cosmic-Rays/`)
Cross-platform AU/VST3/LV2 granular audio processor featuring real-time spectral dispersal and kinematic motion modeling. Release download: [verygoodideas.gumroad.com/l/Cosmic-Rays](https://verygoodideas.gumroad.com/l/Cosmic-Rays); source: [github.com/KhanTheDaleK1/cosmic-rays](https://github.com/KhanTheDaleK1/cosmic-rays).

### 3. Omnichord Mods & Awesome Omnichord
MIDI/CV retrofit services and curated Suzuki Omnichord technical documentation (1981–2024 specifications).

---

## Repository Structure

- `index.html`: CRT-styled lab dashboard shell and project viewer.
- `app.js`: Client-side view routing and dynamic project catalog rendering.
- `projects.json`: Structured project metadata and status entries.
- `styles.css`: Retro lab terminal styling (`wood-texture`, `mounting-plate`, `crt-bezel`, `phosphor-readout`).
- `Cosmic-Rays/` and `Tape-Echo/` are **independent nested git repositories** (gitignored in this hub repo; see `.gitignore`). They are published separately: Cosmic-Rays is public, Tape-Echo is private.

---

## Local Preview

```bash
python3 -m http.server 8080
```
Open `http://localhost:8080` in your browser. (`python3 -m http.server` serves the root; `file://` will fail `fetch('projects.json')` due to CORS.)

---

## License

This repository's Makefiles/CMake for the site itself are MIT, but the bundled sub-projects carry their own terms: **Tape-Echo is proprietary** (`Tape-Echo/LICENSE.txt`) and **Cosmic-Rays is GPL v3** (`Cosmic-Rays/LICENSE.txt`). Do not assume MIT for plugin binaries.
