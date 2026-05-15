# AGENTS.md — chat-video-mcp

## Example configs

Ready-to-run JSON examples are in the `examples/` directory.
Run any of them with: `python3.12 examples/run.py examples/<file>.json`

| File | Features demonstrated |
|---|---|
| `01_basic_dialogue.json` | message, partition, caption — minimal starting point |
| `02_reactions_receipts_stickers.json` | reaction, read receipt, typing_delay, sticker, status |
| `03_multi_character.json` | characters map, 4 speakers, narration |
| `04_narration_heavy.json` | narration-heavy, partition, documentary style |
| `05_image_bubble.json` | image bubble with caption (update path before running) |
| `06_dark_theme.json` | dark theme, all features combined |

---

Reference for AI agents using the `chat-video-mcp` MCP server.

---

## What this server does

Generates animated iMessage-style conversation videos from a JSON config string.
Returns the absolute path to a rendered MP4 file (H.264, 390×844, portrait).

Use it when the user wants to create a social media video showing a chat conversation —
dialogue-based storytelling, recruitment stories, culture commentary, product demos, etc.

---

## Available tools

### `generate_chat_video(config_json, output_path?)`

Records the full animation and writes an MP4.

- `config_json` — JSON string (see schema below)
- `output_path` — optional absolute path for the `.mp4`. Defaults to `~/Movies/chat-videos/<name>.mp4`
- Returns: `"✅ Video saved: /path/to/file.mp4  (28.4s)"`

### `preview_chat_html(config_json, output_path?)`

Renders only the HTML animation file. Useful for previewing before committing to a full video render (which takes ~1× realtime).

- Returns: `"✅ HTML preview: /path/to/file.html  (estimated ~28.4s video)"`

---

## JSON config schema

All fields are optional unless marked required.

```json
{
  "header": {
    "name":     "string — bold name in header (e.g. 'Howie')",
    "subtitle": "string — smaller subtitle (e.g. 'HQ × Howie / Tokyo')"
  },
  "theme":       "light | dark  (default: light)",
  "caption":     "string — end-card text shown after last message. Supports \\n.",
  "start_delay": "number — ms before first message (default: 600)",
  "characters":  "object — see Character map below",
  "messages":    "array  — see Message types below"
}
```

---

## Character map

Defines named speakers with a fixed side and bubble color.
Once defined, messages reference them with `"character": "Name"` instead of `"side"` + `"sender"`.

```json
"characters": {
  "SpeakerName": {
    "side":   "left | right",
    "bubble": "#hexcolor — bubble background",
    "text":   "#hexcolor — bubble text color"
  }
}
```

Suggested color pairs:
- Left human: `"bubble": "#FFFFFF", "text": "#1C1C1E"`
- Left alt:   `"bubble": "#E5E5EA", "text": "#1C1C1E"`
- Right AI / dark: `"bubble": "#1C1C1E", "text": "#FFFFFF"`
- Right colored:   `"bubble": "#5856D6", "text": "#FFFFFF"` (purple)
- Right blue:      `"bubble": "#0A84FF", "text": "#FFFFFF"`

---

## Message types

### message

```json
{
  "type": "message",

  // Identity — use either 'character' OR 'side'+'sender', not both
  "character":    "string — key from characters map (resolves side + colors)",
  "side":         "left | right",
  "sender":       "string — label shown above bubble",

  // Content
  "text":         "string — message text. Use \\n for line breaks.",

  // Timing (all in milliseconds)
  "typing_delay": 0,     // animated typing dots shown before bubble appears
  "delay_before": 380,   // pause before typing starts
  "delay_after":  860,   // pause after message is complete

  // Extras
  "reaction":     "string — emoji shown in a pill below the bubble (e.g. '🔥')",
  "read":         "true | 'Read' | '2:41 PM'  — read receipt below bubble",

  // Color overrides (use characters map instead when possible)
  "bubble_color": "#hexcolor",
  "text_color":   "#hexcolor"
}
```

