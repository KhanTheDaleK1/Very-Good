#!/usr/bin/env python3
"""Collaborate with A.R.T.H.U.R. content creation agents (Shakespeare, Lumiere, Medici)
to write 2 scripts + A/B roll shot lists for each of the 4 Very Good projects."""

import json
import pathlib
import urllib.request

OMNIROUTE_URL = "http://10.1.24.20:20128/v1/chat/completions"
OMNIROUTE_KEY = "sk-1255b1ff4-9fd38ec05a61c7238fa7a5b4c504a6f6"
MODELS = (
    "free-coding",
    "free-homelab",
    "ovhcloud/Mistral-Small-3.2-24B-Instruct-2506",
)

OUT_DIR = pathlib.Path("/Users/evanbeechem/Projects/9_Very-Good/media-studio/scripts")
OUT_DIR.mkdir(parents=True, exist_ok=True)

PROJECTS = [
    {
        "slug": "tape-echo",
        "name": "Very Good Tape Echo",
        "tagline": "70s multi-head Roland RE-201 inspired tape delay, BBD chorus & spring reverb",
        "features": [
            "Square moving tape chamber with real-time audio waveform & spinning reels + belt drive motor",
            "Toggleable Erase Head in front of Record Head (Hold/Erase Defeat for sound-on-sound loops)",
            "Up to 20 customizable tape play heads with individual delay (0-10s), volume, and pan",
            "Motor Speed (0.2x-4x), Tap Tempo & BPM Sync, Tape Brake, Sound Age, Tape Hiss / Dolby NR, Saturation Mode",
            "BBD Chorus, Spring Reverb, 3-band EQ, VU Meter, Factory Presets, Dymo labels, 1/4-inch Phosphor Link jack",
        ],
    },
    {
        "slug": "phosphor-drift",
        "name": "Very Good Phosphor Drift",
        "tagline": "Analog X/Y CRT oscilloscope & Lissajous harmonic audio visualizer / modulator",
        "features": [
            "Real-time green phosphor CRT vectorscope drawing Lissajous shapes, Spiral, Rose, Star, Heart, Infinity & custom waveforms",
            "True audio modulation & synthesis so what you see on the scope is what you hear",
            "X/Y Ratio knobs, Phase, Morph Speed, Flow/Drift, Mod Depth, Scope Gain, Monitor/Scope Morph slider",
            "Cosmic Scatter & Tape Drift link toggles, brushed silver 70s hardware panel, Dymo labels",
        ],
    },
    {
        "slug": "cosmic-rays",
        "name": "Very Good Cosmic Rays",
        "tagline": "70s brushed-steel granular delay, pitch cloud & phrase looper with 4 live scopes",
        "features": [
            "11 granular algorithms (Mosaic, Seq, Glide, Haze, Tunnel, Strum, Blocks, Interrupt, Arp, Pattern, Warp)",
            "4 live visualizers: Waveform, Filter, Pitch, and Grain Density meters",
            "9 grain window shapes (Sine, Tri, Saw, Square, Rand, Hann, Hamming, Gauss, Rect)",
            "Phrase Looper (ONLY, PARA, FX->LP, LP->FX) with REC, DUB, QUANT, REV, Freeze, Kill Dry, Trails, Tap/Sync",
            "4 reverb modes (Room, Medium, Hall, Ambient), Undo/Redo, 6-color rainbow trim, illuminated Very Good - Cosmic Rays badge, 1/4-inch TO PHOSPHOR jack",
        ],
    },
    {
        "slug": "one-ring",
        "name": "Very Good One Ring",
        "tagline": "Unified live production, slides, video switcher, AoIP audio matrix & broadcast control suite",
        "features": [
            "Show Builder & Show Mode for seamless live cue-to-cue production",
            "Slides Canvas, Video Canvas, and Broadcast Canvas with Program output renderer",
            "AoIP Audio Matrix, Console Full Mixer, FX Rack, and Timers/Alerts",
            "Remote Control View, Engineer Lock Mode, Preflight Checklist, Welcome Tour, and Settings",
        ],
    },
]


