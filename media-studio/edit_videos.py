#!/usr/bin/env python3
"""Edit 2 vertical 9:16 (1080x1920) TikTok-ready videos per project:
- Exact voiceover duration matching (never cuts off the narrator)
- Narration-synced A-roll & B-roll timelines (every B-roll matches what the narrator is describing)
- Clean PIL-rendered 1080x1920 title cards, top stage banner, and TikTok-safe subtitle pills
- Processed plugin wet audio ducked smoothly under neural voiceover via sidechaincompress
"""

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
        .replace("\u00d7", "x")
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


def get_duration(media_path: pathlib.Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(media_path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def make_vertical_card(out_png: pathlib.Path, bg, accent, eyebrow: str, title: str, subtitle: str):
    im = Image.new("RGB", (1080, 1920), bg)
    dr = ImageDraw.Draw(im)
    dr.rectangle([42, 60, 1038, 1860], outline=accent, width=3)
    f_eye = load_font(30, bold=True)
    f_title = load_font(64, bold=True)
    f_sub = load_font(36, bold=False)

    dr.text((90, 560), clean_glyphs(eyebrow).upper(), fill=accent, font=f_eye)
    y = 630
    for line in wrap_text(dr, title, f_title, 900):
        dr.text((90, y), line, fill=(244, 246, 250), font=f_title)
        y += 80
    y += 28
    for line in wrap_text(dr, subtitle, f_sub, 880):
        dr.text((90, y), line, fill=(190, 200, 214), font=f_sub)
        y += 48
    dr.text((90, 1740), "beechem.dev/very-good", fill=accent, font=load_font(30, bold=True))
    im.save(out_png)


def make_stage_header_overlay(out_png: pathlib.Path, eyebrow: str, title: str, accent):
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    f_title = load_font(28, bold=True)
    lines = wrap_text(dr, title, f_title, 940)[:2]
    box_h = 84 + len(lines) * 34
    dr.rounded_rectangle([40, 120, 1040, 120 + box_h], radius=16, fill=(10, 14, 20, 210), outline=accent + (180,), width=2)
    dr.text((70, 138), clean_glyphs(eyebrow).upper(), fill=accent + (255,), font=load_font(24, bold=True))
    y = 176
    for line in lines:
        dr.text((70, y), line, fill=(244, 246, 250, 255), font=f_title)
        y += 34
    im.save(out_png)


def make_sub_overlay(out_png: pathlib.Path, text: str, accent):
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    font = load_font(36, bold=True)
    lines = wrap_text(dr, text, font, 880)[:3]
    if not lines:
        im.save(out_png)
        return
    box_h = 34 + len(lines) * 46
    # TikTok-safe lower-middle zone (above bottom caption & right action bar)
    y0 = 1520 - box_h // 2
    dr.rounded_rectangle([54, y0, 960, y0 + box_h], radius=18, fill=(10, 14, 20, 222), outline=accent + (200,), width=2)
    cy = y0 + 18
    for line in lines:
        lw = dr.textlength(line, font=font)
        dr.text(((1014 - lw) / 2, cy), line, fill=(250, 250, 252, 255), font=font)
        cy += 46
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


def normalize_vertical_clip(src: pathlib.Path, dst: pathlib.Path, ss: float, dur: float, bg_hex: str):
    src_dur = max(0.5, get_duration(src))
    start = min(ss, max(0.0, src_dur - dur - 0.1))
    # Loop video gently if requested dur exceeds src_dur
    in_args = ["-stream_loop", "-1"] if dur > src_dur - 0.2 else []
    vf = f"scale=1040:1060:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2-40:color={bg_hex},fps=30,format=yuv420p"
    cmd = [
        "ffmpeg", "-y", *in_args, "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(src),
        "-an", "-vf", vf, "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def image_to_clip(img: pathlib.Path, dst: pathlib.Path, dur: float):
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-t", f"{dur:.2f}", "-i", str(img),
        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def build_timeline(slug: str, vid_key: str, body_dur: float):
    """Return list of (src_path, ss, dur) strictly summing to body_dur and synced to SRT narration."""
    b1, b2, b3 = [RAW / f"{slug}_broll_{i+1}_{lbl}.mp4" for i, lbl in enumerate(THEMES[slug]["brolls"])]
    aroll = RAW / f"{slug}_aroll.mp4"

    if slug == "tape-echo" and vid_key == "video_1":
        # 0-5.2 chamber/waveform, 5.2-12.2 erase/heads, 12.2-19.3 speed/tap/brake, 19.3-24.7 chorus/reverb/VU, 24.7-end full
        plan = [(b1, 0.5, 5.2), (b3, 0.4, 7.0), (aroll, 3.0, 7.1), (b2, 0.5, 5.4), (aroll, 18.0, 0.0)]
    elif slug == "tape-echo" and vid_key == "video_2":
        # 0-5.9 reels/meters/knobs, 5.9-10.8 erase/chorus/VU, 10.8-end tap/heads/reverb
        plan = [(b1, 0.5, 3.0), (b2, 0.5, 2.9), (b1, 2.0, 2.5), (b2, 2.0, 2.4), (b3, 0.5, 3.2), (aroll, 12.0, 0.0)]
    elif slug == "phosphor-drift" and vid_key == "video_1":
        # 0-4.5 intro UI, 4.5-11.7 X-Y CRT shapes, 11.7-17.4 Morph/Mod knobs, 17.4-end jacks/morph slider/panel
        plan = [(aroll, 0.5, 4.5), (b1, 0.5, 7.2), (b2, 0.5, 5.7), (b3, 0.5, 5.0), (aroll, 15.0, 0.0)]
    elif slug == "phosphor-drift" and vid_key == "video_2":
        # 0-7.6 green phosphor + silver knobs, 7.6-end phase/morph/scatter
        plan = [(b1, 0.5, 4.0), (b2, 0.5, 3.6), (b3, 0.5, 4.0), (b1, 2.0, 0.0)]
    elif slug == "cosmic-rays" and vid_key == "video_1":
        # 0-4.8 intro, 4.8-16.8 11 algos, 16.8-23.0 4 scopes, 23.0-31.2 phrase looper, 31.2-end reverb/badge
        plan = [(aroll, 0.5, 4.8), (b1, 0.5, 4.5), (aroll, 5.0, 7.5), (b2, 0.5, 6.2), (b3, 0.5, 8.2), (b1, 1.0, 0.0)]
    elif slug == "cosmic-rays" and vid_key == "video_2":
        # 0-4.5 brushed steel, 4.5-9.6 meters/scopes, 9.6-14.5 looper, 14.5-end phosphor jack/badge
        plan = [(aroll, 0.5, 4.5), (b2, 0.5, 5.1), (b3, 0.5, 4.9), (b1, 0.5, 0.0)]
    elif slug == "one-ring" and vid_key == "video_1":
        # 0-10.2 Show Mode, 10.2-17.0 Program Monitor, 17.0-23.0 Cue/Slides, 23.0-end Topbar/Remote
        plan = [(aroll, 0.5, 10.2), (b1, 0.5, 6.8), (b2, 0.5, 6.0), (b3, 0.5, 0.0)]
    else:  # one-ring video_2
        # 0-4.6 pulse, 4.6-9.9 live switcher/monitor, 9.9-14.0 topbar/lock, 14.0-end cue/slides
        plan = [(aroll, 0.5, 4.6), (b1, 0.5, 5.3), (b3, 0.5, 4.1), (b2, 0.5, 0.0)]

    used = sum(d for _, _, d in plan[:-1])
    last_src, last_ss, _ = plan[-1]
    rem = max(1.5, body_dur - used)
    plan[-1] = (last_src, last_ss, rem)
    return plan


def edit_one(slug: str, vid_key: str, script_data: dict):
    theme = THEMES[slug]
    bg = theme["bg"]
    accent = theme["accent"]
    bg_hex = f"#{bg[0]:02x}{bg[1]:02x}{bg[2]:02x}"
    vo_mp3 = VO / f"{slug}_{vid_key}.mp3"
    vo_srt = VO / f"{slug}_{vid_key}.srt"
    music_wav = AUDIO_MAP[slug]
    out_mp4 = EDITED / f"{slug}_{vid_key}.mp4"

    vo_dur = get_duration(vo_mp3)
    intro_dur = 2.0
    body_dur = max(vo_dur + 0.7, 14.0)
    outro_dur = 2.4
    total_dur = intro_dur + body_dur + outro_dur

    work = TMP / f"{slug}_{vid_key}_v916"
    work.mkdir(parents=True, exist_ok=True)

    intro_png = work / "intro.png"
    outro_png = work / "outro.png"
    header_png = work / "header.png"
    make_vertical_card(intro_png, bg, accent, theme["name"], script_data["title"], script_data["hook"])
    make_vertical_card(outro_png, bg, accent, theme["name"], "Free & Open Source", "Download AU / VST3 / Standalone & One Ring at beechem.dev/very-good")
    make_stage_header_overlay(header_png, theme["name"], script_data["title"], accent)

    segs = []
    p_intro = work / "00_intro.mp4"
    image_to_clip(intro_png, p_intro, intro_dur)
    segs.append(p_intro)

    for idx, (src, ss, d) in enumerate(build_timeline(slug, vid_key, body_dur), 1):
        seg_p = work / f"{idx:02d}_body.mp4"
        normalize_vertical_clip(src, seg_p, ss, d, bg_hex)
        segs.append(seg_p)

    p_outro = work / "99_outro.mp4"
    image_to_clip(outro_png, p_outro, outro_dur)
    segs.append(p_outro)

    concat_txt = work / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{s}'" for s in segs) + "\n", encoding="utf-8")
    base_vid = work / "base.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(base_vid)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    cues = parse_srt(vo_srt)
    inputs = ["-i", str(base_vid), "-i", str(vo_mp3), "-stream_loop", "-1", "-i", str(music_wav), "-i", str(header_png)]
    filter_parts = []
    # Overlay stage header during body only
    filter_parts.append(f"[0:v][3:v]overlay=0:0:enable='between(t,{intro_dur:.2f},{intro_dur + body_dur:.2f})'[vh]")
    v_cur = "[vh]"
    vo_delay_ms = int(intro_dur * 1000)

    for idx, (t0, t1, txt) in enumerate(cues[:18]):
        sub_png = work / f"sub_{idx}.png"
        make_sub_overlay(sub_png, txt, accent)
        in_idx = 4 + idx
        inputs += ["-i", str(sub_png)]
        v_next = f"[v{idx}]"
        s_t = t0 + intro_dur
        e_t = t1 + intro_dur
        filter_parts.append(f"{v_cur}[{in_idx}:v]overlay=0:0:enable='between(t,{s_t:.2f},{e_t:.2f})'{v_next}")
        v_cur = v_next

    fade_st = max(1.0, total_dur - 1.2)
    filter_parts.append(f"[1:a]adelay={vo_delay_ms}|{vo_delay_ms},apad=whole_dur={total_dur:.2f},volume=1.18,asplit=2[vo_main][vo_sc]")
    filter_parts.append(f"[2:a]atrim=0:{total_dur:.2f},afade=t=out:st={fade_st:.2f}:d=1.1,volume=0.82[mus_in]")
    filter_parts.append("[mus_in][vo_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=350[mus_duck]")
    filter_parts.append("[vo_main][mus_duck]amix=inputs=2:duration=first:normalize=0[aout]")

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", v_cur, "-map", "[aout]",
        "-t", f"{total_dur:.2f}",
        "-c:v", "libx264", "-profile:v", "main", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Edited 9:16 {out_mp4.name} ({total_dur:.1f}s, VO={vo_dur:.1f}s, {out_mp4.stat().st_size // 1024} KB)")


def main():
    scripts = json.loads(SCRIPTS.read_text(encoding="utf-8"))
    for slug in ("tape-echo", "phosphor-drift", "cosmic-rays", "one-ring"):
        for vid_key in ("video_1", "video_2"):
            edit_one(slug, vid_key, scripts[slug][vid_key])
    print("All 8 vertical TikTok videos rendered successfully!")


if __name__ == "__main__":
    main()