**Timing guidance:**
- `typing_delay: 0` — message appears immediately (sender is fast / decisive)
- `typing_delay: 600–1000` — realistic human hesitation
- `typing_delay: 1200+` — comedic long pause before a punchline
- `delay_after: 500–700` — fast conversation
- `delay_after: 860` — default, comfortable pacing
- `delay_after: 1200+` — let a punchline land

---

### image

Displays a local image file as a chat bubble. The image is base64-embedded at render time — the HTML is self-contained.

```json
{
  "type":    "image",
  "character": "string — or use side + sender",
  "side":    "left | right",
  "sender":  "string",
  "path":    "string — REQUIRED. Absolute path or ~/... to image file (png, jpg, gif, webp)",
  "caption": "string — optional text below the image",
  "delay_after": 1200
}
```

---

### narration

Screenplay-style narrator caption. Italic, centered, subtle gray background tint.
Types out at ~18ms/char (reading speed — faster than chat bubbles).
Use for scene-setting, time jumps, comedic commentary, or voiceover-style context.

```json
{
  "type":       "narration",
  "text":       "string — narrator text. Supports \\n.",
  "delay_after": 700
}
```

---

### partition

Section divider — two horizontal lines expand outward from a centered label.
Use for time jumps, scene changes, or act breaks.

```json
{
  "type":  "partition",
  "label": "string — e.g. '3 months later', 'Meanwhile...', 'Act II'"
}
```

---

### sticker

Large emoji that bounces in with a spring animation.

```json
{
  "type":       "sticker",
  "side":       "left | right",
  "emoji":      "string — single emoji character",
  "delay_after": 600
}
```

Good sticker emojis: 😭 😶 🚪 🍻 🎉 😳 👍 🔥 😅

---

### status

Centered gray label. Use for timestamps, location tags, or meta-context.

```json
{
  "type": "status",
  "text": "string — e.g. 'Thursday, 4:47 PM', 'Still here.', 'LinkedIn DM'"
}
```

---

## Scripting guidance for AI

**Story structure that works well:**
1. `status` — establish time/place
2. 3–6 `message` exchanges — build tension or comedy
3. `partition` or `narration` — time jump or scene break
4. 2–4 more `message` exchanges — payoff
5. `sticker` — visual punchline
6. `caption` — closing line (the "moral")

**What makes a good conversation video:**
- Short messages (1–2 lines max per bubble) — longer ones lose momentum
- Use `typing_delay` on replies that should feel hesitant or considered
- The punchline message should have `delay_after: 1200+` to let it land
- `narration` works well for absurdist commentary or rapid-fire lists
- Keep total runtime under 45 seconds — 25–35s is the sweet spot for LinkedIn

**Character color tips:**
- Left = human / the person in the story
- Right = the other party (boss, HQ, AI, recruiter, etc.)
- If there are 3+ speakers, assign distinct colors — the viewer reads color before text
- Purple (`#5856D6`) reads as "AI" or "tech"
- Dark (`#1C1C1E`) reads as "corporate" or "authority"

**Common patterns:**

Japan work culture:
```
status → setup message → reaction → uncomfortable reply → partition → payoff → sticker → caption
```

Recruiting / hiring:
```
narration → opening message → typing_delay reply → escalating exchange → partition → reversal → caption
```

AI / tech commentary:
```
narration → multi-character exchange → long narration block → resolution → caption
```

---

## Duration estimation

Rough formula per item:
- `message`: `typing_delay + delay_before + (chars × 46ms) + delay_after`
- `narration`: `(chars × 22ms) + delay_after + 360ms`
- `partition`: ~1100ms
- `sticker`: `700ms + delay_after`
- `status`: ~500ms
- `caption` (end card): ~1600ms
- Start delay + end buffer: ~2800ms

Target 25–35s for social media. That's roughly 8–12 message items.
