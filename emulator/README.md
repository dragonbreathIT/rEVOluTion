# TI-84 Evo Python Emulator

Run rEVOluTion programs on your PC. Same screen, same APIs, same key codes.

## Requirements

- Python 3.7+
- pygame (`pip install pygame`)

## Usage

```
python run.py PROGRAM.py
```

Or just `python run.py` to see the key mapping.

## Key Mapping

| PC Key | Evo Key | Code |
|--------|---------|------|
| Arrow Up | Up | 1 |
| Arrow Down | Down | 4 |
| Arrow Left | Left | 2 |
| Arrow Right | Right | 3 |
| Enter | Enter | 5 |
| Escape / Backspace | Clear | 9 |
| Tab | Mode | 22 |
| Space | 2nd | 21 |
| A-Z | Alpha keys | 65-90 |
| 0-9 | Number keys | 142-151 |

## What's Emulated

- **ti_draw**: clear, draw_text, draw_line, draw_rect, fill_rect, draw_circle, fill_circle, draw_arc, fill_arc, set_color, set_pen
- **ti_system**: wait_key, get_key, disp_at, disp_clr, store_list, recall_list
- **ti_plotlib**: stub (imports won't fail, functions are no-ops)
- **Screen**: 320×240 at 2x scale (640×480 window)
- **Storage**: store_list/recall_list persist to .evo_storage.json

## What's NOT Emulated

- Native ARM code execution (CODE payloads are skipped)
- Direct framebuffer access
- Arbitrary memory read/write
- The jailbreak exploit itself

This emulator is for testing Python-side program logic (DRAW functions, UI, game logic) before transferring to a real calculator.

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

Save as a .py file and run with `python run.py yourfile.py`.
