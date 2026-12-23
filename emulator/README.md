# TI-84 Evo Python Emulator

Run rEVOluTion programs on your PC. Same screen, same APIs, same key codes.

## Requirements

- Python 3.7+
- pygame (`pip install pygame`)

## Usage

```
python run.py                     # Boot into rEVOluTion menu
python run.py --direct PROG.py    # Run one program directly
```

Place your .py programs in the same folder as run.py or in `examples/`.

## Key Mapping

Key codes use the calculator's physical layout: **row × 10 + column**.

| PC Key | Evo Key | Code |
|--------|---------|------|
| Arrow Up | Up | 25 |
| Arrow Down | Down | 34 |
| Arrow Left | Left | 24 |
| Arrow Right | Right | 26 |
| Enter | Enter | 105 |
| Escape / Backspace | Clear | 45 |
| Tab | Mode | 22 |
| Space | 2nd | 21 |
| Delete | Del | 23 |
| 0-9 | Number keys | 102, 92-94, 82-84, 72-74 |
| +, -, *, / | Math ops | 95, 85, 75, 65 |
| F1-F5 | Y=, Window, Zoom, Trace, Graph | 11-15 |

## What's Emulated

- **ti_draw**: clear, draw_text, draw_line, draw_rect, fill_rect, draw_circle, fill_circle, draw_arc, fill_arc, set_color, set_pen
- **ti_system**: wait_key, get_key, disp_at, disp_clr, store_list, recall_list
- **ti_plotlib**: stub (imports work, functions are no-ops)
- **Screen**: 320×240 at 2x scale (640×480 window), draw area is 210px tall
- **Storage**: store_list/recall_list persist to .evo_storage.json

## What's NOT Emulated

- Native ARM code execution (CODE payloads are skipped)
- Direct framebuffer access (fb_start/fb_stop are stubs)
- Arbitrary memory read/write
- The jailbreak exploit itself
- Programs that import jailbreak internals (sram_addr, _upk, etc.) will error

This emulator is for testing DRAW functions, UI, and game logic before transferring to a real calculator.

## Important Notes

- **GC is disabled** on the real calculator while your program runs. Call `gc.collect()` periodically in long-running programs to avoid memory errors.
- **fill_rect** works reliably in the emulator but is unreliable for white/erasing on the real calculator. Use `draw_line` loops for erasing.
- **draw_text y** is the top-left corner of the text, not the baseline.

## Logging

Every key press, program load, and error is logged to `evo_emulator.log` with millisecond timestamps. Check it to debug issues.

## Writing Programs

```python
NAME = "My Program"
CODE = bytearray(b'\x00\xBF\x70\x47')  # required but skipped on PC

def DRAW():
    from ti_draw import clear, draw_text, set_color
    from ti_system import wait_key
    clear()
    set_color(0, 0, 0)
    draw_text(10, 50, "Hello from the emulator!")
    wait_key()
```

Save as a .py file in this folder. It will appear in the rEVOluTion menu automatically, or run directly with `python run.py --direct yourfile.py`.
