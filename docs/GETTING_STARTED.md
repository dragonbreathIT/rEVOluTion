# Write your first rEVOluTion program in 5 minutes

This walks you from nothing to your own program running on the calculator.
You should already have rEVOluTion installed — if not, do
[INSTALL.md](INSTALL.md) first (2 minutes), then come back.

## The fastest possible program

A rEVOluTion program is just a Python file that imports `RV` (the rEViVE runtime).
Here's the simplest standalone version:

```python
import RV
from ti_draw import clear, set_color, draw_text
from ti_system import wait_key

RV.boot()
clear()
set_color(0, 0, 0)
draw_text(60, 100, "I made this!")
wait_key()
```

That's it. Run it directly: **[prgm] → Python App → your file → [enter]**.

If you also want it to show up in the rEVOluTion launcher menu, add `NAME`, `CODE`,
and wrap your code in `DRAW()`:

```python
NAME = "Hi"                                  # name in the menu
DESC = "My first program"                    # status bar text
CODE = bytearray([0x55, 0x20, 0x70, 0x47])   # leave this exactly as-is

def DRAW():
    import RV
    from ti_draw import clear, set_color, draw_text
    from ti_system import wait_key
    if not RV.boot(): return
    clear()
    set_color(0, 0, 0)
    draw_text(60, 100, "I made this!")
    wait_key()
```

Here's what each piece does:

- **`import RV`** — loads the rEViVE runtime (the jailbreak engine).
- **`RV.boot()`** — fires the exploit (3 retries). Returns True on success.
- **`NAME` / `CODE`** — only needed if you want the launcher to list your program.
  `CODE` is a tiny ARM stub; leave it as-is.
- **`DRAW()`** — the launcher calls this when you pick your program from the menu.
- **`clear()`** wipes the screen, **`set_color`** picks a color, **`draw_text`**
  draws, and **`wait_key()`** pauses until you press a key.

## Get it on the calculator

1. Save the file as a **single unused letter** — `C.py` works (A is the
   launcher; B, G, I are the examples).
2. Send it with TI Connect Evo, exactly like you sent A.py and RV.py. Put it in
   **Archive**.
3. Run it directly (**[prgm] → Python App → C**), or boot rEVOluTion (run `A`)
   and select it from the menu. Press **2nd** in the menu to rescan after adding files.
4. Press **[enter]** — and there's your text on screen.

🎉 You just wrote a jailbreak program.

## Now make it yours

Let's make it actually *do* something — draw a shape and react to a key:

```python
NAME = "Hi"
DESC = "My first program"
CODE = bytearray([0x55, 0x20, 0x70, 0x47])

def DRAW():
    from ti_draw import clear, set_color, draw_text, draw_line
    from ti_system import wait_key

    K_ENT, K_CLR = 105, 45

    clear()
    set_color(0, 0, 0)
    draw_text(60, 60, "Press enter!")

    while True:
        k = wait_key()
        if k == K_CLR:
            return                     # back to the menu

        if k == K_ENT:
            # draw a filled red box (fill_rect is unreliable, so
            # stack horizontal lines instead)
            set_color(255, 40, 40)
            for dy in range(40):
                draw_line(100, 120 + dy, 220, 120 + dy)
```

Press enter and a red box appears; press clear to leave. That's the whole loop
every program uses: **draw something, wait for a key, react, repeat.**

For a ready-made starting point with helpers for title bars, filled boxes and
erasing already written for you, copy [TEMPLATE.py](TEMPLATE.py) instead of
starting from a blank file.

## The core toolkit

**Drawing** (`from ti_draw import ...`)

| Call | Does |
|---|---|
| `clear()` | clear the screen to white |
| `set_color(r, g, b)` | set the color for what you draw next (0–255) |
| `draw_text(x, y, s)` | draw text — `(x, y)` is its **top-left** corner |
| `draw_line(x1, y1, x2, y2)` | draw a 1px line |

**Input** (`from ti_system import ...`)

| Call | Does |
|---|---|
| `wait_key()` | wait for a keypress, return its code |
| `get_key(0)` | check for a key *without* waiting (returns 0 if none) — use this for games/animation |

**Key codes:** `↑`=25 `↓`=34 `←`=24 `→`=26 `enter`=105 `clear`=45 `del`=23

**Screen:** 320×240, but your drawing area is **320×210** (the top 30px is
reserved). Text is a fixed font, ~8px per character.

## Three gotchas that'll save you time

1. **`draw_text`'s `y` is the top of the text**, not the baseline.
2. **`fill_rect` is unreliable** — fill areas by stacking horizontal
   `draw_line` calls (see the box above).
3. **To erase, redraw it in white** `(255, 255, 255)` — that's faster than
   clearing and repainting the whole screen.

Memory is tight (~115 KB max allocation), so call `gc.collect()` before heavy
drawing and avoid building long strings.

## Where to go next

- **[TEMPLATE.py](TEMPLATE.py)** — the starting skeleton with helpers
- **[docs/CREATEUI.md](CREATEUI.md)** — the full drawing/UI reference
- **[docs/FRAMEBUFFER.md](FRAMEBUFFER.md)** — direct pixel control for real graphics and games
- **[examples/](../examples/)** — read `G.py` (Snake) to see a full game put together

Built something cool? That's the whole point. 🚀
