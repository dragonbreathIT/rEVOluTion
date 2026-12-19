# rEVOluTion

**The first public jailbreak for the TI-84 Evo.**

> *"Some humans make technology. Others use it. Others make it their own."*

rEVOluTion achieves native ARM Cortex-M33 code execution on the TI-84 Evo through a pure-Python exploit chain. No hardware modification, no USB exploits, no bootloader patches — just a Python program run from the calculator's normal program menu.

## What it does

- **Arbitrary Read/Write** over the entire 1.5 MB SRAM address space
- **Native ARM Thumb-2 code execution** on the Cortex-M33 at 156 MHz
- **Direct framebuffer control** — pixel-level display rendering bypassing the Python graphics API
- **Persistent data storage** via TI list packing — survives reboots
- **NES tile rendering** — real Super Mario Bros. CHR ROM tiles rendered on the calculator's 320×240 LCD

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

```python
# After finding the header offset in the memoryview:
w32(m, hdr_offset + 8, 0x00100000)   # len = 1 MB
w32(m, hdr_offset + 12, 0x20000000)  # items = SRAM base
```

The corrupted bytearray (`_arw`) can now read and write any SRAM address:
```python
value = _arw[target_addr - 0x20000000]      # read any byte
_arw[target_addr - 0x20000000] = new_value   # write any byte
```

We "park" and "unpark" the ARW between uses (setting `len` back to 8) so the garbage collector doesn't try to scan 1 MB of memory.

### Stage 3: Native Code Execution

With ARW, we can read any object's internal structure. We exploit MicroPython's type system:

1. Create a Python function: `def trig(): return 0`
2. Read its type pointer (offset +0 of the function object)
3. Copy the entire type structure into a bytearray we control (`_fake`)
4. Scan the type structure for a code/function pointer — a non-zero entry that the equivalent field in the bytearray type lacks
5. Create a code buffer (`_cbuf`, 512 bytes) and find its SRAM address
6. Overwrite the function pointer in `_fake` to point to `_cbuf | 1` (Thumb bit set)
7. Temporarily redirect `trig`'s type pointer to `_fake`
8. Call `trig()` — MicroPython follows the fake type, finds our code pointer, and jumps to native ARM code

```python
def run(code):
    # Copy Thumb machine code into the code buffer
    for i in range(len(code)):
        _cbuf[i] = code[i]
    # Patch fake type to point to our code
    _fake[_co] = (_cba | 1) & 0xFF  # Thumb address of code buffer
    # Redirect trig's type pointer and call it
    w32(_arw, _tid - 0x20000000, _fi)  # point to fake type
    r = _trig()                         # executes native ARM code
    # Restore original type pointer
    w32(_arw, _tid - 0x20000000, original_type_ptr)
    return r  # R0 from native code, as MicroPython small int
```

The return value is whatever the native code leaves in R0, interpreted as a MicroPython small integer (`(value << 1) | 1`).

### Stage 4: LCDC UPBASE Redirect (Direct Framebuffer)

The LCD controller (LCDC) uses DMA to continuously read pixel data from a framebuffer in SRAM. The base address is stored in the UPBASE register at `0x40004010`. Normally this points to a firmware-managed framebuffer that MPC (Memory Protection Controller) makes read-only to software.

We can't write to the original framebuffer (MPC blocks it at the bus level — the MPU is actually disabled). But we CAN:

1. Allocate a Python bytearray as our own framebuffer
2. Find its SRAM address via ARW
3. Write pixel data into it (RGB565, column-major: `pixel(x,y) = base + x*480 + y*2`)
4. Use ARW to write our buffer's address into the LCDC UPBASE register
5. The LCD controller now reads from our buffer — we own the display

```python
# Redirect display to our buffer
_upk()
w32(_m, _hdr+12, 0x40004000)  # point ARW at LCDC registers
w32(_m, _hdr+8, 0x100)
w32a(_arw, 0x10, buf_addr - 40*480)  # UPBASE = our buffer (centered)
w32(_m, _hdr+12, 0x20000000)  # restore ARW to SRAM
w32(_m, _hdr+8, 0x00100000)
_pk()
```

The `- 40*480` centers a 240-column buffer in the 320-column display. The remaining 80 columns show SRAM noise (the characteristic glitch borders).

A `try/finally` block always restores the original UPBASE on exit, preventing a frozen display.

## Hardware

| Spec | Detail |
|------|--------|
| CPU | ARM Cortex-M33 (ARMv8-M Mainline) @ 156 MHz |
| CPUID | 0x411FD210 |
| SRAM | 3 × 512 KB banks at 0x20000000 / 0x20080000 / 0x20100000 |
| Display | 320×240 LCD, RGB565, column-major |
| Python draw area | 320×210 pixels |
| Flash | 16 MiB QSPI NOR (Secure-only SPIF controller at 0x50001000) |
| MPU | Disabled (CTRL = 0x0) — protection comes from MPC, not MPU |
| Data cache | None (Cortex-M33 has no D-cache; write buffer only) |
| Python heap | ~487 KB free, max contiguous allocation ~115 KB |

## Key discoveries

