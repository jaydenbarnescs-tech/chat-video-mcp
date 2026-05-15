# chat-video-mcp

An MCP server that generates animated iMessage-style conversation videos from a JSON config. Pass in a script — get back a LinkedIn-ready MP4.

Built with Python + Playwright + ffmpeg. Runs locally.

---

## What it does

- Animates chat bubbles with a realistic typing effect
- Supports multiple named characters with custom bubble colors
- Screenplay-style narration captions with typewriter effect
- Image bubbles (base64-embedded, self-contained)
- Reactions, read receipts, typing indicators, section dividers, stickers
- Smooth viewport scroll — nothing ever falls off screen
- Outputs H.264 MP4 at 390×844 (portrait, LinkedIn-ready)

---

## Requirements

- Python 3.12+
- `pip install mcp playwright` (+ `playwright install chromium`)
- `ffmpeg`

---

## MCP Setup

Add to your `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "chat-video-mcp": {
      "command": "python3.12",
      "args": ["/path/to/chat-video-mcp/server.py"]
    }
  }
}
```

Then restart Claude. Two tools become available:

| Tool | Description |
|---|---|
| `generate_chat_video` | Records and returns path to `.mp4` |
| `preview_chat_html` | Renders HTML only (fast preview) |

---

## Examples

Six ready-to-run configs in `examples/`. Run any with:

```bash
python3.12 examples/run.py examples/01_basic_dialogue.json
```

| Example | Features |
|---|---|
| `01_basic_dialogue.json` | message, partition, caption |
| `02_reactions_receipts_stickers.json` | reaction, read, typing_delay, sticker |
| `03_multi_character.json` | characters map, 4 speakers, narration |
| `04_narration_heavy.json` | narration, partition, documentary style |
| `05_image_bubble.json` | image bubble with caption |
| `06_dark_theme.json` | dark theme, all features |

---

## Quick example

```json
{
  "header": { "name": "Howie", "subtitle": "HQ × Howie / Tokyo" },
  "theme": "light",
  "caption": "I've had this conversation 100+ times.",
  "messages": [
    { "type": "message", "side": "right", "sender": "HQ", "text": "Let's close fast." },
    { "type": "message", "side": "left",  "sender": "Me", "text": "He needs 3 months notice.", "typing_delay": 800 },
    { "type": "message", "side": "right", "sender": "HQ", "text": "HIS WIFE?!", "reaction": "😳" },
    { "type": "partition", "label": "3 months later" },
    { "type": "message", "side": "left",  "sender": "Me", "text": "His wife said no.", "read": true }
  ]
}
```

---

## Message types

### `message`
Standard chat bubble.

```json
{
  "type": "message",
  "side": "right",
  "sender": "HQ",
  "text": "Let's close fast.",
  "typing_delay": 1000,
  "delay_before": 380,
  "delay_after": 860,
  "reaction": "🔥",
  "read": true
}
```

| Field | Default | Description |
|---|---|---|
| `side` | required | `"left"` or `"right"` |
| `sender` | — | Label shown above bubble |
| `text` | `""` | Supports `\n` for line breaks |
| `typing_delay` | `0` | ms of animated dots before bubble appears |
| `delay_before` | `380` | ms pause before typing starts |
| `delay_after` | `860` | ms pause after message is complete |
| `reaction` | — | Emoji pill that pops below the bubble |
| `read` | — | `true` → "Read", or a string e.g. `"2:41 PM"` |
| `character` | — | Shorthand: resolves side + colors from `characters` map |
| `bubble_color` | — | Override bubble hex color |
| `text_color` | — | Override text hex color |

---

### `image`
Displays an image inside a chat bubble. The image is base64-embedded at render time — the file can be deleted afterwards.

```json
{
  "type": "image",
  "character": "Agent",
  "path": "~/Downloads/photo.png",
  "caption": "Here's what I found.",
  "delay_after": 1200
}
```

| Field | Default | Description |
|---|---|---|
| `path` | required | Absolute or `~/...` path to image file |
| `side` / `character` | required | Determines alignment and sender label |
| `caption` | — | Optional text below the image |
| `delay_after` | `860` | ms pause after image appears |

---

### `narration`
Screenplay-style narrator caption. Italic, centered, subtle background tint. Types out faster than chat bubbles (reading speed).

```json
{
  "type": "narration",
  "text": "Meanwhile, the spreadsheet had insufficient permissions.",
  "delay_after": 700
}
```

---

### `partition`
Section divider — lines expand outward from center.

```json
{ "type": "partition", "label": "3 months later" }
```

---

### `sticker`
Large emoji that bounces in.

```json
{ "type": "sticker", "side": "right", "emoji": "😭", "delay_after": 600 }
```

---

### `status`
Centered gray timestamp or label.

```json
{ "type": "status", "text": "Thursday, 4:47 PM" }
```

---

## Multi-character conversations

Define a `characters` map at the top level to assign sides and bubble colors per speaker. Then use `"character": "Name"` on each message instead of `"side"` + `"sender"`.

```json
{
  "characters": {
    "松尾さん": { "side": "left",  "bubble": "#FFFFFF", "text": "#1C1C1E" },
    "Agent":    { "side": "right", "bubble": "#1C1C1E", "text": "#FFFFFF" },
    "Vanessa":  { "side": "right", "bubble": "#5856D6", "text": "#FFFFFF" },
    "Jayden":   { "side": "left",  "bubble": "#E5E5EA", "text": "#1C1C1E" }
  },
  "messages": [
    { "type": "message", "character": "松尾さん", "text": "..." },
    { "type": "message", "character": "Agent",    "text": "..." }
  ]
}
```

---

## Top-level config fields

| Field | Default | Description |
|---|---|---|
| `header.name` | `""` | Bold name in the header |
| `header.subtitle` | `""` | Smaller subtitle line |
| `theme` | `"light"` | `"light"` or `"dark"` |
| `caption` | — | End card text (supports `\n`) |
| `start_delay` | `600` | ms before first message |
| `characters` | `{}` | Character color/side map |
| `messages` | `[]` | Array of message items |

---

## Output

Default output path: `~/Movies/chat-videos/<header.name>.mp4`

- Format: H.264 MP4, `yuv420p`
- Resolution: 390×844 (portrait)
- Quality: CRF 18 (high quality)
