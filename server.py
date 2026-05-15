#!/usr/bin/env python3.12
"""
chat-video-mcp  —  MCP server that generates animated chat conversation videos.

Tool: generate_chat_video(config_json, output_path?)
  → returns absolute path of the rendered MP4

Run:  python3.12 server.py
"""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from mcp.server.fastmcp import FastMCP
from renderer import render_html, estimate_duration
from recorder import record_video

mcp = FastMCP(
    "chat-video-mcp",
    instructions=(
        "Generates animated iMessage-style conversation videos from a JSON config. "
        "Returns the path to a LinkedIn-ready MP4 file."
    ),
)

DEFAULT_OUTPUT_DIR = Path.home() / "Movies" / "chat-videos"


@mcp.tool()
def generate_chat_video(config_json: str, output_path: str = "") -> str:
    """
    Generate an animated chat conversation video and return the path to the MP4.

    config_json  — JSON string describing the conversation (see schema below).
    output_path  — Optional. Full path for the output .mp4 file.
                   Defaults to ~/Movies/chat-videos/<title>.mp4

    ─── JSON Schema ──────────────────────────────────────────────────────────

    {
      "header": {
        "name":     "Howie",
        "subtitle": "HQ × Howie / Tokyo"
      },
      "theme":   "light" | "dark",          // default: "light"
      "caption": "I've had this conversation 100+ times.",
      "start_delay": 600,                   // ms before first message (default 600)

      "messages": [

        // ── Regular chat bubble ──────────────────────────────────────────
        {
          "type":          "message",
          "side":          "right" | "left",
          "sender":        "HQ",            // label above bubble
          "text":          "Let's close fast.",
          "typing_delay":  1200,            // ms of typing dots before bubble (default 0)
          "delay_before":  400,             // ms pause before typing starts
          "delay_after":   900,             // ms pause after message appears
          "reaction":      "🔥",            // emoji reaction pill below bubble
          "read":          true | "2:41 PM" // read receipt below bubble
        },

        // ── Section divider ──────────────────────────────────────────────
        {
          "type":  "partition",
          "label": "3 months later"
        },

        // ── Large standalone emoji (sticker) ────────────────────────────
        {
          "type":  "sticker",
          "side":  "left",
          "emoji": "😭",
          "delay_after": 900
        },

        // ── Centered status / timestamp label ───────────────────────────
        {
          "type": "status",
          "text": "Today at 9:41 AM"
        }

      ]
    }
    """
    cfg = json.loads(config_json)

    # Resolve output path
    if not output_path:
        DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = cfg.get("header", {}).get("name", "chat").replace(" ", "_")
        output_path = str(DEFAULT_OUTPUT_DIR / f"{safe_name}.mp4")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Render HTML to temp file
    html_str = render_html(cfg)
    with tempfile.NamedTemporaryFile(
        suffix=".html", delete=False, mode="w", encoding="utf-8"
    ) as f:
        f.write(html_str)
        html_path = f.name

    # Estimate duration and record
    duration_ms = estimate_duration(cfg)

    try:
        record_video(html_path, output_path, duration_ms)
    finally:
        os.unlink(html_path)

    return f"✅ Video saved: {output_path}  ({duration_ms/1000:.1f}s)"


@mcp.tool()
def preview_chat_html(config_json: str, output_path: str = "") -> str:
    """
    Render the config to a standalone HTML file (no video recording).
    Useful for previewing the animation before committing to a video render.

    Returns the path to the HTML file.
    """
    cfg = json.loads(config_json)
    if not output_path:
        DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = cfg.get("header", {}).get("name", "chat").replace(" ", "_")
        output_path = str(DEFAULT_OUTPUT_DIR / f"{safe_name}_preview.html")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    html_str = render_html(cfg)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_str)

    estimated_s = estimate_duration(cfg) / 1000
    return f"✅ HTML preview: {output_path}  (estimated ~{estimated_s:.1f}s video)"


if __name__ == "__main__":
    mcp.run()
