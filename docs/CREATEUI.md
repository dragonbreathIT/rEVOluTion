# rEVOluTion — Python API Reference

Everything you can use when writing programs for the TI-84 Evo (ARM Cortex-M33). This covers TI's built-in modules, the rEVOluTion UI helpers, and practical patterns for working within the calculator's constraints.

---

## Table of Contents

1. [Screen & Drawing (`ti_draw`)](#screen--drawing)
2. [Text Display (`ti_system`)](#text-display)
3. [Keyboard Input](#keyboard-input)
4. [Persistent Storage](#persistent-storage)
5. [Math & Random](#math--random)
6. [Time & Timing](#time--timing)
7. [Memory Management](#memory-management)
8. [UI Helper Functions](#ui-helper-functions)
9. [Program Structure](#program-structure)
10. [Drawing Patterns](#drawing-patterns)
11. [Common Pitfalls](#common-pitfalls)

---

## Screen & Drawing

**Module:** `from ti_draw import *`

The screen is **320×240 pixels**. The usable Python drawing area is roughly **320×210** (the top ~30px is reserved by the system).

### Colors

```python
set_color(r, g, b)       # Set drawing color (0-255 per channel)
```

Common colors:

| Color   | R   | G   | B   |
|---------|-----|-----|-----|
| Black   | 0   | 0   | 0   |
| White   | 255 | 255 | 255 |
| Red     | 200 | 40  | 40  |
| Green   | 0   | 200 | 0   |
| Blue    | 0   | 0   | 200 |
| Gray    | 128 | 128 | 128 |
| Yellow  | 255 | 255 | 0   |
| Orange  | 255 | 165 | 0   |

### Drawing Primitives

```python
clear()                           # Clears entire screen to WHITE
draw_line(x1, y1, x2, y2)        # Draw a 1px line between two points
draw_rect(x, y, width, height)   # Draw rectangle OUTLINE
draw_circle(x, y, radius)        # Draw circle outline (may be unreliable)
draw_text(x, y, text)            # Draw text — (x, y) is the TOP-LEFT corner
draw_arc(x, y, w, h, start, extent)  # Draw an arc (elliptical)
plot_xy(x, y, mark)              # Plot a single point (unverified on Evo)
```

### Filling Shapes

```python
fill_rect(x, y, width, height)   # Fill a rectangle — UNRELIABLE, avoid
fill_arc(x, y, w, h, start, ext) # Fill an arc/pie slice
fill_circle(x, y, radius)        # Fill a circle (if available)
```

> **Warning:** `fill_rect` does not work reliably on the Evo. Use `draw_line` loops instead (see [Drawing Patterns](#drawing-patterns)).

### Pen Style

```python
set_pen(style, size)
# style: "thin" (default), "medium", "thick"
# size: pixel width (1, 2, 3, etc.)
```

### Coordinate Window

```python
set_window(xmin, xmax, ymin, ymax)   # Remap coordinate space
use_buffer()                          # Enable double buffering
paint_buffer()                        # Flush buffer to screen
```

> **Warning:** `use_buffer()` returns "Unsupported operation" on the Evo. Double buffering through `ti_draw` is not available. For flicker-free rendering, use the framebuffer approach (see FRAMEBUFFER.md).

### Text Details

- Font is **fixed-width**, roughly **8-10px wide** per character and **12-14px tall** (exact width needs hardware measurement — `A.py` uses `CW=10`)
- `draw_text(x, y, text)` — the `y` coordinate is near the **top** of the text (there may be a small offset)
- There is **no way to change font size** — only one size is available
- Max ~32-38 characters fit across the screen width (depends on actual char width)
- To erase text, redraw it in white at the same position

---

## Text Display

**Module:** `from ti_system import *`

The text display is a separate text-mode layer, independent of pixel drawing. It has 11 rows and 26 columns.

```python
disp_clr()                        # Clear the text display
disp_at(row, text, align)         # Display text at a row (1-11)
disp_cursor(row, col=0)            # Set cursor position
```

**`disp_at` alignment options:**
- `"left"` — left-aligned
- `"center"` — centered
- `"right"` — right-aligned

```python
disp_clr()
disp_cursor(1)                        # move cursor to row 1
disp_at(1, "Hello World", "center")  # centered on row 1
disp_at(3, "Score: 42", "left")      # left-aligned on row 3
```

> Text display (`disp_at`) and pixel drawing (`draw_text`) are **separate systems**. `disp_at` works without `ti_draw` and renders over the pixel layer. Use one or the other — mixing them causes visual overlap.

---

## Keyboard Input

**Module:** `from ti_system import *`

### Blocking Input

```python
k = wait_key()   # Pause until a key is pressed, returns key code
```

### Non-blocking Input

```python
k = get_key(0)   # Returns key code immediately, or 0 if nothing is pressed
```

`get_key(0)` is essential for games and animations where you need to keep the loop running while checking for input.

### Key Code Reference

**Navigation:**

| Key       | Code | Constant |
|-----------|------|----------|
| Up        | 25   | K_UP     |
| Down      | 34   | K_DN     |
| Left      | 24   | K_LT     |
| Right     | 26   | K_RT     |
| Enter     | 105  | K_ENT    |

**Control:**

| Key       | Code | Constant |
|-----------|------|----------|
| Clear     | 45   | K_CLR    |
| Delete    | 23   | K_DEL    |
| Mode      | 22   | K_MODE   |
| 2nd       | 21   | K_2ND    |
| Alpha     | 31   | K_ALPHA  |
| X,T,θ,n   | 32   | K_XTN    |
| Stat      | 33   | K_STAT   |
| Math      | 41   | K_MATH   |
| Apps      | 42   | K_APPS   |
| Prgm      | 43   | K_PRGM   |

**Numbers (row × 10 + col):**

| Key | Code | Row |
|-----|------|-----|
| 0   | 102  | 10  |
| 1   | 92   | 9   |
| 2   | 93   | 9   |
| 3   | 94   | 9   |
| 4   | 82   | 8   |
| 5   | 83   | 8   |
| 6   | 84   | 8   |
| 7   | 72   | 7   |
| 8   | 73   | 7   |
| 9   | 74   | 7   |

**Operators:**

| Key    | Code |
|--------|------|
| +      | 95   |
| −      | 85   |
| ×      | 75   |
| ÷      | 65   |
| (−)    | 104  |
| .      | 103  |
| Sto→   | 91   |

**Function keys (row 1):**

| Key    | Code |
|--------|------|
| Y=     | 11   |
| Window | 12   |
| Zoom   | 13   |
| Trace  | 14   |
| Graph  | 15   |

**Other:**

| Key    | Code |
|--------|------|
| Log    | 71   |
| Ln     | 81   |
| On     | 101  |

> **Note:** Key codes follow the physical layout: **row × 10 + column**. Row 1 is the top (function keys), row 10 is the bottom (0, ., (−), Enter). Some secondary keys have not been verified on hardware yet — the codes above match the emulator. If you need a key not listed here, write a small program that prints `wait_key()` return values and test on the calculator.

### Input Pattern — Game Loop

```python
while True:
    k = get_key(0)
    if k == K_UP:
        player_y -= 1
    elif k == K_DN:
        player_y += 1
    elif k == K_CLR:
        break
    update_screen()
```

### Input Pattern — Menu Selection

```python
sel = 0
while True:
    k = wait_key()
    if k == K_UP and sel > 0:
        sel -= 1
        redraw()
    elif k == K_DN and sel < max_sel:
        sel += 1
        redraw()
    elif k == K_ENT:
        run_selection(sel)
        break
```

---

## Persistent Storage

**Module:** `from ti_system import *`

You can save and load data using TI's list variables. These persist across program runs and even across power cycles.

```python
store_list(name, data)     # Save a list to a TI list variable
recall_list(name)          # Load a list from a TI list variable
```

**Names:** Use TI list variable names — integers 1-6 for built-in lists, or short strings.

```python
# Save a high score
store_list("HSCR", [score])

# Load it back
try:
    data = recall_list("HSCR")
    high_score = int(data[0])
except:
    high_score = 0
```

### Real Variables (unverified)

```python
store_real(name, value)    # Save a single number
recall_real(name)          # Load a single number
```

**Names:** Single uppercase letters A-Z, or θ (theta).

```python
store_real("A", 42)
val = recall_real("A")  # returns 42.0
```

> **Warning:** `store_real`/`recall_real` have not been tested on the Evo and are not in the emulator. Use `store_list`/`recall_list` instead — wrap single values in a list: `store_list("A", [42])`.

> **Note:** `open()` for file I/O returns `None` on the Evo — it is not supported. Use `store_list` / `recall_list` for all persistent data.

### Encoding Strings as Lists

Lists can only hold numbers. To store text, encode characters as their ordinal values:

```python
def save_string(name, s):
    store_list(name, [ord(c) for c in s])

def load_string(name):
    try:
        return "".join(chr(int(x)) for x in recall_list(name))
    except:
        return ""
```

---

## Math & Random

### Math Module

```python
import math

math.pi          # 3.14159...
math.e           # 2.71828...
math.sqrt(x)     # Square root
math.sin(x)      # Sine (radians)
math.cos(x)      # Cosine (radians)
math.tan(x)      # Tangent
math.atan2(y, x) # Two-argument arctangent
math.floor(x)    # Round down
math.ceil(x)     # Round up
math.log(x)      # Natural log
math.log(x, b)   # Log base b
math.pow(x, y)   # x to the power y
math.fabs(x)     # Absolute value (float)
math.radians(d)  # Degrees to radians
math.degrees(r)  # Radians to degrees
```

### Random Module (needs hardware verification)

```python
import random

random.randint(a, b)        # Random integer from a to b (inclusive)
random.random()             # Random float from 0.0 to 1.0
random.choice(sequence)     # Pick a random item from a list/tuple
random.shuffle(list)        # Shuffle a list in place
random.uniform(a, b)        # Random float between a and b
random.seed(n)              # Seed the generator for reproducibility
```

> **Note:** The `random` module has not been confirmed to work on the Evo. If it doesn't exist, use a simple LCG:
> ```python
> _rng = 12345
> def rng(lo, hi):
>     global _rng
>     _rng = (_rng * 1103515245 + 12345) & 0x7FFFFFFF
>     return lo + (_rng % (hi - lo + 1))
> ```

---

## Time & Timing

```python
from time import sleep, ticks_ms

sleep(seconds)     # Pause execution (accepts floats like 0.1)
ticks_ms()         # Milliseconds since boot (wraps around)
```

### Measuring Elapsed Time

```python
from time import ticks_ms

start = ticks_ms()
# ... do work ...
elapsed = ticks_ms() - start  # milliseconds
```

### Frame Timing for Games

```python
from time import sleep, ticks_ms

TARGET_MS = 50  # ~20 FPS

while running:
    t = ticks_ms()
    update()
    draw()
    dt = ticks_ms() - t
    if dt < TARGET_MS:
        sleep((TARGET_MS - dt) / 1000)
```

---

## Memory Management

The Evo has **very limited Python heap memory**. Every draw call, string, list, and function call allocates memory. Without careful management, you will hit `MemoryError`.

```python
import gc

gc.collect()       # Force garbage collection — frees unused memory
gc.mem_free()      # Returns bytes of free heap memory
gc.enable()        # Enable automatic garbage collection
gc.disable()       # Disable automatic garbage collection
```

### GC is OFF in DRAW()

The rEVOluTion launcher calls `gc.disable()` before running your program. If you don't re-enable it, every temporary object (strings, integers, function calls) accumulates until the heap is full. For any program that runs longer than a few seconds, add this at the top of DRAW():

```python
def DRAW():
    import gc
    gc.enable()
    # ... rest of your program
```

### Rules of Thumb

1. **Call `gc.enable()` at the start of DRAW()** — or call `gc.collect()` periodically if you need manual control
2. **Avoid string concatenation in loops** — each `+` creates a new string. Draw text in pieces instead
3. **Minimize temporary objects** — list comprehensions and generator expressions allocate; use simple `for` loops
4. **Keep function call depth shallow** — each call frame costs memory
5. **Reuse variables** — assign to the same name instead of creating new ones
6. **Delete what you don't need** — `del large_list` followed by `gc.collect()`

### Checking Free Memory

```python
def mem():
    gc.collect()
    f = gc.mem_free()
    if f > 1024:
        return str(f // 1024) + "K"
    return str(f) + "B"
```

### Maximum Contiguous Allocation

The largest single `bytearray` you can allocate depends on heap fragmentation. Typical maximums:

- ~115,200 bytes (240×240 pixels at 2 bytes each) — best case
- ~76,800 bytes (160×240) — common
- ~38,400 bytes (80×240) — under memory pressure

Always wrap large allocations in try/except and fall back to smaller sizes:

```python
for w in (240, 160, 80):
    try:
        buf = bytearray(w * 240 * 2)
        break
    except:
        gc.collect()
else:
    raise MemoryError("Cannot allocate buffer")
```

---

## UI Helper Functions

These functions are defined in `A.py` (the launcher) and available to programs that are launched from the rEVOluTion menu. For standalone programs using `_R` directly, these are not available — use `ti_draw` and `ti_system` directly instead.

### Screen Setup

```python
_page(title, footer, er=False)
```

Sets up a full screen: collects garbage, clears the screen, draws a title bar at the top and a footer bar at the bottom. Set `er=True` for a red title bar (error screens).

### Bars

```python
_bar(y, text, er=False)
```

Draws a full-width black bar at vertical position `y` with centered white text. Set `er=True` for red.

### Footer

```python
_foot(text)
```

Draws the bottom bar with the given text (key hints, status info).

### Text Drawing

```python
_t(x, y, text)
```

Shorthand for `draw_text(x, y + TY, text)` with the vertical offset applied.

### Color Shortcuts

```python
_blk()   # set_color(0, 0, 0)
_red()   # set_color(200, 40, 40)
_wht()   # set_color(255, 255, 255)
```

### Error Display

```python
_error(name, kind, msg, line="")
```

Shows a styled error screen with the program name, error type, message (word-wrapped), and optional line number. Pressing Enter shows a details page with version, launch count, free RAM, and uptime.

### Text Wrapping

```python
_wrap(text, width, max_lines)
```

Word-aware text wrapping. Returns a list of lines, each at most `width` characters, breaking at spaces when possible. Limits output to `max_lines`.

### Key-Value Display

```python
_pairs(pairs, start_y)
```

Draws a list of `(label, value)` tuples in two columns — labels on the left, values indented.

### Wait for Input

```python
_wait_quit()   # Returns True on Enter, False on Mode/Clear
```

---

## Program Structure

There are two ways to write a rEVOluTion program:

### Option 1: Standalone (recommended for new programs)

Your program imports `_R` (the rEViVE runtime) directly, calls `_R.boot()` to fire the jailbreak, and runs on its own. No launcher needed.

```python
import _R
from ti_draw import clear, set_color, draw_text
from ti_system import wait_key

if not _R.boot():
    # boot failed — show error and exit
    clear(); set_color(200, 0, 0)
    draw_text(10, 80, "rEViVE boot failed")
    wait_key()
else:
    clear()
    set_color(0, 0, 0)
    draw_text(10, 50, "Hello from my program!")
    wait_key()
```

The user runs this directly: `prgm -> Python App -> click your file`. No A.py needed.

### Option 2: Launcher-compatible (shows up in the rEVOluTion menu)

If you also want your program to appear in the rEVOluTion launcher menu, add the `NAME`, `CODE`, and `DRAW()` attributes. The launcher discovers programs by scanning for these.

```python
NAME = "My Program"
CODE = bytearray([0x55, 0x20, 0x70, 0x47])  # leave as-is

def DRAW():
    import gc
    import _R
    gc.enable()  # GC is OFF when DRAW() is called from the launcher

    from ti_draw import clear, set_color, draw_text
    from ti_system import wait_key

    if not _R.boot():
        clear(); set_color(200, 0, 0)
        draw_text(10, 80, "rEViVE boot failed")
        wait_key(); return

    clear()
    set_color(0, 0, 0)
    draw_text(10, 50, "Hello from " + NAME)
    draw_text(10, 80, "Press any key to exit")
    wait_key()
```

> **Important:** When launched from the rEVOluTion menu, GC is disabled before DRAW() is called. Call `gc.enable()` at the top of DRAW(), or call `gc.collect()` periodically. Without this, long-running programs will run out of memory.

### Launcher-compatible Attributes

| Attribute | Type                  | Purpose                        |
|-----------|-----------------------|--------------------------------|
| `NAME`    | `str`                 | Display name in the menu       |
| `CODE`    | `bytearray` or `bytes`| Program identifier (required by launcher) |
| `DESC`    | `str`                 | Status bar description (optional) |
| `DRAW`    | `function`            | Called by the launcher to run your program |

### rEViVE API (`_R`)

`_R.py` is a shared module in the calculator's Archive. It contains the full jailbreak exploit and exposes:

| Function | Purpose |
|----------|---------|
| `_R.boot()` | Fire the jailbreak (3 retries). Returns `True`/`False` |
| `_R.run(code)` | Execute ARM Thumb `bytearray` natively. Returns int result |
| `_R.sram_addr(buf)` | Get the physical SRAM address of a `bytearray` |
| `_R.fb_start(buf)` | Redirect display DMA to your framebuffer |
| `_R.fb_stop()` | Restore normal display |
| `_R.safe_gc()` | Garbage collect safely (parks ARW first) |
| `_R.arw_ok()` | Health check on the exploit state |
| `_R.safe_r32(addr)` | Read 32-bit value from any address |
| `_R.safe_w32(addr, val)` | Write 32-bit value to any address |
| `_R.VERSION` | ABI version number (currently 1) |

### Naming Convention

Program filenames should be:
- A **single letter** B through Z (e.g., `B.py`, `G.py`)
- Or end with the suffix **`EC`** (e.g., `GAMEEC.py`, `TOOLEC.py`)

Other patterns that are discovered: `NEVOSEC`, `SMBLDR`, and prefixed names like `CPUTSTEC`, `DEMOEC`, `TESTEC`, `TOOLEC`, `APPEC`.

Programs are sorted **alphabetically by NAME** in the menu.

---

## Drawing Patterns

### Fill a Rectangle (For Erasing)

`fill_rect` works for drawing but not for erasing. To erase an area, use `draw_line`:

```python
def fill(x, y, w, h):
    for dy in range(h):
        draw_line(x, y + dy, x + w, y + dy)
```

### Inverted Selection Row

Draw a black bar behind white text for a highlighted menu item:

```python
def highlight(y, text, on=True):
    if on:
        set_color(0, 0, 0)
    else:
        set_color(255, 255, 255)
    for dy in range(15):
        draw_line(8, y + dy, 308, y + dy)
    if on:
        set_color(255, 255, 255)
    else:
        set_color(0, 0, 0)
    draw_text(12, y + 12, text)
```

### Progress Bar

```python
def progress(x, y, w, h, pct):
    # Border
    set_color(0, 0, 0)
    draw_rect(x, y, w, h)
    # Fill
    fw = int(w * pct)
    for dy in range(h):
        draw_line(x, y + dy, x + fw, y + dy)
```

### Centered Text

```python
def center_text(y, text):
    x = 160 - len(text) * 5   # ~10px per char / 2 (A.py uses CW=10)
    draw_text(x, y, text)
```

### Bordered Box

```python
def box(x, y, w, h, title=""):
    set_color(0, 0, 0)
    draw_rect(x, y, w, h)
    if title:
        draw_text(x + 4, y + 13, title)
        draw_line(x, y + 17, x + w, y + 17)
```

### Simple Animation Loop

```python
from time import sleep

def animate():
    x = 10
    while True:
        # Erase old
        set_color(255, 255, 255)
        draw_text(x - 1, 100, "O")
        # Move
        x += 2
        if x > 300: x = 10
        # Draw new
        set_color(0, 0, 0)
        draw_text(x, 100, "O")
        sleep(0.05)
        if get_key(0) == 45:  # clear
            break
```

### Grid Drawing

```python
def grid(x0, y0, cols, rows, cell_size):
    set_color(200, 200, 200)
    for c in range(cols + 1):
        x = x0 + c * cell_size
        draw_line(x, y0, x, y0 + rows * cell_size)
    for r in range(rows + 1):
        y = y0 + r * cell_size
        draw_line(x0, y, x0 + cols * cell_size, y)
```

---

## Common Pitfalls

### `draw_text` y-coordinate

The `y` parameter is the **top-left** of the text, not the baseline. If you're erasing text, your erase area needs to start at `y` and extend downward ~14px.

### `fill_rect` works for drawing, NOT for erasing

`fill_rect` works reliably for drawing filled rectangles in a non-white color (e.g., black bars). It is unreliable for erasing (filling with white). Use `draw_line` loops for erasing areas.

### `open()` returns `None`

File I/O is not supported on the Evo. Use `store_list` / `recall_list` for saving data.

### Memory errors during drawing

Every `draw_line`, `draw_text`, and `set_color` call allocates temporary Python objects. Drawing many elements in sequence (like filling a large rectangle) without calling `gc.collect()` can exhaust the heap. Always collect before intensive drawing.

### String concatenation in loops

```python
# BAD — creates a new string every iteration
s = ""
for i in range(100):
    s += str(i)

# GOOD — draw each piece directly
for i in range(100):
    draw_text(i * 8, 50, str(i))
```

### Importing modules multiple times

Importing a module re-executes it only the first time. Subsequent imports return the cached module. But if you `del sys.modules[name]` first, the next import re-executes it and allocates fresh memory. Only do this when you need a clean reload.

### Screen coordinates

| Region         | Y Range   | Notes                            |
|----------------|-----------|----------------------------------|
| System header  | 0 – ~30   | Reserved by TI OS — don't draw here |
| Usable area    | ~30 – 210 | Your drawing space               |
| Bottom edge    | 210 – 240 | May be clipped by OS             |

Safe drawing area: **x: 0–319, y: 30–210**.

### Key debouncing

`wait_key()` handles debouncing automatically. `get_key(0)` does not — in a fast loop it may read the same keypress multiple times. Add a small `sleep(0.05)` or track the previous key state:

```python
prev = 0
while True:
    k = get_key(0)
    if k != prev:
        if k == K_UP:
            # handle up
            pass
        prev = k
    sleep(0.02)
```

---

## Putting It All Together

Here's a complete example — a simple counter app:

```python
NAME = "Counter"
CODE = bytearray(b'\x00\xBF\x70\x47')

def DRAW():
    from ti_draw import clear, set_color, draw_text, draw_line
    from ti_system import wait_key
    import gc

    gc.collect()
    clear()

    count = 0

    def redraw():
        set_color(255, 255, 255)
        for dy in range(20):
            draw_line(60, 70 + dy, 260, 70 + dy)
        set_color(0, 0, 0)
        draw_text(120, 85, "Count: " + str(count))

    # Title
    set_color(0, 0, 0)
    for dy in range(19):
        draw_line(8, 6 + dy, 308, 6 + dy)
    set_color(255, 255, 255)
    draw_text(120, 20, "Counter")

    # Instructions
    set_color(128, 128, 128)
    draw_text(50, 130, "UP: +1  DOWN: -1  MODE: Quit")

    set_color(0, 0, 0)
    redraw()

    while True:
        k = wait_key()
        if k == 25:       # up
            count += 1
        elif k == 34:     # down
            count -= 1
        elif k == 22:     # mode
            break
        redraw()
```
