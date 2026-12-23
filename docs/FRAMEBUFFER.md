# rEVOluTion — Framebuffer Guide

How to render pixels directly on the TI-84 Evo display, bypassing `ti_draw` entirely.

---

## How the display works

The Evo's LCD is a **320×240 ST7789 panel** driven by a **PL111 LCDC** (LCD Controller). The LCDC uses DMA to continuously read pixel data from a framebuffer in SRAM and push it to the display over a parallel RGB interface. SPI is only used for panel configuration, not pixel data.

```
Python bytearray  ──►  LCDC DMA  ──►  ST7789 panel
     (SRAM)            (reads UPBASE)     (display)
```

The LCDC's **UPBASE register** (at `0x40004010`) tells the DMA where to read pixels from. By default, it points to the firmware's own framebuffer (at `0x20048000`). We can't write to that buffer directly (MPC bus-level protection silently discards writes). But we CAN:

1. Allocate our own bytearray in Python
2. Write pixel data into it
3. Redirect UPBASE to point to our buffer

The LCDC then reads from our buffer instead — we own the display.

---

## Pixel format

| Property | Value |
|----------|-------|
| Color format | **RGB565** — 16 bits (2 bytes) per pixel |
| Byte order | Little-endian |
| Layout | **Column-major** (portrait orientation) |
| Screen size | 320 columns × 240 rows |
| Full buffer size | 320 × 240 × 2 = 153,600 bytes |

### Column-major layout

The buffer is NOT arranged row by row. Each **column** is stored contiguously:

```
Column 0: pixels (0,0), (0,1), (0,2), ... (0,239)  — 480 bytes
Column 1: pixels (1,0), (1,1), (1,2), ... (1,239)  — 480 bytes
...
Column 319: pixels (319,0) ... (319,239)             — 480 bytes
```

**Pixel address formula:**
```
pixel(x, y) = base + x * 480 + y * 2
```

Where `base` is the buffer's start address in SRAM, `x` is the column (0–319), `y` is the row (0–239).

### RGB565 color encoding

```
Bit layout: RRRRR GGGGGG BBBBB
            15-11  10-5   4-0
```

```python
def rgb565(r, g, b):
    """Convert 8-bit RGB to 16-bit RGB565"""
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

# Common colors
BLACK  = 0x0000
WHITE  = 0xFFFF
RED    = 0xF800
GREEN  = 0x07E0
BLUE   = 0x001F
YELLOW = 0xFFE0
CYAN   = 0x07FF
PURPLE = 0xF81F
ORANGE = 0xFD20
```

---

## API Reference

These functions are in the `_R` module (rEViVE runtime). Import with `import _R`.

### `_R.fb_start(buf, center=True)`

Redirect the display to your buffer.

```python
_R.fb_start(buf, center=True)
```

**Parameters:**
- `buf` — A `bytearray` to use as the framebuffer. Its length determines how many columns are shown: `width = len(buf) // 480`.
- `center` — If `True` (default), the buffer is centered on the 320-column display. Columns outside the buffer show neighboring SRAM data (usually noise/garbage on the edges).

**Returns:** The buffer's SRAM address (useful for native code).

**What it does internally:**
1. Finds the buffer's physical SRAM address via `_R.sram_addr()`
2. Saves the original UPBASE value
3. Writes the buffer's address (adjusted for centering) into LCDC UPBASE
4. The DMA immediately starts reading from your buffer

### `_R.fb_stop()`

Restore the original display.

```python
_R.fb_stop()
```

Writes the saved original UPBASE value back to the LCDC register. The firmware's normal display resumes. **Always call this when done** — if you don't, the display stays pointed at your buffer, which gets freed when your program exits, causing display corruption.

### `_R.sram_addr(buf)`

Get the physical SRAM address of a Python bytearray's data.

```python
addr = _R.sram_addr(buf)
```

Reads the `items` pointer at offset +12 of the bytearray's internal MicroPython object structure. This is the address where the actual data bytes live in SRAM.

---

## Buffer allocation

The Python heap can't allocate the full 153,600 bytes for a 320×240 buffer. The maximum contiguous allocation is ~115,200 bytes. Use a fallback chain:

```python
import gc

gc.collect()  # or _R.safe_gc() if jailbreak active

for w in (240, 160, 80):
    try:
        buf = bytearray(w * 480)  # 480 bytes per column (240 rows × 2 bytes)
        break
    except MemoryError:
        gc.collect()
else:
    raise MemoryError("Cannot allocate framebuffer")

WIDTH = len(buf) // 480
```

