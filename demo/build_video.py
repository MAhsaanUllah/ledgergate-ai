"""Compose the final demo video: intro card + speed-adjusted screencast + outro card.

Reads demo/raw/session.webm and demo/raw/timing.json, writes:
    docs/demo.mp4           1920x1080 H.264, ~30 fps
    docs/demo_preview.gif   looping preview for the README
    docs/demo_poster.png    poster frame (already captured by record_demo.py)

Usage: python demo/build_video.py
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "demo" / "raw"
DOCS = ROOT / "docs"
OUT_MP4 = DOCS / "demo.mp4"
OUT_GIF = DOCS / "demo_preview.gif"

# Video frame 0 lags the wall-clock "start" mark by ~0.65 s (browser launch).
LEAD = 0.522
INTRO_SECONDS = 3.2
OUTRO_SECONDS = 4.6
XFADE = 0.5


def run(args: list[str]) -> None:
    print(" ".join(args[:6]), "...")
    subprocess.run(args, check=True)


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    )
    return float(out.strip())


def main() -> None:
    timing = json.loads((RAW / "timing.json").read_text(encoding="utf-8"))
    total = probe_duration(RAW / "session.webm")

    def t(mark: str) -> float:
        return round(timing[mark] - LEAD, 3)

    segments = [
        (0.0, t("upload_start"), 1.0),
        (t("upload_start"), t("upload_end"), 5.0),
        (t("upload_end"), t("drawer_open"), 1.0),
        (t("drawer_open"), t("approved"), 1.0),
        (t("approved"), t("csv"), 1.3),
        (t("csv"), t("connections"), 1.2),
        (t("connections"), t("mcp"), 1.2),
        (t("mcp"), total, 1.0),
    ]

    # --- body: crop, time-warp, concat, upscale -----------------------------------
    filters = ["[0:v]crop=1440:810:0:0,fps=30,format=yuv420p[base]"]
    labels = []
    for i, (start, end, speed) in enumerate(segments):
        setpts = "PTS-STARTPTS" if speed == 1.0 else f"(PTS-STARTPTS)/{speed}"
        filters.append(f"[base]trim=start={start}:end={end},setpts={setpts}[v{i}]")
        labels.append(f"[v{i}]")
    filters.append("".join(labels) + f"concat=n={len(segments)}:v=1:a=0[body]")
    filters.append("[body]scale=1920:1080:flags=lanczos[vout]")

    body = RAW / "body.mp4"
    run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(RAW / "session.webm"),
            "-filter_complex", ";".join(filters), "-map", "[vout]",
            "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-an", str(body),
        ]
    )

    # --- cards as clips -----------------------------------------------------------
    for name, seconds in (("intro", INTRO_SECONDS), ("outro", OUTRO_SECONDS)):
        run(
            [
                "ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{seconds}",
                "-i", str(RAW / f"{name}.png"), "-vf", "fps=30,format=yuv420p",
                "-c:v", "libx264", "-crf", "18", "-preset", "slow",
                "-pix_fmt", "yuv420p", str(RAW / f"{name}.mp4"),
            ]
        )

    # --- final: crossfade intro -> body -> outro ----------------------------------
    body_dur = probe_duration(body)
    first = INTRO_SECONDS + body_dur - XFADE
    run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(RAW / "intro.mp4"), "-i", str(body), "-i", str(RAW / "outro.mp4"),
            "-filter_complex",
            f"[0:v]settb=AVTB,fps=30[i];[1:v]settb=AVTB,fps=30[b];[2:v]settb=AVTB,fps=30[o];"
            f"[i][b]xfade=transition=fade:duration={XFADE}:offset={INTRO_SECONDS - XFADE:.3f}[x1];"
            f"[x1][o]xfade=transition=fade:duration={XFADE}:offset={first:.3f}[vout]",
            "-map", "[vout]", "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(OUT_MP4),
        ]
    )

    # --- README preview GIF -------------------------------------------------------
    gif_start, gif_len = 22.0, 40.0
    run(
        [
            "ffmpeg", "-y", "-v", "error", "-ss", f"{gif_start}", "-t", f"{gif_len}",
            "-i", str(OUT_MP4),
            "-vf", "fps=10,scale=900:-1:flags=lanczos,split[a][b];"
                   "[a]palettegen=max_colors=160[p];[b][p]paletteuse=dither=sierra2_4a",
            "-loop", "0", str(OUT_GIF),
        ]
    )

    print(f"video : {OUT_MP4}  {OUT_MP4.stat().st_size / 1e6:.1f} MB  {probe_duration(OUT_MP4):.1f}s")
    print(f"gif   : {OUT_GIF}  {OUT_GIF.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
