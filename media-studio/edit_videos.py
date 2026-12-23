#!/usr/bin/env python3
"""Edit 2 polished 1920x1080 videos (Feature Deep-Dive & B-Roll Showcase)
for each of the 4 Very Good projects using captured A/B roll, processed plugin audio,
Shakespeare's neural voiceover, and PIL-rendered title cards + timed subtitle overlays."""

import json
import pathlib
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path("/Users/evanbeechem/Projects/9_Very-Good/media-studio")
RAW = ROOT / "raw"
MUS = ROOT / "music"
VO = ROOT / "vo"
SCRIPTS = ROOT / "scripts" / "all_scripts.json"
EDITED = ROOT / "edited"
TMP = ROOT / "tmp_edit"
EDITED.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

THEMES = {
    "tape-echo": {"name": "VERY GOOD // TAPE ECHO", "bg": (16, 28, 22), "accent": (235, 168, 52), "brolls": ["reels_chamber", "vu_knobs", "heads_bay"]},
    "phosphor-drift": {"name": "VERY GOOD // PHOSPHOR DRIFT", "bg": (18, 22, 26), "accent": (72, 235, 130), "brolls": ["crt_scope", "silver_knobs", "patch_jacks"]},
    "cosmic-rays": {"name": "VERY GOOD // COSMIC RAYS", "bg": (22, 20, 34), "accent": (165, 138, 255), "brolls": ["badge_jack", "four_scopes", "looper_knobs"]},
    "one-ring": {"name": "VERY GOOD // ONE RING", "bg": (15, 19, 28), "accent": (96, 165, 250), "brolls": ["program_monitor", "cue_slides", "topbar_nav"]},
}

AUDIO_MAP = {
    "tape-echo": MUS / "tape_echo_wet.wav",
    "phosphor-drift": MUS / "phosphor_drift_wet.wav",
    "cosmic-rays": MUS / "cosmic_rays_wet.wav",
    "one-ring": MUS / "one_ring_bed.wav",
}


def load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for c in candidates:
        if pathlib.Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def clean_glyphs(text: str) -> str:
    return (
        text.replace("\u2010", "-")
        .replace("\u2011", "-")
        .replace("\u2012", "-")
        .replace("\u2013", "-")
        .replace("\u2014", " - ")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )


def wrap_text(draw, text: str, font, max_w: int) -> list[str]:
    words = clean_glyphs(text).split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if draw.textlength(test, font=font) <= max_w:
            cur.append(w)
        else:
            if cur:
                lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def make_card(out_png: pathlib.Path, bg, accent, eyebrow: str, title: str, subtitle: str):
    im = Image.new("RGB", (1920, 1080), bg)
    dr = ImageDraw.Draw(im)
    # Subtle studio frame border
    dr.rectangle([48, 48, 1872, 1032], outline=accent, width=3)
    f_eye = load_font(30, bold=True)
    f_title = load_font(68, bold=True)
    f_sub = load_font(36, bold=False)

    dr.text((120, 320), eyebrow.upper(), fill=accent, font=f_eye)
    y = 390
    for line in wrap_text(dr, title, f_title, 1660):
        dr.text((120, y), line, fill=(244, 246, 250), font=f_title)
        y += 84
    y += 24
    for line in wrap_text(dr, subtitle, f_sub, 1640):
        dr.text((120, y), line, fill=(190, 200, 214), font=f_sub)
        y += 48
    dr.text((120, 955), "beechem.dev/very-good", fill=accent, font=load_font(28, bold=True))
    im.save(out_png)


def make_sub_overlay(out_png: pathlib.Path, text: str, accent):
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    font = load_font(38, bold=True)
    lines = wrap_text(dr, text, font, 1520)[:2]
    if not lines:
        im.save(out_png)
        return
    box_h = 34 + len(lines) * 48
    y0 = 1080 - box_h - 46
    dr.rounded_rectangle([160, y0, 1760, y0 + box_h], radius=16, fill=(10, 14, 20, 210), outline=accent + (180,), width=2)
    cy = y0 + 18
    for line in lines:
        lw = dr.textlength(line, font=font)
        dr.text(((1920 - lw) / 2, cy), line, fill=(250, 250, 252, 255), font=font)
        cy += 48
    im.save(out_png)


def parse_srt(srt_path: pathlib.Path) -> list[tuple[float, float, str]]:
    if not srt_path.exists():
        return []
    raw = srt_path.read_text(encoding="utf-8", errors="replace").strip()
    cues = []
    def ts_sec(s: str) -> float:
        h, m, rest = s.strip().split(":")
        sec, ms = rest.replace(".", ",").split(",")
        return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000.0
    for block in re.split(r"\r?\n\r?\n", raw):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        for i, l in enumerate(lines):
            if "-->" in l:
                a, b = l.split("-->", 1)
                txt = " ".join(lines[i + 1 :]).strip()
                if txt:
                    cues.append((ts_sec(a), ts_sec(b), txt))
                break
    return cues


