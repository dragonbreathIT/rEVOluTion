# Creating & Customizing the rEVOluTion UI

The reference for drawing on the TI-84 Evo under rEVOluTion: the graphics API,
the program contract, and how the launcher's own UI is built (in case you want
to match its look or extend it).

> **New here?** Start with [GETTING_STARTED.md](GETTING_STARTED.md) and copy
> [TEMPLATE.py](../TEMPLATE.py). For raw pixel graphics and games, see
> [FRAMEBUFFER.md](FRAMEBUFFER.md). This page is the full reference behind all of them.

---

## Screen Basics

The screen is 320×240 pixels. The drawing area for Python programs is 320×210
(the top 30px is reserved by the system).

- `clear()` — clears the screen to white
- `set_color(r, g, b)` — sets the color for subsequent drawing (0–255 per channel)
- `draw_text(x, y, text)` — draws a string with its **top-left** corner at (x, y)
- `draw_line(x1, y1, x2, y2)` — draws a 1px line between two points

Text is a fixed-size font, roughly 8px wide per character and 12–14px tall.
There is no way to change the font size.

## Key Codes

```
K_UP    = 25    Arrow up
K_DN    = 34    Arrow down
K_LT    = 24    Arrow left
K_RT    = 26    Arrow right
K_ENT   = 105   Enter
K_CLR   = 45    Clear
K_DEL   = 23    Delete
```

- `wait_key()` — blocks until a key is pressed, returns the key code
- `get_key(0)` — returns the current key code, or 0 if nothing is pressed (non-blocking)

## The Program Contract

The launcher discovers programs by importing Python modules and checking for a
`CODE` attribute. To be listed, a program file needs:

```python
NAME = "My Program"       # display name
DESC = "Description"       # shown in the status bar
CODE = bytearray([...])    # program identifier (valid ARM Thumb, even length, >= 2 bytes)

def DRAW():
    # your program's main function
    pass
```

- The module name must be a single letter (**B–Z**) or end with the suffix
  **`EC`** (e.g., `GAMEEC.py`).
- Programs are sorted alphabetically by `NAME`.
- `CODE` only needs to *exist* and be valid Thumb for discovery — you do not
  need to write native code to make a program. The common stub
  `bytearray([0x55, 0x20, 0x70, 0x47])` (`movs r0,#85; bx lr`) is fine.

## Drawing Tips

### Filling Areas

`fill_rect` is unreliable. To fill a rectangle, use horizontal `draw_line` calls:

```python
set_color(0, 0, 0)
for dy in range(height):
    draw_line(x, y + dy, x + width, y + dy)
```

Keep filled areas small — each line is a separate draw call and large fills are slow.

### Erasing

To erase something, redraw it in white (255, 255, 255). This is faster than
clearing the whole screen and redrawing everything:

```python
# Erase old text
set_color(255, 255, 255)
draw_text(old_x, old_y, old_text)

# Draw new text
set_color(0, 0, 0)
draw_text(new_x, new_y, new_text)
```

### Partial Updates

Full screen redraws (`clear()` + redraw everything) are expensive. When only one
element changes (like a selection arrow moving), erase just that element and
redraw it at the new position. See `_move()` for an example.

### Memory

Memory is very limited. Every draw call, string concatenation, and function call
allocates memory. Keep in mind:

- Call `gc.collect()` before heavy drawing operations
- Avoid building long strings — draw text in pieces
- Minimize the number of draw calls per frame
- Large fill operations (many `draw_line` calls) can cause memory errors

---

## Matching the Launcher's UI

Everything below describes how rEVOluTion's own menu is built. You don't need any
of it to write a program — it's here for making your UI match the launcher, or
for extending the launcher itself.

### Title Bar

A black rectangle across the top of the screen with white text centered on it.

```python
set_color(0, 0, 0)
for dy in range(22):
    draw_line(6, 2 + dy, 314, 2 + dy)
set_color(255, 255, 255)
draw_text(115, 22, "rEVOluTion")
```

The bar runs from x=6 to x=314, leaving a small margin on each side. The text is
positioned to sit vertically centered within the bar.

### Menu List

Programs are listed below the title bar starting at y=50, with 18px between rows.
Each row shows a number, colon, and name. The selected item has a `<` arrow on
the right side.

```python
MTOP = 50   # first row y position
MROW = 18   # row spacing
PX   = 210  # x position for the selection arrow
```

To add a new menu item, append to the program list. Items are displayed in
alphabetical order.

### Status Bar

A single line of text at y=188 that shows contextual information (program count,
descriptions, confirmations). Updated by `_smsg(msg)`, which erases the old text
and draws the new text in place.

### Key Hints

Gray text at the bottom of the menu screen (y=204) showing available controls:
`enter:run  del:hide  clear:exit`

### Loading Screen

On startup, the UI shows:
1. The title bar
2. A magnifying glass icon centered on screen
3. Rotating status text below it ("Finding programs...")

The status text is updated by `_lstatus(msg)`, which erases the previous text by
redrawing it in white, then draws the new text.

### Error Screens

**Warning Screen** — a red warning triangle with `!` in the center, the error
title in red, details in gray, and a debug line at the bottom. Press enter to
expand into a full crash report.

**Crash Report** — a compact diagnostic screen showing:
- Version, program name, and launch count on one line separated by `|`
- Free RAM and uptime on a second line
- The error type and message, with long lines wrapping at 30 characters

### Settings Screen

Has its own title bar ("Settings") and two sections:

- **About** — version, author, free RAM
- **Hidden Programs** — lists programs hidden from the menu. Each has a checkbox
  on the right side; selecting one and pressing enter unhides it.

### Adding a New Screen

1. Write a draw function that renders the full screen
2. Write an input loop that handles keys and redraws as needed
3. Call `gc.collect()` before drawing to free memory
4. Return a value to signal what happened (e.g., `True` for a change, `False` for cancel)

```python
def my_screen():
    clear()
    _draw_title()  # reuse the title bar
    set_color(0, 0, 0)
    draw_text(10, 50, "My Custom Screen")
    draw_text(10, 70, "Press clear to go back")
    while True:
        k = wait_key()
        if k == K_CLR:
            return
```

---

## See Also

- [GETTING_STARTED.md](GETTING_STARTED.md) — your first program in 5 minutes
- [TEMPLATE.py](../TEMPLATE.py) — starting skeleton with helpers
- [FRAMEBUFFER.md](FRAMEBUFFER.md) — direct pixel control for real graphics
- [examples/](../examples/) — working programs (`G.py` is a full game)