- **MPU is disabled** — `CTRL=0x0, en=0`. The bus-level MPC (Memory Protection Controller), not the CPU-level MPU, enforces memory protection. Writes to the original framebuffer at `0x20048000` are silently discarded by MPC.
- **LCDC UPBASE is writable** — despite MPC blocking the framebuffer itself, the LCDC configuration registers at `0x40004000` are writable through ARW. This is the breakthrough that enables direct display control.
- **MicroPython bytearray object layout**: type(+0), typecode(+4), len(+8), items_ptr(+12). The items pointer at offset +12 was found empirically by probing with a 0xDEADBEEF marker.
- **`open()` returns None** — both text and binary file I/O are non-functional on the Evo's MicroPython. Neither `open("file", "w")` nor `open("file", "wb")` work.
- **`store_list()` / `recall_list()` work** — TI list variables persist in archive and survive reboots. Data can be packed (5 bytes per float, 100 elements per list) for persistent storage.
- **`get_key(0)` works** for non-blocking key input. Enter key = 105.
- **SPIF controller is Secure-only** — accessing registers at `0x50001000` causes an immediate hard fault and RAM clear. Flash access requires Secure world privileges.

## Files

| File | Description |
|------|-------------|
| `A.py` | rEVOluTion launcher — exploit chain, program discovery, menu UI. This is the entry point. |
| `NEVOSEC.py` | NEvoS NES emulator — loads CHR ROM tiles from TI lists, renders via UPBASE redirect |
| `SMBLDR.py` | SMB CHR Loader — decodes 4 KB of Super Mario Bros. CHR ROM data and packs it into 9 TI lists for persistent storage |
| `cpu6502.c` | Native 6502 CPU core in C — cross-compiled to Thumb-2 for the M33 (work in progress) |

## Usage

1. Transfer `A.py` to the calculator via TI Connect
2. Transfer any additional programs (`NEVOSEC.py`, `SMBLDR.py`, etc.)
3. On the calculator: `[prgm]` → select `A` → `[enter]` → `[enter]`
4. rEVOluTion boots, runs the exploit, and shows the program menu
5. Select a program and press Enter (105) to launch

### Program discovery

rEVOluTion scans for programs by importing single-letter modules `B` through `Z`, plus hardcoded names like `NEVOSEC` and `SMBLDR`. A valid program needs:
- A `CODE` attribute (bytearray of Thumb machine code, minimum 2 bytes, even length)
- Optionally a `DRAW()` function for the main UI
- Optionally `NAME` and `DESC` strings

### NEvoS setup

1. Upload `SMBLDR.py` and `NEVOSEC.py`
2. Run SMBLDR first (through rEVOluTion) — stores CHR ROM into TI lists
3. Run NEVOSEC — loads tiles from lists and renders via direct framebuffer

## Persistent storage via TI lists

Since file I/O is broken on the Evo's MicroPython, rEVOluTion uses TI's `store_list()` / `recall_list()` API for persistent data:

- Pack 5 bytes into one float (safe within TI's 14-digit precision and Python's 53-bit float mantissa)
- 100 elements per named list
- Lists persist in calculator archive across reboots
- 4 KB of data = 9 lists (820 packed integers)

```python
# Packing
v = b0 + b1*256 + b2*65536 + b3*16777216 + b4*4294967296

# Unpacking
b0 = int(v) % 256
b1 = int(v) // 256 % 256
# ... etc
```

## Architecture notes

### Park/Unpark pattern

The corrupted ARW bytearray maps 1 MB of SRAM. If left active, the garbage collector would scan all of it, corrupting the heap. The park/unpark pattern:

```python
def _pk():   # Park: shrink to 8 bytes for safe GC
    w32(_m, _hdr+8, 8)

def _upk():  # Unpark: expand to full SRAM access
    w32(_m, _hdr+12, 0x20000000)
    w32(_m, _hdr+8, 0x00100000)
```

Always park after each ARW operation. Always unpark before the next one.

### Display layout

The LCDC uses column-major order with 2 bytes per pixel (RGB565):

```
pixel(x, y) = base_address + x * 480 + y * 2
```

Where `x` is the column (0–319) and `y` is the row (0–239). To center a 240-column buffer in the 320-column display, set UPBASE to `buffer_address - 40 * 480`.

### Native code calling convention

When `run(code)` executes Thumb code:
- R0 contains the Python function object (can be ignored)
- LR contains the return address back to MicroPython's C runtime
- Callee-saved registers (R4–R11) must be preserved
- Return value in R0 is interpreted as `mp_obj_t` (MicroPython small int: `(value << 1) | 1`)

For code larger than 512 bytes, use a trampoline in `_cbuf` that branches to a larger code buffer:
```
LDR R0, [PC, #8]    ; load context pointer
LDR R1, [PC, #12]   ; load target address
BX R1                ; jump (LR preserved)
```

## Work in progress

- **Native 6502 CPU core** — A full 6502 interpreter written in C (`cpu6502.c`), cross-compiled to 2,800 bytes of Thumb-2 machine code. Implements all official opcodes with grouped dispatch for compact code size. Called from Python via trampoline for native-speed NES emulation.
- **PRG ROM loading** — Storing the 32 KB PRG ROM via TI lists (66 lists) for a complete NES ROM
- **NES PPU with scrolling** — Full background rendering with nametable scrolling
- **Playable Super Mario Bros.** — The end goal

## Timeline

- **Memoryview UAF → ARW**: First session
- **LCDC UPBASE discovery**: Proved framebuffer writes are MPC-blocked, then discovered UPBASE is writable — the display breakthrough
- **Direct pixel rendering**: Solid red screen, then animated Mario sprite
- **Real NES tile rendering**: SMB1 CHR ROM tiles decoded and displayed via UPBASE
- **Persistent storage**: `store_list` / `recall_list` confirmed working; file I/O confirmed broken
- **ev0c → rEVOluTion**: Renamed
- **Native 6502 core**: Cross-compiled C → Thumb-2, 2,800 bytes, all official opcodes

## Credits

Built by Isaiah Tucker ([@dragonbreathIT](https://github.com/dragonbreathIT)) with Claude (Anthropic).

## License

MIT
