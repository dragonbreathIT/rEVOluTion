# rEVOluTion

**The first public jailbreak for the TI-84 Evo.**

> *"Some humans make technology. Others use it. Others make it their own."*

rEVOluTion achieves native ARM Cortex-M33 code execution on the TI-84 Evo
through a pure-Python exploit chain — no hardware mods, no USB exploits, no
bootloader patches. Two Python files give you a launcher and a shared runtime
that any program can use.

**[⬇ Download rEVOluTion.zip](https://github.com/dragonbreathIT/rEVOluTion/raw/main/rEVOluTion.zip)**
 · [Install guide](docs/INSTALL.md)
 · [Write your first program](docs/GETTING_STARTED.md)

<p align="center">
  <img src="images/MENU.png" alt="rEVOluTion menu" width="48%">
  &nbsp;
  <img src="images/SNAKE.png" alt="Snake in rEVOluTion" width="48%">
</p>

## What it does

- **Arbitrary Read/Write** across the full 1.5 MB SRAM address space
- **Native ARM Thumb-2 execution** on the Cortex-M33 at 156 MHz
- **Direct framebuffer control** — pixel-level rendering past the Python graphics API
- **Persistent storage** via TI list packing — survives reboots

## Install

1. Download **rEVOluTion.zip** (link above) and extract it.
2. Transfer **both `A.py` and `_R.py`** with **TI Connect Evo** (https://connectevo.ti.com/ticevo/en/). Put them in Archive.
3. On the calc: **[prgm] → Python App → A → [enter]**.
4. rEVOluTion boots, runs the exploit, and opens the program menu.
5. Press **[clear]** to exit (framebuffer programs may need two presses).

Full walkthrough: **[docs/INSTALL.md](docs/INSTALL.md)**.

## Run a program

The menu lists every program in the calc's Archive. Select one and press
**[enter]**. Try the demos in [`examples/`](examples/):

- **B — Hello / Gradient** — text plus a framebuffer color gradient
- **G — Snake** — a full framebuffer game
- **I — System Info** — live hardware readout

## Write your own

Programs use `_R` (the rEViVE runtime) for jailbreak access. You can run standalone or through the launcher menu:

### Standalone (recommended for new programs)

```python
import _R
from ti_draw import clear, draw_text, set_color
from ti_system import wait_key

if not _R.boot():
    clear(); set_color(200,0,0); draw_text(10,80,"Boot failed"); wait_key()
else:
    clear(); set_color(0,0,0)
    draw_text(10, 50, "Hello from rEVOluTion!")
    wait_key()
```

Run directly: **[prgm] → Python App → your file → [enter]**. No launcher needed.

### Launcher-compatible (shows in the rEVOluTion menu)

Add `NAME`, `CODE`, and `DRAW()` so the launcher discovers your program:

```python
NAME = "My Program"
CODE = bytearray([0x55, 0x20, 0x70, 0x47])   # leave as-is

def DRAW():
    import _R
    from ti_draw import clear, draw_text
    from ti_system import wait_key
    if not _R.boot(): return
    clear()
    draw_text(10, 50, "Hello from rEVOluTion!")
    wait_key()
```

Save as a single unused letter (B–Z; A is the launcher) or with an `EC` suffix.

Start from **[TEMPLATE.py](TEMPLATE.py)**, follow
**[docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)**, and see
**[docs/CREATEUI.md](docs/CREATEUI.md)** (drawing/UI API) and
**[docs/FRAMEBUFFER.md](docs/FRAMEBUFFER.md)** (direct pixel control).

### Persistent storage

File I/O is non-functional, so use TI's list API (survives reboots):

```python
from ti_system import store_list, recall_list

# Pack 5 bytes into one float (safe precision)
val = b0 + b1*256 + b2*65536 + b3*16777216 + b4*4294967296

store_list("CA", [val1, val2, ...])   # up to 100 elements per named list
data = recall_list("CA")              # recall later
```

## How it works

A four-stage, pure-Python chain — each stage builds the primitive the next needs:

1. **Memoryview use-after-free** — a `memoryview` keeps a stale pointer after
   its backing `bytearray` is reallocated by `.extend()`. Heap spraying lands a
   controlled object in the freed region.
2. **Arbitrary read/write** — overwriting that object's `len`/`items` fields
   yields a bytearray mapping all of SRAM, parked/unparked between uses so the
   GC never scans 1 MB.
3. **Native code execution** — cloning and redirecting a function's
   MicroPython type structure makes a Python call jump into a buffer of raw
   ARM Thumb.
4. **LCDC UPBASE redirect** — pointing the LCD controller's framebuffer
   register at a Python-owned buffer gives direct, pixel-level display control.

## Hardware

| Spec | Detail |
|------|--------|
| CPU | ARM Cortex-M33 (ARMv8-M Mainline) @ 156 MHz |
| CPUID | 0x411FD210 |
| SRAM | 3 × 512 KB banks at 0x20000000 / 0x20080000 / 0x20100000 |
| Display | 320×240 LCD, RGB565, column-major |
| Python draw area | 320×210 pixels |
| Flash | 16 MiB QSPI NOR (Secure-only SPIF controller) |
| MPU | Disabled (CTRL = 0x0) — protection comes from MPC, not MPU |
| Data cache | None (Cortex-M33 has no D-cache; write buffer only) |
| Python heap | ~487 KB free, max contiguous allocation ~115 KB |

## Key discoveries

- **MPU is disabled** — bus-level MPC, not the CPU's MPU, enforces protection
- **LCDC UPBASE is writable** — even though MPC blocks the original framebuffer
- **bytearray object layout**: type(+0), typecode(+4), len(+8), items_ptr(+12)
- **`open()` returns None** — text and binary file I/O are both dead
- **`store_list()` / `recall_list()` persist** in archive across reboots
- **`get_key(0)` works** for non-blocking input; Enter = 105
- **SPIF controller is Secure-only** — touching it hard-faults immediately

## Contributing

Bug reports and feature requests go in [Issues](../../issues) — see
**[CONTRIBUTING.md](CONTRIBUTING.md)**.

## Credits

Built by Isaiah Tucker  
Thank you to TexasToast on Cemetech for the name idea  
*Development of rEVOluTion assisted with Artificial Intelligence*

## License

MIT