def normalize_clip(src: pathlib.Path, dst: pathlib.Path, ss: float, dur: float, bg_hex: str, zoom: bool = False):
    bg = bg_hex
    if zoom:
        # Smoothly frame macro B-roll on 1920x1080 canvas with gentle scale
        vf = f"scale=1780:980:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color={bg},fps=30,format=yuv420p"
    else:
        vf = f"scale=1840:1010:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color={bg},fps=30,format=yuv420p"
    cmd = [
        "ffmpeg", "-y", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}", "-i", str(src),
        "-an", "-vf", vf, "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def image_to_clip(img: pathlib.Path, dst: pathlib.Path, dur: float):
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-t", f"{dur:.2f}", "-i", str(img),
        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def edit_one(slug: str, vid_key: str, script_data: dict):
    theme = THEMES[slug]
    bg = theme["bg"]
    accent = theme["accent"]
    bg_hex = f"#{bg[0]:02x}{bg[1]:02x}{bg[2]:02x}"
    b1, b2, b3 = [RAW / f"{slug}_broll_{i+1}_{lbl}.mp4" for i, lbl in enumerate(theme["brolls"])]
    aroll = RAW / f"{slug}_aroll.mp4"
    vo_mp3 = VO / f"{slug}_{vid_key}.mp3"
    vo_srt = VO / f"{slug}_{vid_key}.srt"
    music_wav = AUDIO_MAP[slug]
    out_mp4 = EDITED / f"{slug}_{vid_key}.mp4"

    work = TMP / f"{slug}_{vid_key}"
    work.mkdir(parents=True, exist_ok=True)

    intro_png = work / "intro.png"
    outro_png = work / "outro.png"
    make_card(intro_png, bg, accent, theme["name"], script_data["title"], script_data["hook"])
    make_card(outro_png, bg, accent, theme["name"], "Available Now — Free & Open Source", "Download AU / VST3 / Standalone & One Ring at beechem.dev/very-good")

    segs = []
    def add_img_seg(name, png, d):
        p = work / f"{name}.mp4"
        image_to_clip(png, p, d)
        segs.append(p)
    def add_vid_seg(name, src, ss, d, z=False):
        p = work / f"{name}.mp4"
        normalize_clip(src, p, ss, d, bg_hex, zoom=z)
        segs.append(p)

    if vid_key == "video_1":
        # Feature Deep-Dive: Intro (2.4s) -> A-roll (7s) -> B1 (4s) -> A-roll (7s) -> B2 (4s) -> A-roll (6s) -> B3 (4s) -> Outro (2.6s) = 37s
        add_img_seg("00_intro", intro_png, 2.4)
        add_vid_seg("01_ar1", aroll, 0.5, 7.0)
        add_vid_seg("02_b1", b1, 0.5, 4.0, z=True)
        add_vid_seg("03_ar2", aroll, 8.0, 7.0)
        add_vid_seg("04_b2", b2, 0.5, 4.0, z=True)
        add_vid_seg("05_ar3", aroll, 16.0, 6.0)
        add_vid_seg("06_b3", b3, 0.5, 4.0, z=True)
        add_img_seg("07_outro", outro_png, 2.6)
        vo_delay_ms = 2400
    else:
        # B-Roll Showcase: Intro (2.2s) -> B1 (4.5s) -> B2 (4.5s) -> A-roll (5s) -> B3 (4.5s) -> A-roll (4s) -> Outro (2.3s) = 27s
        add_img_seg("00_intro", intro_png, 2.2)
        add_vid_seg("01_b1", b1, 0.4, 4.5, z=True)
        add_vid_seg("02_b2", b2, 0.4, 4.5, z=True)
        add_vid_seg("03_ar1", aroll, 4.0, 5.0)
        add_vid_seg("04_b3", b3, 0.4, 4.5, z=True)
        add_vid_seg("05_ar2", aroll, 18.0, 4.0)
        add_img_seg("06_outro", outro_png, 2.3)
        vo_delay_ms = 2200

    concat_txt = work / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{s}'" for s in segs) + "\n", encoding="utf-8")
    base_vid = work / "base.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(base_vid)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Render timed subtitle PNG overlays (shifted by vo_delay_ms)
    cues = parse_srt(vo_srt)
    inputs = ["-i", str(base_vid), "-i", str(vo_mp3), "-i", str(music_wav)]
    filter_parts = []
    v_cur = "[0:v]"
    vo_offset = vo_delay_ms / 1000.0
    for idx, (t0, t1, txt) in enumerate(cues[:14]):
        sub_png = work / f"sub_{idx}.png"
        make_sub_overlay(sub_png, txt, accent)
        in_idx = 3 + idx
        inputs += ["-i", str(sub_png)]
        v_next = f"[v{idx}]"
        s_t = t0 + vo_offset
        e_t = t1 + vo_offset
        filter_parts.append(f"{v_cur}[{in_idx}:v]overlay=0:0:enable='between(t,{s_t:.2f},{e_t:.2f})'{v_next}")
        v_cur = v_next

    if not filter_parts:
        filter_parts.append("[0:v]copy[vout]")
        v_cur = "[vout]"

    # Audio mix: voiceover delayed to vo_delay_ms + processed music ducked cleanly by voiceover via sidechaincompress
    filter_parts.append(f"[1:a]adelay={vo_delay_ms}|{vo_delay_ms},apad=whole_dur=45,volume=1.15,asplit=2[vo_main][vo_sc]")
    filter_parts.append(f"[2:a]volume=0.82[mus_in]")
    filter_parts.append(f"[mus_in][vo_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=350[mus_duck]")
    filter_parts.append(f"[vo_main][mus_duck]amix=inputs=2:duration=shortest:normalize=0[aout]")

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", v_cur, "-map", "[aout]",
        "-c:v", "libx264", "-profile:v", "main", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Edited {out_mp4.name} ({out_mp4.stat().st_size // 1024} KB)")


def main():
    scripts = json.loads(SCRIPTS.read_text(encoding="utf-8"))
    for slug in ("tape-echo", "phosphor-drift", "cosmic-rays", "one-ring"):
        for vid_key in ("video_1", "video_2"):
            edit_one(slug, vid_key, scripts[slug][vid_key])
    print("All 8 edited videos rendered successfully!")


if __name__ == "__main__":
    main()
