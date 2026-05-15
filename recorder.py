"""
Records an HTML animation file to MP4 using Playwright + ffmpeg.
"""

import subprocess
import tempfile
import os
from pathlib import Path


def record_video(html_path: str, output_mp4: str, duration_ms: int,
                 width: int = 390, height: int = 844) -> str:
    """
    Open html_path in a headless Chromium, record for duration_ms ms,
    convert the resulting webm to H.264 MP4, return output_mp4 path.
    """
    from playwright.sync_api import sync_playwright

    out_dir = str(Path(output_mp4).parent)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": width, "height": height},
            record_video_dir=out_dir,
            record_video_size={"width": width, "height": height},
        )
        page = context.new_page()
        page.goto(f"file://{html_path}")
        page.wait_for_timeout(duration_ms)
        context.close()
        browser.close()

    # Find the newest .webm in out_dir
    webm_files = sorted(
        Path(out_dir).glob("*.webm"),
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )
    if not webm_files:
        raise RuntimeError("Playwright produced no webm file.")
    webm = webm_files[0]

    # Convert to H.264 MP4 (LinkedIn-compatible)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(webm),
            "-vf", f"scale={width}:{height}",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "slow",
            "-crf", "18",
            output_mp4,
        ],
        check=True,
        capture_output=True,
    )
    webm.unlink()
    return output_mp4