| Width | Buffer size | Notes |
|-------|------------|-------|
| 240 | 115,200 B | Best case. 240 columns centered, 40px border each side |
| 160 | 76,800 B | Common. 160 columns centered, 80px border each side |
| 80 | 38,400 B | Minimum usable. 80 columns centered |

The border columns show whatever SRAM data happens to be adjacent to your buffer. This is usually harmless noise.

---

## Writing pixels

### From Python

```python
def put_pixel(buf, x, y, color):
    """Write one pixel to the framebuffer"""
    off = x * 480 + y * 2
    buf[off] = color & 0xFF          # low byte
    buf[off + 1] = (color >> 8) & 0xFF  # high byte

def fill_rect_fb(buf, x, y, w, h, color):
    """Fill a rectangle in the framebuffer"""
    lo = color & 0xFF
    hi = (color >> 8) & 0xFF
    for cx in range(x, x + w):
        base = cx * 480 + y * 2
        for ry in range(h):
            off = base + ry * 2
            buf[off] = lo
            buf[off + 1] = hi

def clear_fb(buf, color=0x0000):
    """Fill entire buffer with one color"""
    lo = color & 0xFF
    hi = (color >> 8) & 0xFF
    for i in range(0, len(buf), 2):
        buf[i] = lo
        buf[i + 1] = hi
```

### From native C code

Native code receives the buffer's SRAM address and can write pixels directly:

```c
// ARM Thumb-2 code running via run()
#include <stdint.h>

void draw(uint8_t *fb, int width) {
    // pixel(x,y) = fb + x*480 + y*2
    for (int x = 0; x < width; x++) {
        for (int y = 0; y < 240; y++) {
            uint16_t *px = (uint16_t *)(fb + x * 480 + y * 2);
            *px = 0xF800;  // red
        }
    }
}
```

The native code can find the buffer address by reading it from the Python bytearray object structure passed via `sram_addr()`.

---

## Animation loop pattern

For animated programs (games, demos), use this pattern:

```python
import _R
import time
from ti_system import get_key
import gc

if not _R.boot():
    raise RuntimeError("rEViVE boot failed")

_R.safe_gc()
gc.enable()  # GC is off after safe_gc — re-enable it

# Allocate buffer
for w in (240, 160, 80):
    try:
        buf = bytearray(w * 480)
        break
    except:
        gc.collect()

W = len(buf) // 480

# Your init code here (clear buffer, set up game state, etc.)

_R.fb_start(buf)
try:
    while True:
        # 1. Check input
        k = get_key(0)
        if k == 45:  # clear = quit
            break

        # 2. Update game state
        # ...

        # 3. Write pixels to buf
        # (the LCDC reads buf continuously — changes appear immediately)
        # ...

        # 4. Sleep to control frame rate
        time.sleep(0.05)  # ~20 FPS
finally:
    _R.fb_stop()
```

**Key points:**
- Call `_R.boot()` first — this fires the jailbreak (3 retries, returns True/False)
- Call `gc.enable()` after `_R.safe_gc()` — it disables GC, and without re-enabling it your program will run out of memory
- Use `get_key(0)` for non-blocking input (returns 0 if no key pressed)
- Write pixels directly to `buf` — the LCDC reads from it continuously via DMA, so changes appear on screen in real time
- Always wrap the loop in `try/finally` to ensure `fb_stop()` runs on exit
- Use `time.sleep()` to control frame rate — without it, the loop runs as fast as Python allows

---

## Complete example: gradient

```python
NAME = "Gradient"
CODE = bytearray(b'\x00\xBF\x70\x47')  # NOP + return

def DRAW():
    import _R
    import gc

    if not _R.boot(): return
    _R.safe_gc()
    gc.enable()

    # Allocate buffer
    for w in (240, 160, 80):
        try:
            buf = bytearray(w * 480)
            break
        except:
            gc.collect()

    W = len(buf) // 480

    # Fill with a red-to-blue gradient
    for x in range(W):
        r = int(31 * (1 - x / W))  # red fades out
        b = int(31 * (x / W))      # blue fades in
        color = (r << 11) | b
        lo = color & 0xFF
        hi = (color >> 8) & 0xFF
        for y in range(240):
            off = x * 480 + y * 2
            buf[off] = lo
            buf[off + 1] = hi

    # Display it
    _R.fb_start(buf)
    from ti_system import wait_key
    wait_key()
    _R.fb_stop()
```

---

## Complete example: Snake (FB version)