def call_agents(project: dict) -> dict:
    prompt = f"""You are collaborating as the A.R.T.H.U.R. Content Creation Trio:
- **Shakespeare** (Scriptwriter & Voiceover): writes crisp, natural, rhythmic spoken narration (no buzzwords, no "AI" hype).
- **Lumiere** (Visual & Video Director): designs concrete A-roll (full-UI feature walkthroughs) and B-roll (tight macro crops, knob sweeps, meter/scope closeups) shot lists.
- **Medici** (Brand & Marketing Patron): crafts punchy opening hooks and clean 70s-hardware-meets-modern-studio framing.

Project: {project['name']}
Tagline: {project['tagline']}
Real Features to Demonstrate:
{chr(10).join('- ' + f for f in project['features'])}

Create TWO distinct edited video plans for {project['name']}:
1. **Video 1 — Feature Deep-Dive & Live Demo** (~35-45s): A-roll walkthrough poking at every major feature + live musical/app demo + B-roll cutaways.
2. **Video 2 — B-Roll Showcase & Sonic/Workflow Reel** (~25-35s): Fast-paced macro B-roll (reels, scopes, meters, rainbow trim, switchers) + hook-driven narrative + musical groove.

Return STRICT JSON (no markdown fences) with keys:
- "video_1": {{
    "title": "...",
    "hook": "1 punchy opening line",
    "voiceover": "55-85 words natural spoken narration with commas/em-dashes for breath pauses",
    "a_roll_shots": ["shot 1...", "shot 2...", "shot 3..."],
    "b_roll_shots": ["shot 1...", "shot 2...", "shot 3..."],
    "music_cue": "brief musical direction for demo track"
  }}
- "video_2": {{
    "title": "...",
    "hook": "1 punchy opening line",
    "voiceover": "40-65 words natural spoken narration",
    "a_roll_shots": ["shot 1...", "shot 2..."],
    "b_roll_shots": ["shot 1...", "shot 2...", "shot 3...", "shot 4..."],
    "music_cue": "brief musical direction"
  }}
"""
    for model in MODELS:
        try:
            body = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
            }).encode("utf-8")
            req = urllib.request.Request(
                OMNIROUTE_URL,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {OMNIROUTE_KEY}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = json.loads(r.read().decode("utf-8"))
                txt = raw["choices"][0]["message"]["content"].strip()
                s_idx = txt.find("{")
                e_idx = txt.rfind("}")
                if s_idx != -1 and e_idx != -1:
                    txt = txt[s_idx : e_idx + 1]
                data = json.loads(txt, strict=False)
                data["_model"] = model
                return data
        except Exception as e:
            print(f"[{project['slug']}] model {model} failed: {e}")
    raise RuntimeError(f"All models failed for {project['slug']}")


def main():
    all_scripts = {}
    for proj in PROJECTS:
        print(f"Collaborating with Shakespeare, Lumiere & Medici on {proj['name']}...")
        res = call_agents(proj)
        all_scripts[proj["slug"]] = res
        md_lines = [
            f"# {proj['name']} — Video Scripts & A/B Roll Shot Lists",
            f"_Co-authored with A.R.T.H.U.R. Content Agents (Shakespeare, Lumiere, Medici) via `{res.get('_model')}`_\n",
        ]
        for key, label in [("video_1", "Video 1: Feature Deep-Dive & Live Demo"), ("video_2", "Video 2: B-Roll Showcase & Workflow Reel")]:
            v = res[key]
            md_lines += [
                f"## {label}",
                f"**Title:** {v['title']}",
                f"**Hook (Medici):** {v['hook']}",
                f"**Music Cue:** {v['music_cue']}\n",
                "### Voiceover Script (Shakespeare)",
                v["voiceover"] + "\n",
                "### A-Roll Shot List (Lumiere)",
                *[f"- {s}" for s in v["a_roll_shots"]],
                "",
                "### B-Roll Shot List (Lumiere)",
                *[f"- {s}" for s in v["b_roll_shots"]],
                "",
            ]
        (OUT_DIR / f"{proj['slug']}_scripts.md").write_text("\n".join(md_lines), encoding="utf-8")
        print(f"  -> saved {proj['slug']}_scripts.md")

    (OUT_DIR / "all_scripts.json").write_text(json.dumps(all_scripts, indent=2), encoding="utf-8")
    print("All 8 scripts generated successfully.")


if __name__ == "__main__":
    main()
