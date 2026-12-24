#!/usr/bin/env python3
"""Capture genuine live A-roll and macro B-roll footage of Tape Echo,
Phosphor Drift, Cosmic Rays, and One Ring while poking every feature."""

import json
import pathlib
import shutil
import subprocess
import time

RAW_DIR = pathlib.Path("/Users/evanbeechem/Projects/9_Very-Good/media-studio/raw")
MUS_DIR = pathlib.Path("/Users/evanbeechem/Projects/9_Very-Good/media-studio/music")
RAW_DIR.mkdir(parents=True, exist_ok=True)


def get_window_bounds(owner_substr: str) -> tuple[int, int, int, int]:
    swift_code = (
        'import CoreGraphics; import Foundation\n'
        'let opts = CGWindowListOption(arrayLiteral: .optionOnScreenOnly, .excludeDesktopElements)\n'
        'if let list = CGWindowListCopyWindowInfo(opts, kCGNullWindowID) as? [[String: Any]] {\n'
        '  for w in list {\n'
        '    let owner = (w[kCGWindowOwnerName as String] as? String) ?? ""\n'
        '    let layer = (w[kCGWindowLayer as String] as? Int) ?? 0\n'
        f'    if layer == 0 && owner.localizedCaseInsensitiveContains("{owner_substr}") {{\n'
        '      if let b = w[kCGWindowBounds as String] as? [String: Any] {\n'
        '        let x = Int((b["X"] as? Double) ?? 0)\n'
        '        let y = Int((b["Y"] as? Double) ?? 0)\n'
        '        let wd = Int((b["Width"] as? Double) ?? 0)\n'
        '        let ht = Int((b["Height"] as? Double) ?? 0)\n'
        '        if wd > 200 && ht > 200 { print("\\(x) \\(y) \\(wd) \\(ht)"); break }\n'
        '      }\n'
        '    }\n'
        '  }\n'
        '}'
    )
    r = subprocess.run(["swift", "-e", swift_code], capture_output=True, text=True, timeout=10)
    parts = r.stdout.strip().split()
    if len(parts) != 4:
        raise RuntimeError(f"Could not find window for {owner_substr}: {r.stdout} {r.stderr}")
    return tuple(int(v) for v in parts)  # type: ignore


def move_window(proc_name: str, x: int = 80, y: int = 60):
    script = f'tell application "System Events" to set position of window 1 of process "{proc_name}" to {{{x}, {y}}}'
    try:
        subprocess.run(["osascript", "-e", script], capture_output=True, timeout=4)
    except Exception:
        pass


def click_rel(bounds, fx: float, fy: float):
    wx, wy, ww, hh = bounds
    px = int(wx + fx * ww)
    py = int(wy + fy * hh)
    subprocess.run(["cliclick", f"m:{px},{py}", "w:120", f"c:{px},{py}"], check=False)


def drag_rel(bounds, fx0: float, fy0: float, fx1: float, fy1: float):
    wx, wy, ww, hh = bounds
    x0, y0 = int(wx + fx0 * ww), int(wy + fy0 * hh)
    x1, y1 = int(wx + fx1 * ww), int(wy + fy1 * hh)
    subprocess.run(["cliclick", f"dd:{x0},{y0}", "w:120", f"dm:{x1},{y1}", "w:120", f"du:{x1},{y1}"], check=False)


