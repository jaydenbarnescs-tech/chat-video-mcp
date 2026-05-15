#!/usr/bin/env python3.12
"""
Run any example config and render it to MP4.

Usage:
  python3.12 examples/run.py examples/01_basic_dialogue.json
  python3.12 examples/run.py examples/06_dark_theme.json ~/Desktop/output.mp4
"""

import sys
import os
import json
import tempfile
from pathlib import Path

# Add parent directory to path so we can import renderer/recorder
sys.path.insert(0, str(Path(__file__).parent.parent))

from renderer import render_html, estimate_duration
from recorder import record_video


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nAvailable examples:")
        for f in sorted(Path(__file__).parent.glob("*.json")):
            config = json.loads(f.read_text())
            desc = config.get("_description", "")
            features = ", ".join(config.get("_features", []))
            print(f"  {f.name}")
            print(f"    {desc}")
            if features:
                print(f"    Features: {features}")
        sys.exit(0)

    config_path = Path(sys.argv[1])
    if not config_path.exists():
        print(f"Error: file not found: {config_path}")
        sys.exit(1)

    config = json.loads(config_path.read_text())

    # Strip internal _keys before passing to renderer
    clean = {k: v for k, v in config.items() if not k.startswith("_")}

    # Output path
    if len(sys.argv) >= 3:
        out = sys.argv[2]
    else:
        out_dir = Path.home() / "Movies" / "chat-videos"
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = config_path.stem
        out = str(out_dir / f"{stem}.mp4")

    duration = estimate_duration(clean)
    print(f"Config:    {config_path.name}")
    print(f"Duration:  ~{duration/1000:.1f}s")
    print(f"Output:    {out}")
    print()

    html = render_html(clean)
    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
        f.write(html)
        html_path = f.name

    try:
        print("Recording...")
        record_video(html_path, out, duration)
    finally:
        os.unlink(html_path)

    print(f"Done → {out}")


if __name__ == "__main__":
    main()