```python
NAME = "Snake"
CODE = bytearray(b'\x00\xBF\x70\x47')

def DRAW():
    import _R
    from ti_system import get_key
    import time
    import gc

    if not _R.boot(): return
    _R.safe_gc()
    gc.enable()

    for w in (240, 160, 80):
        try:
            buf = bytearray(w * 480)
            break
        except:
            gc.collect()

    W = len(buf) // 480
    CELL = 10
    GW = W // CELL       # grid width
    GH = 240 // CELL     # grid height

    GREEN = 0x07E0
    RED   = 0xF800
    BLACK = 0x0000

    def px(x, y, c):
        lo = c & 0xFF; hi = (c >> 8) & 0xFF
        off = x * 480 + y * 2
        buf[off] = lo; buf[off+1] = hi

    def block(gx, gy, c):
        sx = gx * CELL; sy = gy * CELL
        for dx in range(CELL):
            for dy in range(CELL):
                px(sx + dx, sy + dy, c)

    # Init
    snake = [(GW // 2, GH // 2)]
    dx, dy = 1, 0
    # LCG random — `random` module may not exist on the Evo
    seed = [37]
    def rng(mx):
        seed[0] = (seed[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return seed[0] % mx
    food = (rng(GW), rng(GH))
    score = 0

    # Clear to black
    for i in range(0, len(buf), 2):
        buf[i] = 0; buf[i+1] = 0

    block(food[0], food[1], RED)
    block(snake[0][0], snake[0][1], GREEN)

    _R.fb_start(buf)

    delay = 0.15
    try:
        while True:
            k = get_key(0)
            if k == 25 and dy != 1:  dx, dy = 0, -1
            elif k == 34 and dy != -1: dx, dy = 0, 1
            elif k == 24 and dx != 1: dx, dy = -1, 0
            elif k == 26 and dx != -1: dx, dy = 1, 0
            elif k == 45: break

            hx, hy = snake[0]
            nx, ny = (hx + dx) % GW, (hy + dy) % GH

            if (nx, ny) in snake:
                break

            snake.insert(0, (nx, ny))
            block(nx, ny, GREEN)

            if (nx, ny) == food:
                score += 1
                food = (rng(GW), rng(GH))
                block(food[0], food[1], RED)
                delay = max(0.05, delay - 0.01)
            else:
                tail = snake.pop()
                block(tail[0], tail[1], BLACK)

            time.sleep(delay)
    finally:
        _R.fb_stop()
```

---

## Important notes

### Always call `_R.fb_stop()`

If your program exits without calling `_R.fb_stop()`, the display stays pointing to your buffer's SRAM address. When the buffer is garbage-collected, the display shows random SRAM data. Use try/finally:

```python
_R.fb_start(buf)
try:
    # your rendering loop
    pass
finally:
    _R.fb_stop()
```

### Memory pressure

The framebuffer takes a large chunk of heap. Call `_R.safe_gc()` before allocating. Keep other allocations minimal during rendering. If you need a large computation buffer alongside the framebuffer, do computation first, free the buffer, then allocate the framebuffer.

### Edge noise

When the buffer is narrower than 320 columns (which it usually is), the LCDC reads neighboring SRAM for the border columns. This shows as noise/static on the left and right edges. The `center=True` parameter in `_R.fb_start` centers the visible content, pushing the noise to the edges.

### `use_buffer()` / `paint_buffer()` don't work

TI's `use_buffer()` returns "Unsupported operation" and `show_draw()` hangs the calculator. These are dead ends — use the UPBASE redirect approach instead.

### Python rendering is slow

Each `buf[offset] = value` call goes through MicroPython's bytecode interpreter. For a full 240×240 screen, that's 115,200 byte writes = ~57,600 pixel writes. At ~10μs per write, that's ~0.5 seconds for a full frame.

For real-time rendering, do the pixel computation in native C (via `run()`) and only use Python for setup and input handling. The native code can fill the buffer at near-hardware speed.

### Firmware display refreshes

The firmware's display refresh can interfere with your rendering if you write to the original framebuffer (0x20048000) instead of your own buffer. The UPBASE redirect avoids this entirely — the LCDC reads from YOUR buffer, and the firmware's refresh writes go to its own buffer (which is no longer displayed).

---

## Hardware reference

| Register | Address | Description |
|----------|---------|-------------|
| LCDC base | 0x40004000 | PL111 LCD Controller |
| UPBASE | 0x40004010 | Upper panel framebuffer base address |
| CONTROL | 0x40004018 | LCD control register |
| Firmware FB | 0x20048000 | Original framebuffer (MPC-protected for writes) |
| SRAM Bank 1 | 0x20000000 | 512 KB (first 64KB Secure) |
| SRAM Bank 2 | 0x20080000 | 512 KB (Non-secure) |
| SRAM Bank 3 | 0x20100000 | 512 KB (Non-secure) |