def start_ffmpeg_crop(out_mp4: pathlib.Path, bounds, rel_crop=(0.0, 0.0, 1.0, 1.0), dur: float = 28.0, fps: int = 30):
    wx, wy, ww, hh = bounds
    rx, ry, rw, rh = rel_crop
    # Native display 0 is 2x Retina (2304x1296 logical -> 4608x2592 pixels)
    cx = max(0, int((wx + rx * ww) * 2))
    cy = max(0, int((wy + ry * hh) * 2))
    cw = max(64, int(rw * ww * 2) & ~1)
    ch = max(64, int(rh * hh * 2) & ~1)
    cmd = [
        "ffmpeg", "-y",
        "-f", "avfoundation",
        "-framerate", str(fps),
        "-capture_cursor", "1",
        "-i", "2",
        "-t", f"{dur:.1f}",
        "-vf", f"crop={cw}:{ch}:{cx}:{cy},scale=trunc(iw/2)*2:trunc(ih/2)*2",
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ]
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start_audio(wav_path: pathlib.Path, dur: float):
    if not wav_path or not wav_path.exists():
        return None
    return subprocess.Popen(["afplay", "-t", f"{dur:.1f}", str(wav_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def capture_app(slug: str, app_name: str, audio_wav: pathlib.Path | None, aroll_actions, broll_specs):
    print(f"\n=== Capturing {app_name} ({slug}) ===")
    subprocess.run(["pkill", "-x", app_name], capture_output=True)
    time.sleep(0.5)
    subprocess.run(["open", "-a", app_name], check=True)
    time.sleep(2.5)
    subprocess.run(["osascript", "-e", f'tell application "{app_name}" to activate'], check=False)
    time.sleep(0.6)
    move_window(app_name, 80, 60)
    time.sleep(0.5)
    bounds = get_window_bounds(app_name)
    print(f"  Window bounds: {bounds}")

    # 1. A-Roll (full window, ~28s)
    aroll_mp4 = RAW_DIR / f"{slug}_aroll.mp4"
    aud = start_audio(audio_wav, 30.0) if audio_wav else None
    ff = start_ffmpeg_crop(aroll_mp4, bounds, (0.0, 0.0, 1.0, 1.0), dur=28.0)
    time.sleep(1.5)
    aroll_actions(bounds)
    ff.wait(timeout=45)
    if aud:
        aud.terminate()
        aud.wait(timeout=5)
    print(f"  Saved A-roll: {aroll_mp4.name} ({aroll_mp4.stat().st_size // 1024} KB)")

    # 2. B-Roll macro clips (3 clips x 7s each)
    for idx, (label, rel_crop, action_fn) in enumerate(broll_specs, 1):
        broll_mp4 = RAW_DIR / f"{slug}_broll_{idx}_{label}.mp4"
        aud = start_audio(audio_wav, 8.5) if audio_wav else None
        ff = start_ffmpeg_crop(broll_mp4, bounds, rel_crop, dur=7.0)
        time.sleep(0.8)
        action_fn(bounds)
        ff.wait(timeout=20)
        if aud:
            aud.terminate()
            aud.wait(timeout=5)
        print(f"  Saved B-roll {idx} ({label}): {broll_mp4.name} ({broll_mp4.stat().st_size // 1024} KB)")

    subprocess.run(["pkill", "-x", app_name], capture_output=True)
    time.sleep(0.6)


def tape_echo_aroll(b):
    drag_rel(b, 0.20, 0.21, 0.20, 0.14)  # Speed up
    time.sleep(1.2)
    drag_rel(b, 0.20, 0.21, 0.20, 0.26)  # Speed down
    time.sleep(1.2)
    drag_rel(b, 0.20, 0.21, 0.20, 0.21)  # Back to ~1.0x
    drag_rel(b, 0.32, 0.21, 0.32, 0.15)  # Feedback up
    time.sleep(1.0)
    drag_rel(b, 0.32, 0.33, 0.32, 0.27)  # Head Count up
    time.sleep(1.2)
    click_rel(b, 0.67, 0.54)             # Toggle LOOP HOLD (Erase Defeat)
    time.sleep(1.8)
    click_rel(b, 0.67, 0.54)             # Erase Head back on
    time.sleep(1.0)
    for _ in range(3):                   # Tap tempo
        click_rel(b, 0.59, 0.54)
        time.sleep(0.48)
    click_rel(b, 0.61, 0.585)            # HEADS 6-10 tab
    time.sleep(1.5)
    click_rel(b, 0.76, 0.585)            # HEADS 11-15 tab
    time.sleep(1.5)
    click_rel(b, 0.46, 0.585)            # HEADS 1-5 tab
    time.sleep(1.0)
    drag_rel(b, 0.55, 0.67, 0.60, 0.67)  # Head 1 delay
    time.sleep(1.0)
    drag_rel(b, 0.69, 0.74, 0.74, 0.74)  # Head 2 volume
    time.sleep(1.2)
    click_rel(b, 0.82, 0.54)             # Chorus toggle
    time.sleep(1.5)
    click_rel(b, 0.82, 0.54)
    drag_rel(b, 0.32, 0.80, 0.32, 0.74)  # Tape Hiss / Dolby NR


def phosphor_aroll(b):
    for fx, fy in [(0.54, 0.23), (0.70, 0.23), (0.87, 0.23), (0.87, 0.17), (0.54, 0.17)]:
        click_rel(b, fx, fy)  # Cycle Lissajous, 3D Cube, 3D Torus, Hilbert, Vibe Scene
        time.sleep(2.2)
    for fx in (0.64, 0.77, 0.89, 0.51):
        click_rel(b, fx, 0.30)  # Cycle Worship, Christmas, Rock, Auto
        time.sleep(1.5)
    drag_rel(b, 0.51, 0.46, 0.51, 0.39)  # Morph
    time.sleep(1.2)
    drag_rel(b, 0.64, 0.46, 0.64, 0.39)  # Flow/Drift
    time.sleep(1.2)
    drag_rel(b, 0.77, 0.46, 0.77, 0.40)  # X Ratio
    time.sleep(1.2)
    drag_rel(b, 0.51, 0.67, 0.51, 0.60)  # Phase
    time.sleep(1.2)
    drag_rel(b, 0.65, 0.94, 0.82, 0.94)  # Scope Morph slider


def cosmic_aroll(b):
    click_rel(b, 0.56, 0.16)  # Open algo menu
    time.sleep(0.8)
    click_rel(b, 0.56, 0.32)  # Pick Glide/Haze
    time.sleep(1.6)
    drag_rel(b, 0.08, 0.50, 0.08, 0.43)  # Mix up
    time.sleep(1.2)
    drag_rel(b, 0.32, 0.50, 0.32, 0.43)  # Pitch up
    time.sleep(1.4)
    drag_rel(b, 0.43, 0.50, 0.43, 0.44)  # Spray
    time.sleep(1.2)
    click_rel(b, 0.84, 0.88)             # FREEZE on
    time.sleep(2.2)
    click_rel(b, 0.84, 0.88)             # FREEZE off
    time.sleep(1.0)
    click_rel(b, 0.68, 0.79)             # Looper REC
    time.sleep(2.0)
    click_rel(b, 0.75, 0.79)             # Looper DUB
    time.sleep(1.5)
    click_rel(b, 0.89, 0.79)             # Looper REV
    time.sleep(1.5)
    click_rel(b, 0.76, 0.88)             # TRAILS


def one_ring_aroll(b):
    # Ensure we aren't on CrashErrorBoundary if left over, then walk through Show Mode, cues, Preflight, Settings, AI Assistant
    for fx, fy in [(0.05, 0.14), (0.11, 0.14), (0.17, 0.14), (0.05, 0.19)]:
        click_rel(b, fx, fy)  # Service sections
        time.sleep(1.6)
    click_rel(b, 0.88, 0.07)  # Toggle Show Mode / Show Builder
    time.sleep(3.0)
    click_rel(b, 0.72, 0.07)  # Preflight
    time.sleep(3.0)
    click_rel(b, 0.79, 0.07)  # Settings
    time.sleep(3.0)
    click_rel(b, 0.94, 0.07)  # Back to Show Mode
    time.sleep(2.5)
    click_rel(b, 0.21, 0.07)  # AI Assistant drawer
    time.sleep(2.5)
    click_rel(b, 0.21, 0.07)  # Close drawer


def main():
    import sys
    only = sys.argv[2] if len(sys.argv) >= 3 and sys.argv[1] == "--only" else None
    if only in (None, "tape-echo"):
        capture_app(
            "tape-echo", "Tape Echo", MUS_DIR / "tape_echo_dry.wav",
            tape_echo_aroll,
            [
                ("reels_chamber", (0.39, 0.13, 0.60, 0.36), lambda b: (click_rel(b, 0.67, 0.54), time.sleep(2.2), click_rel(b, 0.67, 0.54))),
                ("vu_knobs", (0.01, 0.02, 0.72, 0.42), lambda b: (drag_rel(b, 0.20, 0.21, 0.20, 0.15), time.sleep(1.5), drag_rel(b, 0.32, 0.21, 0.32, 0.16))),
                ("heads_bay", (0.39, 0.50, 0.60, 0.47), lambda b: (click_rel(b, 0.61, 0.585), time.sleep(1.8), click_rel(b, 0.46, 0.585), time.sleep(1.0), drag_rel(b, 0.55, 0.67, 0.62, 0.67))),
            ],
        )
    if only in (None, "phosphor-drift"):
        capture_app(
            "phosphor-drift", "Phosphor Drift", MUS_DIR / "phosphor_drift_dry.wav",
            phosphor_aroll,
            [
                ("crt_scope", (0.02, 0.12, 0.43, 0.82), lambda b: (click_rel(b, 0.54, 0.23), time.sleep(1.8), click_rel(b, 0.70, 0.23), time.sleep(1.8), click_rel(b, 0.87, 0.23))),
                ("silver_knobs", (0.45, 0.13, 0.53, 0.64), lambda b: (drag_rel(b, 0.64, 0.46, 0.64, 0.39), time.sleep(1.5), drag_rel(b, 0.51, 0.67, 0.51, 0.60))),
                ("patch_jacks", (0.45, 0.77, 0.53, 0.21), lambda b: (drag_rel(b, 0.65, 0.94, 0.84, 0.94), time.sleep(1.8), drag_rel(b, 0.84, 0.94, 0.62, 0.94))),
            ],
        )
    if only in (None, "cosmic-rays"):
        capture_app(
            "cosmic-rays", "Cosmic Rays", MUS_DIR / "cosmic_rays_dry.wav",
            cosmic_aroll,
            [
                ("badge_jack", (0.02, 0.04, 0.96, 0.22), lambda b: (click_rel(b, 0.56, 0.16), time.sleep(1.2), click_rel(b, 0.56, 0.26))),
                ("four_scopes", (0.60, 0.22, 0.38, 0.44), lambda b: (drag_rel(b, 0.08, 0.50, 0.08, 0.42), time.sleep(1.5), click_rel(b, 0.84, 0.88))),
                ("looper_knobs", (0.03, 0.42, 0.94, 0.54), lambda b: (click_rel(b, 0.68, 0.79), time.sleep(1.8), click_rel(b, 0.75, 0.79))),
            ],
        )
    if only in (None, "one-ring"):
        capture_app(
            "one-ring", "One Ring", None,
            one_ring_aroll,
            [
                ("program_monitor", (0.72, 0.18, 0.27, 0.56), lambda b: time.sleep(4.5)),
                ("cue_slides", (0.25, 0.10, 0.47, 0.72), lambda b: (click_rel(b, 0.05, 0.14), time.sleep(1.8), click_rel(b, 0.11, 0.14))),
                ("topbar_nav", (0.01, 0.03, 0.98, 0.10), lambda b: (click_rel(b, 0.72, 0.07), time.sleep(1.8), click_rel(b, 0.79, 0.07), time.sleep(1.8), click_rel(b, 0.94, 0.07))),
            ],
        )

    # Restore original plugin audio settings backups
    for name in ("Tape Echo.settings", "Phosphor Drift.settings", "Cosmic Rays.settings"):
        p = pathlib.Path.home() / "Library/Application Support" / name
        bak = p.with_suffix(".settings.bak_media")
        if bak.exists():
            shutil.move(str(bak), str(p))
    print("\nAll A-roll & B-roll footage captured and settings restored!")


if __name__ == "__main__":
    main()
