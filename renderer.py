"""
HTML animation renderer for chat-video-mcp.
Converts a JSON config into a self-contained animated HTML file.

Supported message types:
  message   - chat bubble with optional reaction, read receipt, typing indicator
  image     - image bubble (path is base64-embedded at render time)
  narration - screenplay-style narrator caption with typewriter effect
  partition - "— 3 months later —" divider with animated lines
  sticker   - large emoji / standalone emoji message
  status    - centered gray label (e.g. "Today at 9:41 AM")
"""

import json
import base64
import copy
import mimetypes
from pathlib import Path

# --- Timing constants (ms) ---
TYPING_SPEED_MS       = 36
TYPING_JITTER_AVG_MS  = 10
CURSOR_PAUSE_MS       = 260
DEFAULT_DELAY_BEFORE  = 380
DEFAULT_DELAY_AFTER   = 860
DEFAULT_TYPING_INDICATOR_MS = 1100
PARTITION_MS          = 1100
STICKER_MS            = 700
STATUS_MS             = 500
START_DELAY_MS        = 600
CAPTION_MS            = 1600
END_BUFFER_MS         = 2200


def _embed_images(config: dict) -> dict:
    """
    Deep-copy config and replace every image item's `path` with an
    inline base64 data URI so the rendered HTML is fully self-contained.
    Raises FileNotFoundError with a helpful message if a path doesn't exist.
    """
    config = copy.deepcopy(config)
    for item in config.get("messages", []):
        if item.get("type") == "image" and "path" in item:
            p = Path(item["path"]).expanduser().resolve()
            if not p.exists():
                raise FileNotFoundError(
                    f"Image not found: {item['path']!r}\n"
                    f"Resolved to: {p}"
                )
            mime = mimetypes.guess_type(str(p))[0] or "image/png"
            b64  = base64.b64encode(p.read_bytes()).decode()
            item["_data_uri"] = f"data:{mime};base64,{b64}"
    return config


def estimate_duration(config: dict) -> int:
    total = START_DELAY_MS
    for item in config.get("messages", []):
        t = item.get("type", "message")
        if t == "message":
            chars = len(item.get("text", "").replace("\\n", "\n").replace("\n", ""))
            total += (
                item.get("typing_delay", 0)
                + item.get("delay_before", DEFAULT_DELAY_BEFORE)
                + chars * (TYPING_SPEED_MS + TYPING_JITTER_AVG_MS)
                + CURSOR_PAUSE_MS
                + item.get("delay_after", DEFAULT_DELAY_AFTER)
            )
            if item.get("reaction"):
                total += 450
        elif t == "image":
            total += item.get("delay_after", DEFAULT_DELAY_AFTER) + 500
        elif t == "narration":
            chars = len(item.get("text", ""))
            total += chars * 22 + item.get("delay_after", 700) + 360
        elif t == "partition":
            total += PARTITION_MS
        elif t == "sticker":
            total += STICKER_MS + item.get("delay_after", DEFAULT_DELAY_AFTER)
        elif t == "status":
            total += STATUS_MS
    if config.get("caption"):
        total += CAPTION_MS
    return total + END_BUFFER_MS


