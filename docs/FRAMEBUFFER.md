# Direct Framebuffer Rendering

ti_draw is fine for menus and text, but for real graphics — games, animation,
full-color scenes — you want to write pixels directly. rEVOluTion lets you take
over the display and render pixel-by-pixel.

> **This is advanced.** Read [GETTING_STARTED.md](GETTING_STARTED.md) and
> [CREATEUI.md](CREATEUI.md) first. Direct framebuffer work uses the jailbreak's
> arbitrary-write to repoint the display hardware — if you don't restore it on
> exit, the screen freezes until reboot. Always use `try/finally` (shown below).

## How the display works

- The panel is a **320×240 LCD, RGB565, column-major** (portrait orientation).
- Pipeline: an SRAM framebuffer → the **PL111 LCD controller** (DMA via parallel
  RGB) → an **ST7789 panel**. SPI only configures the panel; it carries no pixels.
- The LCDC reads its framebuffer start address from the **UPBASE register at
  `0x40004010`**. ti_draw's own framebuffer lives at `0x20048000`.

## Why you can't just write ti_draw's framebuffer

You can *read* ti_draw's framebuffer with the jailbreak's arbitrary read/write,
and writes to it even read back correctly — but they **never appear on screen.**
Bus-level MPC protection silently discards those writes on cache flush. (The
Cortex-M33's MPU is disabled here; protection is at the bus, not the CPU.)

The way around it: don't fight the protected buffer — **give the LCD a different
one.**

## The approach: UPBASE redirect

1. Allocate your own `bytearray` on the Python heap (ordinary, writable memory).
2. Fill it with pixels.
3. Point the LCDC's UPBASE register at your buffer — the display now scans *your*
   memory.
4. Restore the original UPBASE when you're done.

## Memory limits (read this before sizing a buffer)

The Python heap's **max contiguous allocation is ~115,200 bytes.** A full
320×240 framebuffer is 153,600 bytes and **won't fit.** So:

- **Full height is always 240 rows.** You trade off *width*.
- Practical maximum: **240 columns × 240 rows = 115,200 bytes.**
- A comfortable, safe choice: **160 columns (76,800 bytes).**

## Buffer layout

Column-major, 2 bytes per pixel, **480 bytes per column** (240 rows × 2 — fixed
by the panel, even if your buffer is narrower than 320):

```
pixel (x, y) offset = x * 480 + y * 2        # x = column, y = row 0..239
```

```python
STRIDE = 480                     # bytes per column -- fixed by the panel
W = 160                          # columns you render (W * STRIDE <= ~115200)
buf = bytearray(W * STRIDE)

def rgb565(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)

def px(x, y, color):             # x: 0..W-1   y: 0..239
    off = x * STRIDE + y * 2
    buf[off]     = color & 0xFF          # low byte
    buf[off + 1] = (color >> 8) & 0xFF   # high byte
```

## Rendering pattern

```python
from ti_system import wait_key
from A import fb_start, fb_stop   # rEVOluTion's framebuffer helpers

# --- draw a red -> green gradient across the width ---
for x in range(W):
    c = rgb565(255 - x * 255 // W, x * 255 // W, 0)
    for y in range(240):
        px(x, y, c)

# --- show it, then ALWAYS restore the display ---
try:
    fb_start(buf)     # point the LCD DMA at your buffer
    wait_key()
finally:
    fb_stop()         # restore the normal framebuffer -- never skip this
```

## Centering a narrow buffer

If your buffer is narrower than 320 columns, the LCD reads your `W` columns and
then keeps reading into neighboring SRAM for the rest of the row — so the extra
columns show garbage. To center a 240-wide buffer in the 320-wide panel, offset
UPBASE by `-40 * 480` (40 = (320−240)/2). In general, shift by
`-((320 − W) // 2) * 480`. The outer columns still show whatever SRAM sits
there, so either center-and-ignore the edges or blank them.

## Performance notes

- Filling pixel-by-pixel in Python is slow — precompute, and minimize per-pixel
  work inside the inner loop.
- Call `gc.collect()` between frames; large buffers plus temporaries get tight
  fast.
- For moving graphics, keep one buffer and overwrite it each frame rather than
  reallocating.

## See Also

- [CREATEUI.md](CREATEUI.md) — the ti_draw API and the program contract
- [GETTING_STARTED.md](GETTING_STARTED.md) — your first program
- [examples/](../examples/) — `G.py` (Snake) renders through the framebuffer
