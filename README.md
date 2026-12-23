# rEVOluTion

**The first public jailbreak for the TI-84 Evo.**

> *"Some humans make technology. Others use it. Others make it their own."*

rEVOluTion achieves native ARM Cortex-M33 code execution on the TI-84 Evo through a pure-Python exploit chain. It doesn't use hardware modification, USB exploits, or bootloader patches. It's just a Python program run from the calculator's normal program menu.

_Looking to download? [Click here](https://raw.githubusercontent.com/dragonbreathIT/rEVOluTion/main/A.py)_

## What it does

- **Arbitrary Read/Write** over the entire 1.5 MB SRAM address space
- **Native ARM Thumb-2 code execution** on the Cortex-M33 at 156 MHz
- **Direct framebuffer control** — pixel-level display rendering bypassing the Python graphics API
- **Persistent data storage** via TI list packing — survives reboots

## How it works

The exploit chain has four stages, each building on the last.

### Stage 1: Memoryview Use-After-Free

The TI-84 Evo runs MicroPython on an ARM Cortex-M33. MicroPython's `memoryview` object holds a pointer to the buffer it was created from. When that buffer is resized with `.extend()`, the underlying memory is reallocated — but the memoryview's internal pointer is not updated. It still points to the old, now-freed memory.

```python
v = bytearray(64)
m = memoryview(v)
v.extend(bytearray(512))  # v moves in memory; m still points to old location
```

After the extend, `m` reads and writes to freed heap memory. By spraying the heap with small allocations, we can land a new bytearray object header in that freed region. The memoryview `m` now overlaps with the new bytearray's internal fields.

### Stage 2: Arbitrary Read/Write (ARW)

A bytearray object in MicroPython has this layout in memory:

| Offset | Field | Description |
|--------|-------|-------------|
| +0 | type | Pointer to type object |
| +4 | typecode | Internal type code (0x00560490 for bytearray) |
| +8 | len | Length of the buffer |
| +12 | items | Pointer to data buffer |

By writing through the stale memoryview `m`, we can overwrite the sprayed bytearray's `len` and `items` fields. Setting `len` to 0x100000 (1 MB) and `items` to 0x20000000 (SRAM base) gives us a bytearray that maps the entire SRAM.

The corrupted bytearray (`_arw`) can now read and write any SRAM address. We "park" and "unpark" the ARW between uses (setting `len` back to 8) so the garbage collector doesn't try to scan 1 MB of memory.

### Stage 3: Native Code Execution

With ARW, we can read any object's internal structure. We exploit MicroPython's type system:

1. Create a Python function: `def trig(): return 0`
2. Read its type pointer (offset +0 of the function object)
3. Copy the entire type structure into a bytearray we control (`_fake`)
4. Scan the type structure for a code/function pointer
5. Create a code buffer (`_cbuf`, 512 bytes) and find its SRAM address
6. Overwrite the function pointer in `_fake` to point to `_cbuf | 1` (Thumb bit set)
7. Temporarily redirect `trig`'s type pointer to `_fake`
8. Call `trig()` — MicroPython follows the fake type, finds our code pointer, and jumps to native ARM code

The return value is whatever the native code leaves in R0, interpreted as a MicroPython small integer (`(value << 1) | 1`).

### Stage 4: LCDC UPBASE Redirect (Direct Framebuffer)

The LCD controller (LCDC) uses DMA to continuously read pixel data from a framebuffer in SRAM. The base address is stored in the UPBASE register at `0x40004010`. We can't write to the original framebuffer (MPC blocks it at the bus level — the MPU is actually disabled). But we CAN:

1. Allocate a Python bytearray as our own framebuffer
2. Find its SRAM address via ARW
3. Write pixel data into it (RGB565, column-major: `pixel(x,y) = base + x*480 + y*2`)
4. Use ARW to write our buffer's address into the LCDC UPBASE register
5. The LCD controller now reads from our buffer — we own the display

A `try/finally` block always restores the original UPBASE on exit, preventing a frozen display.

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

- **MPU is disabled** — the bus-level MPC, not the CPU-level MPU, enforces memory protection
- **LCDC UPBASE is writable** — despite MPC blocking the framebuffer itself
- **MicroPython bytearray object layout**: type(+0), typecode(+4), len(+8), items_ptr(+12)
- **`open()` returns None** — both text and binary file I/O are non-functional
- **`store_list()` / `recall_list()` work** — TI list variables persist in archive across reboots
- **`get_key(0)` works** for non-blocking key input. Enter key = 105
- **SPIF controller is Secure-only** — accessing it causes immediate hard fault

## Usage

1. Transfer `A.py` to the calculator via TI Connect Evo (https://connectevo.ti.com/ticevo/en/)
2. On the calculator: `[prgm]` → `Python App` → `A` → `[enter]`
3. rEVOluTion boots, runs the exploit, and shows the program menu
4. Select a program and press Enter to launch
5. Press `[clear]` to exit (occasionally may require 2 clear presses when exiting framebuffer or other programs).

### Writing programs for rEVOluTion

A rEVOluTion program is a Python module with:

```python
NAME = "My Program"           # Display name (optional, defaults to filename)
DESC = "What it does"          # Description shown in menu (optional)
CODE = bytearray([0x55, 0x20, 0x70, 0x47])  # Thumb machine code (required)

def DRAW():                    # Main UI function (optional)
    from ti_draw import draw_text, clear
    clear()
    draw_text(10, 50, "Hello from rEVOluTion!")
    from ti_system import wait_key
    wait_key()
```

Requirements for `CODE`:
- Must be a `bytearray` or `bytes`
- Minimum 2 bytes, even length
- Contains valid ARM Thumb machine code

**Note**: I plan to enhance discovery in a future version, but for now program names must be a letter besides A that's not in use by another program (the NAME attribute in the program's code will determine what to display as the real name in the rEVOluTion menu but programs are only discovered if their alias is a letter).

### Persistent storage

Since file I/O is broken, use TI's list API:

```python
from ti_system import store_list, recall_list

# Pack 5 bytes into one float (safe precision)
val = b0 + b1*256 + b2*65536 + b3*16777216 + b4*4294967296

# Store up to 100 elements per named list
store_list("CA", [val1, val2, ...])

# Recall later (survives reboot)
data = recall_list("CA")
```

## Credits

Built by Isaiah Tucker  
Thank you to TexasToast on Cemetech for the name idea  
*Development of rEVOluTIon assisted with Artificial Intelligence*

## License

MIT