def render_html(config: dict) -> str:
    config  = _embed_images(config)          # inline all image paths as base64
    header  = config.get("header", {})
    name    = header.get("name", "")
    sub     = header.get("subtitle", "")
    caption = config.get("caption", "")
    theme   = config.get("theme", "light")
    cfg_js  = json.dumps(config, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Chat Video</title>
<style>
{_css()}
</style>
</head>
<body>
<div class="header" id="header">
  <div class="dot" id="dot"></div>
  <div class="header-name" id="hname">{name}</div>
  <div class="header-sub"  id="hsub">{sub}</div>
</div>
<div class="chat" id="chat"></div>
<script>
const CFG = {cfg_js};
{_js()}
applyTheme(CFG.theme || 'light');
run();
</script>
</body>
</html>"""


# ── CSS ──────────────────────────────────────────────────────────────────────

def _css() -> str:
    return """
* { margin:0; padding:0; box-sizing:border-box; }

/* Lock body to exactly the viewport — critical for scroll containment.
   Without height:100vh the body grows with content, overflow:hidden on
   .chat never clips anything, and scrollTop has no effect. */
html { height: 100%; overflow: hidden; }
body {
  height: 100vh;
  overflow: hidden;
  font-family: -apple-system, "SF Pro Display", "Helvetica Neue", sans-serif;
  display: flex;
  flex-direction: column;
  transition: background 0.3s;
}

/* ── header ── */
.header {
  padding: 18px 20px 14px;
  text-align: center;
  position: relative;
  flex-shrink: 0;
  border-bottom-width: 1px;
  border-bottom-style: solid;
}
.dot {
  position: absolute; left: 18px; top: 50%;
  transform: translateY(-50%);
  width: 7px; height: 7px; border-radius: 50%;
}
.header-name { font-size: 17px; font-weight: 600; letter-spacing: -0.2px; }
.header-sub  { font-size: 12px; margin-top: 2px; letter-spacing: 0.2px; }

/* ── chat area ── */
.chat {
  flex: 1;
  min-height: 0;           /* flex items default to min-height:auto which lets them
                              grow beyond the parent — this forces true containment */
  overflow: hidden;        /* clips content + allows programmatic scrollTop */
  padding: 20px 16px 30px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

/* ── message row ── */
.msg-row {
  display: flex;
  flex-direction: column;
  opacity: 0;
  transition: opacity 0.2s ease;
  margin-bottom: 3px;
}
.msg-row.show { opacity: 1; }
.msg-row.right { align-items: flex-end; }
.msg-row.left  { align-items: flex-start; }

.sender-label {
  font-size: 10px;
  margin-bottom: 3px;
  padding: 0 4px;
  letter-spacing: 0.3px;
}

/* ── bubble ── */
.bubble {
  max-width: 72%;
  padding: 10px 15px;
  border-radius: 18px;
  font-size: 16px;
  line-height: 1.4;
  word-break: break-word;
  white-space: pre-wrap;
}
.bubble.dark  {
  border-bottom-right-radius: 5px;
}
.bubble.light {
  border-bottom-left-radius: 5px;
}

/* ── read receipt ── */
.read-receipt {
  font-size: 10px;
  margin-top: 3px;
  padding: 0 5px;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.read-receipt.show { opacity: 1; }

/* ── reaction pill ── */
.reaction-wrap {
  display: flex;
}
.msg-row.right .reaction-wrap { justify-content: flex-end; }
.msg-row.left  .reaction-wrap { justify-content: flex-start; }

.reaction-pill {
  font-size: 15px;
  padding: 2px 8px;
  border-radius: 20px;
  border-width: 1px;
  border-style: solid;
  margin-top: 4px;
  opacity: 0;
  transform: scale(0.5) translateY(4px);
  transition: opacity 0.25s ease, transform 0.3s cubic-bezier(0.34,1.56,0.64,1);
  display: inline-block;
  margin-left: 4px;
  margin-right: 4px;
}
.reaction-pill.pop {
  opacity: 1;
  transform: scale(1) translateY(0);
}

/* ── typing indicator ── */
.typing-row {
  display: flex;
  opacity: 0;
  transition: opacity 0.2s ease;
  margin-bottom: 3px;
  flex-direction: column;
}
.typing-row.right { align-items: flex-end; }
.typing-row.left  { align-items: flex-start; }
.typing-row.show  { opacity: 1; }

.typing-bubble {
  padding: 12px 16px;
  border-radius: 18px;
  display: flex;
  gap: 5px;
  align-items: center;
}
.typing-row.left  .typing-bubble { border-bottom-left-radius: 5px; }
.typing-row.right .typing-bubble { border-bottom-right-radius: 5px; }

.typing-dot {
  width: 7px; height: 7px;
  border-radius: 50%;
  animation: tdot 1.3s ease-in-out infinite;
}
.typing-dot:nth-child(2) { animation-delay: 0.18s; }
.typing-dot:nth-child(3) { animation-delay: 0.36s; }

@keyframes tdot {
  0%,55%,100% { transform: translateY(0); opacity: 0.5; }
  27%          { transform: translateY(-5px); opacity: 1; }
}

/* ── partition ── */
.partition-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 14px 0;
  opacity: 0;
  transition: opacity 0.35s ease;
}
.partition-row.show { opacity: 1; }
.partition-line {
  flex: 1;
  height: 1px;
  transform-origin: center;
  transform: scaleX(0);
  transition: transform 0.5s cubic-bezier(0.4,0,0.2,1);
}
.partition-row.show .partition-line { transform: scaleX(1); }
.partition-label {
  font-size: 11px;
  white-space: nowrap;
  letter-spacing: 0.4px;
  font-weight: 500;
}

/* ── sticker ── */
.sticker-row {
  display: flex;
  flex-direction: column;
  opacity: 0;
  transition: opacity 0.2s ease;
  margin-bottom: 4px;
}
.sticker-row.right { align-items: flex-end; }
.sticker-row.left  { align-items: flex-start; }
.sticker-row.show  { opacity: 1; }
.sticker-emoji {
  font-size: 52px;
  line-height: 1;
  transform: scale(0.4) rotate(-8deg);
  transition: transform 0.4s cubic-bezier(0.34,1.56,0.64,1);
}
.sticker-row.show .sticker-emoji { transform: scale(1) rotate(0deg); }

/* ── status label ── */
.status-row {
  text-align: center;
  font-size: 11px;
  letter-spacing: 0.3px;
  margin: 8px 0;
  opacity: 0;
  transition: opacity 0.35s ease;
}
.status-row.show { opacity: 1; }

/* ── cursor ── */
.cursor {
  display: inline-block;
  width: 2px; height: 1em;
  margin-left: 1px;
  vertical-align: text-bottom;
  animation: cblink 0.75s steps(1) infinite;
}
@keyframes cblink { 0%,100%{opacity:1} 50%{opacity:0} }

/* ── caption ── */
.caption-row {
  text-align: center;
  font-size: 12px;
  letter-spacing: 0.3px;
  margin: 20px 8px 0;
  line-height: 1.5;
  opacity: 0;
  transition: opacity 0.5s ease;
}
.caption-row.show { opacity: 1; }

/* ── image bubble ── */
.img-bubble {
  max-width: 72%;
  border-radius: 18px;
  overflow: hidden;
  opacity: 0;
  transform: scale(0.94);
  transition: opacity 0.3s ease, transform 0.35s cubic-bezier(0.34,1.2,0.64,1);
}
.img-bubble.dark  { border-bottom-right-radius: 5px; }
.img-bubble.light { border-bottom-left-radius: 5px; box-shadow: 0 1px 4px rgba(0,0,0,0.12); }
.img-bubble.pop   { opacity: 1; transform: scale(1); }

.chat-img {
  display: block;
  width: 100%;
  max-width: 260px;
  height: auto;
  max-height: 240px;
  object-fit: cover;
}
.img-caption {
  font-size: 12px;
  padding: 5px 12px 8px;
  line-height: 1.35;
}

/* ── narration ── */
.narration-row {
  margin: 14px 4px;
  padding: 9px 14px;
  border-radius: 10px;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.narration-row.show { opacity: 1; }
.narration-text {
  font-style: italic;
  font-size: 12.5px;
  line-height: 1.7;
  text-align: center;
  letter-spacing: 0.15px;
  white-space: pre-wrap;
}
.narration-cursor {
  width: 1.5px;
  opacity: 0.5;
}
"""


# ── JavaScript animation engine ───────────────────────────────────────────────

def _js() -> str:
    return r"""
// ── Themes ──────────────────────────────────────────────────────────────────
const T = {
  light: {
    bg:'#EDEAE6', headerBorder:'#D8D5D0', dot:'#2C2C2E',
    nameFg:'#1C1C1E', subFg:'#9D9A96',
    right:'#1C1C1E', left:'#FFFFFF',
    rightTxt:'#FFFFFF', leftTxt:'#1C1C1E',
    sender:'#B0ADA9', read:'#B0ADA9',
    partLine:'#D8D5D0', partLabel:'#B0ADA9',
    status:'#B0ADA9', caption:'#B0ADA9',
    rxBg:'#F0EDE9', rxBorder:'#E0DDD9',
    typingDot:'#B0ADA9', typingBg:'#FFFFFF',
    leftShadow:'0 1px 2px rgba(0,0,0,0.08)',
    cursor:'#FFFFFF', cursorL:'#1C1C1E',
    narrationFg:'#6E6B67', narrationBg:'rgba(0,0,0,0.04)',
  },
  dark: {
    bg:'#000000', headerBorder:'#2C2C2E', dot:'#EBEBF5',
    nameFg:'#FFFFFF', subFg:'#636366',
    right:'#0A84FF', left:'#2C2C2E',
    rightTxt:'#FFFFFF', leftTxt:'#FFFFFF',
    sender:'#636366', read:'#636366',
    partLine:'#2C2C2E', partLabel:'#636366',
    status:'#636366', caption:'#636366',
    rxBg:'#1C1C1E', rxBorder:'#3A3A3C',
    typingDot:'#8E8E93', typingBg:'#2C2C2E',
    leftShadow:'none',
    cursor:'#FFFFFF', cursorL:'#FFFFFF',
    narrationFg:'#8E8E93', narrationBg:'rgba(255,255,255,0.05)',
  }
};

function applyTheme(name) {
  const t = T[name] || T.light;
  document.body.style.background = t.bg;
  const hdr = document.getElementById('header');
  hdr.style.borderBottomColor = t.headerBorder;
  document.getElementById('dot').style.background  = t.dot;
  document.getElementById('hname').style.color = t.nameFg;
  document.getElementById('hsub').style.color  = t.subFg;
}

// ── Helpers ──────────────────────────────────────────────────────────────────
const chat = document.getElementById('chat');
const sleep = ms => new Promise(r => setTimeout(r, ms));

function getTheme() { return T[CFG.theme] || T.light; }

// ── Scroll engine ─────────────────────────────────────────────────────────────
// Smoothly scrolls `chat` to `targetTop` over `duration` ms (ease-out cubic).
// Called BEFORE an element is made visible so it is always in-frame.
function animateScroll(targetTop, duration) {
  return new Promise(resolve => {
    const from = chat.scrollTop;
    const dist  = targetTop - from;
    if (Math.abs(dist) < 1) { resolve(); return; }
    const t0 = performance.now();
    // Use setTimeout rather than requestAnimationFrame — RAF can be
    // deprioritised or batched in headless / off-screen recording contexts.
    (function tick() {
      const p = Math.min((performance.now() - t0) / duration, 1);
      const e = 1 - Math.pow(1 - p, 3);           // ease-out cubic
      chat.scrollTop = from + dist * e;
      p < 1 ? setTimeout(tick, 13) : resolve();    // ~75 fps ticks
    })();
  });
}

// Ensures `el` (already in DOM, still invisible) is fully visible inside the
// chat container. Scrolls smoothly BEFORE the element is revealed.
// `pad` is extra breathing room below the element (px).
async function ensureVisible(el, pad) {
  pad = pad || 72;
  await sleep(16);                                // one layout frame to settle
  const chatRect = chat.getBoundingClientRect();
  const elRect   = el.getBoundingClientRect();
  const overflow = elRect.bottom + pad - chatRect.bottom;
  if (overflow > 0) {
    await animateScroll(chat.scrollTop + overflow, 260);
  }
}

// ── Typing animation ─────────────────────────────────────────────────────────
async function typeText(el, text, isSender) {
  const t = getTheme();
  const cursor = document.createElement('span');
  cursor.className = 'cursor';
  cursor.style.background = isSender ? t.cursor : t.cursorL;
  el.appendChild(cursor);

  let charCount = 0;
  for (const ch of text) {
    if (ch === '\n') {
      el.insertBefore(document.createElement('br'), cursor);
    } else {
      el.insertBefore(document.createTextNode(ch), cursor);
    }
    await sleep(36 + Math.random() * 14);
    // Check every 12 chars whether the bubble has grown past the fold.
    // getBoundingClientRect is cheap but not free — no need to call every char.
    charCount++;
    if (charCount % 12 === 0) {
      const chatBottom = chat.getBoundingClientRect().bottom;
      const elBottom   = el.getBoundingClientRect().bottom;
      if (elBottom + 32 > chatBottom) {
        await animateScroll(chat.scrollTop + (elBottom + 32 - chatBottom), 180);
      }
    }
  }
  await sleep(260);
  cursor.remove();
}

// ── Typing indicator ─────────────────────────────────────────────────────────
async function showTypingIndicator(side, durationMs) {
  const t = getTheme();
  const isRight = side === 'right';
  const row = document.createElement('div');
  row.className = `typing-row ${side}`;

  const bub = document.createElement('div');
  bub.className = 'typing-bubble';
  bub.style.background = isRight ? t.right : t.typingBg;
  if (!isRight) bub.style.boxShadow = t.leftShadow;

  for (let i = 0; i < 3; i++) {
    const d = document.createElement('div');
    d.className = 'typing-dot';
    d.style.background = isRight ? 'rgba(255,255,255,0.6)' : t.typingDot;
    bub.appendChild(d);
  }
  row.appendChild(bub);
  chat.appendChild(row);
  await ensureVisible(row);
  await sleep(10);
  row.classList.add('show');
  await sleep(durationMs);
  row.style.transition = 'opacity 0.15s ease';
  row.style.opacity = '0';
  await sleep(160);
  row.remove();
}

// ── Message ──────────────────────────────────────────────────────────────────
async function renderMessage(item) {
  const t = getTheme();

  // ── Character lookup ──────────────────────────────────────────────────────
  // If `item.character` is set, resolve side + bubble/text colors from
  // CFG.characters. Explicit item.side / item.bubble_color always win.
  const charCfg  = (CFG.characters || {})[item.character] || {};
  const side     = item.side || charCfg.side || 'left';
  const isRight  = side === 'right';
  const sender   = item.sender || item.character || '';
  // Bubble background: item override → character config → theme default
  const bubbleBg = item.bubble_color || charCfg.bubble
                    || (isRight ? t.right : t.left);
  // Text color: item override → character config → infer from luminance
  const bubbleFg = item.text_color || charCfg.text
                    || (isRight ? t.rightTxt : t.leftTxt);
  // ─────────────────────────────────────────────────────────────────────────

  const typingDelay = item.typing_delay || 0;
  const delayBefore = item.delay_before ?? 380;
  const delayAfter  = item.delay_after  ?? 860;

  if (typingDelay > 0) {
    await showTypingIndicator(side, typingDelay);
  }

  const row = document.createElement('div');
  row.className = `msg-row ${side}`;

  if (sender) {
    const lbl = document.createElement('div');
    lbl.className = 'sender-label';
    lbl.style.color = t.sender;
    lbl.textContent = sender;
    row.appendChild(lbl);
  }

  const bub = document.createElement('div');
  bub.className = `bubble ${isRight ? 'dark' : 'light'}`;
  bub.style.background = bubbleBg;
  bub.style.color      = bubbleFg;
  if (!isRight) bub.style.boxShadow = t.leftShadow;
  row.appendChild(bub);

  // read receipt placeholder
  let readEl = null;
  if (item.read) {
    readEl = document.createElement('div');
    readEl.className = 'read-receipt';
    readEl.style.color = t.read;
    readEl.textContent = typeof item.read === 'string' ? item.read : 'Read';
    row.appendChild(readEl);
  }

  // reaction pill placeholder (appended after bubble later)
  let rxWrap = null;
  if (item.reaction) {
    rxWrap = document.createElement('div');
    rxWrap.className = 'reaction-wrap';
    const pill = document.createElement('div');
    pill.className = 'reaction-pill';
    pill.style.background   = t.rxBg;
    pill.style.borderColor  = t.rxBorder;
    pill.textContent = item.reaction;
    rxWrap.appendChild(pill);
    row.appendChild(rxWrap);
  }

  chat.appendChild(row);
  await ensureVisible(row);       // scroll into view while still invisible
  await sleep(10);
  row.classList.add('show');
  await sleep(delayBefore);

  await typeText(bub, item.text || '', isRight);

  if (readEl) {
    await sleep(200);
    readEl.classList.add('show');
  }

  if (rxWrap) {
    await sleep(300);
    rxWrap.querySelector('.reaction-pill').classList.add('pop');
    await sleep(350);
  }

  await sleep(delayAfter);
}

// ── Partition ────────────────────────────────────────────────────────────────
async function renderPartition(item) {
  const t = getTheme();
  const row = document.createElement('div');
  row.className = 'partition-row';

  const makeBar = () => {
    const bar = document.createElement('div');
    bar.className = 'partition-line';
    bar.style.background = t.partLine;
    return bar;
  };
  const lbl = document.createElement('div');
  lbl.className = 'partition-label';
  lbl.style.color = t.partLabel;
  lbl.textContent = item.label || '';

  row.appendChild(makeBar());
  row.appendChild(lbl);
  row.appendChild(makeBar());
  chat.appendChild(row);
  await ensureVisible(row);
  await sleep(10);
  row.classList.add('show');
  await sleep(900);
}

// ── Sticker / large emoji ────────────────────────────────────────────────────
async function renderSticker(item) {
  const delayAfter = item.delay_after ?? 860;
  const row = document.createElement('div');
  row.className = `sticker-row ${item.side || 'left'}`;

  const em = document.createElement('div');
  em.className = 'sticker-emoji';
  em.textContent = item.emoji || '❓';
  row.appendChild(em);
  chat.appendChild(row);
  await ensureVisible(row);
  await sleep(10);
  row.classList.add('show');
  await sleep(delayAfter);
}

// ── Status label ─────────────────────────────────────────────────────────────
async function renderStatus(item) {
  const t = getTheme();
  const row = document.createElement('div');
  row.className = 'status-row';
  row.style.color = t.status;
  row.textContent = item.text || '';
  chat.appendChild(row);
  await ensureVisible(row);
  await sleep(10);
  row.classList.add('show');
  await sleep(500);
}

// ── Image bubble ─────────────────────────────────────────────────────────────
async function renderImage(item) {
  const t = getTheme();
  const charCfg  = (CFG.characters || {})[item.character] || {};
  const side     = item.side || charCfg.side || 'left';
  const isRight  = side === 'right';
  const sender   = item.sender || item.character || '';
  const delayAfter = item.delay_after ?? 860;

  const row = document.createElement('div');
  row.className = `msg-row ${side}`;
  row.style.opacity = '1';   // row itself is always visible; bubble does its own animation

  if (sender) {
    const lbl = document.createElement('div');
    lbl.className = 'sender-label';
    lbl.style.color = t.sender;
    lbl.textContent = sender;
    row.appendChild(lbl);
  }

  const wrap = document.createElement('div');
  wrap.className = `img-bubble ${isRight ? 'dark' : 'light'}`;

  const img = document.createElement('img');
  img.className = 'chat-img';
  img.src = item._data_uri || '';
  wrap.appendChild(img);

  if (item.caption) {
    const cap = document.createElement('div');
    cap.className = 'img-caption';
    cap.style.background = isRight ? 'rgba(0,0,0,0.15)' : 'rgba(0,0,0,0.04)';
    cap.style.color = isRight ? 'rgba(255,255,255,0.85)' : t.sender;
    cap.textContent = item.caption;
    wrap.appendChild(cap);
  }

  row.appendChild(wrap);
  chat.appendChild(row);

  await ensureVisible(row);
  await sleep(60);
  wrap.classList.add('pop');      // scale + fade in
  await sleep(delayAfter);
}

// ── Narration ────────────────────────────────────────────────────────────────
// Renders a screenplay-style narrator caption — italic, centered, subtle
// background tint, typewriter at reading speed (~18 ms/char).
async function renderNarration(item) {
  const t = getTheme();
  const delayAfter = item.delay_after ?? 700;

  const row = document.createElement('div');
  row.className = 'narration-row';
  row.style.background = t.narrationBg;

  const textEl = document.createElement('div');
  textEl.className = 'narration-text';
  textEl.style.color = t.narrationFg;
  row.appendChild(textEl);
  chat.appendChild(row);

  await ensureVisible(row);
  await sleep(10);
  row.classList.add('show');
  await sleep(120);

  // Typewriter — faster than chat bubbles (18 ms/char, reading speed)
  const cursor = document.createElement('span');
  cursor.className = 'cursor narration-cursor';
  cursor.style.background = t.narrationFg;
  textEl.appendChild(cursor);

  let charCount = 0;
  for (const ch of (item.text || '')) {
    if (ch === '\n') {
      textEl.insertBefore(document.createElement('br'), cursor);
    } else {
      textEl.insertBefore(document.createTextNode(ch), cursor);
    }
    await sleep(18 + Math.random() * 8);
    charCount++;
    if (charCount % 16 === 0) {
      const chatBottom = chat.getBoundingClientRect().bottom;
      const elBottom   = textEl.getBoundingClientRect().bottom;
      if (elBottom + 28 > chatBottom) {
        await animateScroll(chat.scrollTop + (elBottom + 28 - chatBottom), 160);
      }
    }
  }
  await sleep(240);
  cursor.remove();
  await sleep(delayAfter);
}

// ── Caption ───────────────────────────────────────────────────────────────────
async function renderCaption(text) {
  const t = getTheme();
  const row = document.createElement('div');
  row.className = 'caption-row';
  row.style.color = t.caption;
  row.textContent = text;
  chat.appendChild(row);
  await ensureVisible(row);
  await sleep(50);
  row.classList.add('show');
}

// ── Main ──────────────────────────────────────────────────────────────────────
async function run() {
  await sleep(CFG.start_delay ?? 600);

  for (const item of (CFG.messages || [])) {
    const type = item.type || 'message';
    if      (type === 'message')   await renderMessage(item);
    else if (type === 'image')     await renderImage(item);
    else if (type === 'narration') await renderNarration(item);
    else if (type === 'partition') await renderPartition(item);
    else if (type === 'sticker')   await renderSticker(item);
    else if (type === 'status')    await renderStatus(item);
  }

  if (CFG.caption) {
    await sleep(200);
    await renderCaption(CFG.caption);
  }
}
"""
