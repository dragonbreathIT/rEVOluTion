#!/usr/bin/env python3
"""
TI-84 Evo Python Emulator
Boots into the rEVOluTion launcher, discovers programs, runs them.

Usage:
  python run.py                     Full simulation (boot into menu)
  python run.py --direct PROG.py    Run one program directly (no menu)

Programs go in the same folder as run.py, or in examples/.
Logs written to evo_emulator.log and console.

Key codes (row*10 + col on physical keyboard):
  Arrows: up=25, down=34, left=24, right=26
  Enter=105, Clear=45, 2nd=21, Mode=22, Del=23
  Numbers: 0=102, 1=92, 2=93, ... 9=74
"""
import sys
import os
import time
import logging
import importlib
import importlib.util
import types
import glob

# ── Config ──
SCREEN_W = 320
SCREEN_H = 240
SCALE = 2
VER = "4.1"

# ── Logging ──
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evo_emulator.log")
log = logging.getLogger("evo")
log.setLevel(logging.DEBUG)
_fmt = logging.Formatter("[%(asctime)s.%(msecs)03d] %(levelname)-5s %(message)s",
                         datefmt="%H:%M:%S")
_fh = logging.FileHandler(LOG_FILE, mode="w")
_fh.setLevel(logging.DEBUG)
_fh.setFormatter(_fmt)
_ch = logging.StreamHandler()
_ch.setLevel(logging.INFO)
_ch.setFormatter(_fmt)
log.addHandler(_fh)
log.addHandler(_ch)

# ── Layout constants (match real A.py) ──
TY = 6       # title y
CW = 10      # char width
MX = 29      # max name chars
LX = 12      # list x
SX = 132     # status x
R0 = 42      # first row y
ROW = 18     # row height
PV = 8       # visible rows

def setup_pygame():
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W * SCALE, SCREEN_H * SCALE))
    pygame.display.set_caption("TI-84 Evo — rEVOluTion " + VER)
    screen.fill((255, 255, 255))
    pygame.display.flip()
    log.info("Pygame initialized (%dx%d, %dx scale)", SCREEN_W, SCREEN_H, SCALE)
    return screen

def patch_modules():
    emu_dir = os.path.dirname(os.path.abspath(__file__))
    if emu_dir not in sys.path:
        sys.path.insert(0, emu_dir)
    import ti_draw
    import ti_system
    import ti_plotlib
    log.debug("Mock modules injected: ti_draw, ti_system, ti_plotlib")

def apply_scale():
    if SCALE == 1:
        return
    import ti_draw
    import pygame
    real_surface = pygame.display.get_surface()
    native = pygame.Surface((SCREEN_W, SCREEN_H))
    native.fill((255, 255, 255))
    ti_draw._native_surface = native

    original_get = ti_draw._get_surface
    def scaled_get():
        original_get()
        return native
    ti_draw._get_surface = scaled_get

    def scaled_update():
        scaled = pygame.transform.scale(native, (SCREEN_W * SCALE, SCREEN_H * SCALE))
        real_surface.blit(scaled, (0, 0))
        pygame.display.flip()
    ti_draw._update = scaled_update

    def scaled_clear():
        native.fill((255, 255, 255))
        scaled_update()
    ti_draw.clear = scaled_clear
    log.debug("2x scaling applied")

def stub_A_module():
    """Provide stub 'A' module that emulates jailbreak internals.

    Programs import these from A:
      sram_addr(buf) -> fake SRAM address (id of buffer)
      arw_ok() -> True (ARW always "healthy")
      fb_start(fb) -> renders fb to pygame window, returns fake base addr
      fb_stop() -> restores normal drawing
      safe_gc() -> gc.collect() then gc.disable() (matches real behavior)
      run(code) -> no-op (ARM shellcode, skip on PC)
      _pk(), _upk() -> no-op (ARW park/unpark)
      _arw -> fake bytearray (reads return 0)
      _m, _hdr -> dummy values
      w32(m, off, val), r32(arr, off) -> stub read/write
    """
    import gc as _gc

    stub = types.ModuleType("A")
    stub.VER = VER

    # Fake SRAM address — return id() of the buffer (a real memory address)
    def _sram_addr(buf):
        addr = id(buf)
        log.debug("A.sram_addr(buf[%d]) -> %s", len(buf), hex(addr))
        return addr
    stub.sram_addr = _sram_addr

    # ARW health check — always OK in emulator
    stub.arw_ok = lambda: True

    # Run native code — skip on PC
    def _run(code):
        log.debug("A.run() called (%d bytes, ARM code skipped)", len(code))
        return 0
    stub.run = _run

    # safe_gc — matches real behavior: collect then disable
    def _safe_gc():
        _gc.collect()
        _gc.disable()
    stub.safe_gc = _safe_gc

    # Framebuffer — shared state accessible by both A stubs and ti_system hooks
    _fb_state = {"active": False, "fb": None}

    def _render_fb():
        """Render active RGB565 column-major framebuffer to pygame."""
        fb = _fb_state.get("fb")
        if fb is None:
            return
        import pygame
        import ti_draw
        s = ti_draw._get_surface()
        W = len(fb) // 480
        # Center the buffer like the real calculator does
        x_offset = (SCREEN_W - W) // 2 if W < SCREEN_W else 0
        # Clear areas outside the buffer
        if x_offset > 0:
            for x in range(x_offset):
                for y in range(SCREEN_H):
                    s.set_at((x, y), (0, 0, 0))
            for x in range(x_offset + W, SCREEN_W):
                for y in range(SCREEN_H):
                    s.set_at((x, y), (0, 0, 0))
        for x in range(min(W, SCREEN_W)):
            for y in range(SCREEN_H):
                o = x * 480 + y * 2
                if o + 1 < len(fb):
                    lo = fb[o]
                    hi = fb[o + 1]
                    rgb565 = lo | (hi << 8)
                    r = ((rgb565 >> 11) & 0x1F) * 255 // 31
                    g = ((rgb565 >> 5) & 0x3F) * 255 // 63
                    b = (rgb565 & 0x1F) * 255 // 31
                    s.set_at((x_offset + x, y), (r, g, b))
        ti_draw._update()
    # Expose render function so ti_system can call it
    _fb_state["render"] = _render_fb

    def _fb_start(fb):
        """Start framebuffer mode. Hooks sleep and get_key to re-render."""
        log.info("A.fb_start() — %d byte framebuffer (%d columns)",
                 len(fb), len(fb) // 480)
        _fb_state["active"] = True
        _fb_state["fb"] = fb
        _render_fb()
        return id(fb)
    stub.fb_start = _fb_start

    def _fb_stop(*args):
        """Restore normal drawing mode."""
        log.info("A.fb_stop() — restoring normal display")
        _fb_state["active"] = False
        _fb_state["fb"] = None
    stub.fb_stop = _fb_stop

    # Store fb_state on the module so ti_system can access it
    stub._fb_state = _fb_state

    # ARW internals — stubs for programs that poke memory directly
    class FakeARW:
        def __getitem__(self, idx):
            addr = _arw_state["base"] + idx
            # Return bytes from fake memory map
            key = addr & 0xFFFF
            for mk, mv in _FAKE_MEM.items():
                if key >= mk and key < mk + 4:
                    byte_off = key - mk
                    return (mv >> (byte_off * 8)) & 0xFF
            return 0
        def __setitem__(self, idx, val):
            pass
        def __len__(self):
            return _arw_state["size"]
    stub._arw = FakeARW()
    stub._m = bytearray(8)
    stub._hdr = 0
    stub._cba = 0x200F0000  # fake SRAM address

    # Park/unpark — no-op
    stub._pk = lambda: None
    stub._upk = lambda: None

    # Memory read/write helpers — track ARW base for rd32-style access
    _arw_state = {"base": 0x20000000, "size": 0x100000}

    def _w32(m, off, val):
        log.debug("A.w32(offset=%d, val=%s)", off, hex(val))
        # Track ARW remapping (offset 12 = items ptr, offset 8 = size)
        if off == 12:  # _hdr + 12 = base address
            _arw_state["base"] = val
        elif off == 8:  # _hdr + 8 = size
            _arw_state["size"] = val
    stub.w32 = _w32

    # Fake memory map for system register reads
    _FAKE_MEM = {
        # CPUID at 0xE000ED00
        0xED00: 0x411FD210,  # Cortex-M33 r1p0
        # MPU CTRL at 0xE000ED94
        0xED94: 0x00000000,  # MPU disabled
        # SYST_CSR at 0xE000E010
        0xE010: 0x00000004,  # SysTick
    }

    def _r32(arr, off):
        # Compute the actual address being read
        addr = _arw_state["base"] + off
        log.debug("A.r32(offset=%d, addr=%s)", off, hex(addr))
        # Check fake memory map (keyed by lower 16 bits of address)
        key = addr & 0xFFFF
        val = _FAKE_MEM.get(key, 0)
        if val:
            log.debug("  -> %s (from fake memory map)", hex(val))
        return val
    stub.r32 = _r32

    sys.modules["A"] = stub
    log.debug("Stub A module registered (full jailbreak emulation)")

    # Also register as RV so standalone programs can import RV
    stub_rv = types.ModuleType("RV")
    stub_rv.VERSION = 1
    stub_rv.boot = lambda: True
    stub_rv.run = _run
    stub_rv.sram_addr = _sram_addr
    stub_rv.arw_ok = lambda: True
    stub_rv.safe_gc = _safe_gc
    stub_rv.fb_start = _fb_start
    stub_rv.fb_stop = _fb_stop
    stub_rv.safe_r32 = lambda addr: _r32(None, addr - _arw_state["base"])
    stub_rv.safe_w32 = lambda addr, val: None
    stub_rv.safe_r8 = lambda addr: 0
    stub_rv.safe_w8 = lambda addr, val: None
    stub_rv.r32 = _r32
    stub_rv.w32 = _w32
    stub_rv._pk = lambda: None
    stub_rv._upk = lambda: None
    stub_rv._arw = stub._arw
    stub_rv._m = stub._m
    stub_rv._hdr = 0
    stub_rv._cba = 0x200F0000
    stub_rv._fb_state = _fb_state
    stub_rv.status = lambda: "v1 OK"
    sys.modules["RV"] = stub_rv
    log.debug("Stub RV module registered (rEViVE emulation)")

# ── Program discovery ──
def discover_programs(search_dir=None):
    """Find rEVOluTion-compatible .py files."""
    if search_dir is None:
        search_dir = os.path.dirname(os.path.abspath(__file__))
    log.info("Discovering programs in: %s", search_dir)
    programs = []
    skip = {"run", "ti_draw", "ti_system", "ti_plotlib", "_r", "__init__"}
    py_files = sorted(glob.glob(os.path.join(search_dir, "*.py")))
    for filepath in py_files:
        basename = os.path.splitext(os.path.basename(filepath))[0]
        if basename.lower() in skip:
            continue
        log.debug("  Checking: %s", basename)
        try:
            spec = importlib.util.spec_from_file_location(basename, filepath)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            name = getattr(mod, "NAME", None)
            if name is not None:
                has_draw = hasattr(mod, "DRAW")
                has_code = hasattr(mod, "CODE")
                programs.append({
                    "name": str(name),
                    "module": basename,
                    "path": filepath,
                    "mod": mod,
                    "has_draw": has_draw,
                    "has_code": has_code,
                })
                log.info("  Found: %s (%s) draw=%s code=%s",
                         name, basename, has_draw, has_code)
            else:
                log.debug("  Skipped %s (no NAME attribute)", basename)
        except Exception as e:
            log.warning("  Error loading %s: %s", basename, e)
    log.info("Discovery complete: %d programs found", len(programs))
    return programs

# ── Menu UI (matches real rEVOluTion) ──
def draw_menu(programs, sel, top):
    import ti_draw
    ti_draw.clear()
    ti_draw.set_color(0, 0, 0)

    if not programs:
        ti_draw.draw_text(40, 80, "No ASM programs found!")
        ti_draw.draw_text(30, 110, "Place .py programs with a")
        ti_draw.draw_text(30, 130, "NAME attribute in this folder.")
        ti_draw.draw_text(50, 180, "MODE: Quit")
        log.debug("Menu drawn: no programs")
        return

    # Title
    ti_draw.draw_text(LX, TY, "rEVOluTion")
    ti_draw.draw_text(SX, TY, "v" + VER)

    # Top bar
    ti_draw.set_color(0, 0, 0)
    try:
        ti_draw.fill_rect(0, R0 - 12, SCREEN_W, 3)
    except:
        ti_draw.draw_line(0, R0 - 12, SCREEN_W, R0 - 12)

    # Program list
    for i in range(PV):
        idx = top + i
        if idx >= len(programs):
            break
        y = R0 + i * ROW
        ti_draw.set_color(0, 0, 0)
        name = programs[idx]["name"]
        if len(name) > MX:
            name = name[:MX-2] + ".."
        ti_draw.draw_text(LX, y, name)
        # Arrow pointer on selected
        if idx == sel:
            ti_draw.draw_text(298, y, "<")

    # Bottom bar
    bar_y = R0 + PV * ROW + 4
    ti_draw.set_color(0, 0, 0)
    try:
        ti_draw.fill_rect(0, bar_y, SCREEN_W, 3)
    except:
        ti_draw.draw_line(0, bar_y, SCREEN_W, bar_y)

    # Footer
    ti_draw.draw_text(LX, bar_y + 6, "ENTER: Run -- MODE: Quit")
    log.debug("Menu drawn: sel=%d top=%d total=%d", sel, top, len(programs))

def run_program_from_menu(prog):
    """Run a program's DRAW function."""
    import ti_draw
    name = prog["name"]
    mod = prog["mod"]
    log.info("Launching program: %s (%s)", name, prog["module"])

    # Flash effect (blink name)
    y = R0  # simplified position
    ti_draw.set_color(0, 0, 0)
    for i in range(10):
        ti_draw.set_color(255, 255, 255) if i % 2 else ti_draw.set_color(0, 0, 0)
        import pygame
        pygame.time.wait(75)

    # Run CODE (skipped on PC)
    code = getattr(mod, "CODE", None)
    if code:
        log.info("  CODE: %d bytes (ARM Thumb, skipped on PC)", len(code))

    # Run DRAW
    draw_fn = getattr(mod, "DRAW", None)
    if draw_fn:
        log.info("  Calling DRAW()...")
        t0 = time.time()
        try:
            draw_fn()
            elapsed = time.time() - t0
            log.info("  DRAW() completed in %.2fs", elapsed)
        except SystemExit:
            log.info("  DRAW() exited via SystemExit")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            log.error("  DRAW() error: %s\n%s", e, tb)
            # Extract line number from traceback
            lines = tb.strip().split("\n")
            loc = ""
            for line in lines:
                if "line " in line and prog["path"] in line:
                    loc = line.strip()
                    break
            # Show error on screen with line info
            ti_draw.clear()
            ti_draw.set_color(200, 0, 0)
            ti_draw.draw_text(10, 40, "ERROR in " + name)
            ti_draw.set_color(0, 0, 0)
            if loc:
                # Show file and line number
                for i in range(0, len(loc), 42):
                    ti_draw.draw_text(10, 60 + (i // 42) * 14, loc[i:i+42])
            # Show the actual error
            ti_draw.set_color(180, 0, 0)
            err_str = type(e).__name__ + ": " + str(e)
            y = 90
            for i in range(0, len(err_str), 42):
                ti_draw.draw_text(10, y, err_str[i:i+42])
                y += 14
            ti_draw.set_color(100, 100, 100)
            ti_draw.draw_text(10, 190, "See evo_emulator.log for full trace")
            ti_draw.draw_text(10, 206, "Press any key...")
            import ti_system
            ti_system.wait_key()
    else:
        log.warning("  No DRAW function in %s", prog["module"])

def menu_loop(programs):
    """Main menu loop matching real rEVOluTion behavior."""
    import ti_system
    import pygame

    sel = 0
    top = 0
    draw_menu(programs, sel, top)

    while True:
        k = ti_system.wait_key()
        log.debug("Key pressed: %d", k)

        if not programs:
            if k == 22 or k == 45:  # mode or clear
                log.info("Quit from empty menu")
                return
            continue

        if k == 34:  # down
            if sel < len(programs) - 1:
                sel += 1
                if sel >= top + PV:
                    top = sel - PV + 1
                draw_menu(programs, sel, top)
        elif k == 25:  # up
            if sel > 0:
                sel -= 1
                if sel < top:
                    top = sel
                draw_menu(programs, sel, top)
        elif k == 105:  # enter
            log.info("Selected: %s", programs[sel]["name"])
            run_program_from_menu(programs[sel])
            # Return to menu after program exits
            log.info("Returned to menu")
            draw_menu(programs, sel, top)
        elif k == 22:  # mode = quit
            log.info("Quit via MODE key")
            return
        elif k == 45:  # clear = quit
            log.info("Quit via CLEAR key")
            return

# ── Boot sequence ──
def boot_screen():
    """Show the rEVOluTion boot/scan screen."""
    import ti_draw
    import pygame

    ti_draw.clear()
    ti_draw.set_color(0, 0, 0)
    ti_draw.draw_text(108, 110, "rEVOluTion")

    # Progress bar
    bar_x = 108
    bar_w = 100
    bar_y = 128
    for i in range(20):
        pct = int(bar_x + (i / 19) * bar_w)
        ti_draw.set_color(0, 0, 0)
        try:
            ti_draw.fill_rect(bar_x, bar_y, pct - bar_x, 2)
        except:
            ti_draw.draw_line(bar_x, bar_y, pct, bar_y)
        pygame.time.wait(30)

    log.info("Boot screen complete")
    pygame.time.wait(200)

# ── Direct run mode ──
def direct_run(filepath):
    """Run a single program without the menu."""
    log.info("Direct mode: %s", filepath)
    stub_A_module()
    try:
        mod = load_program_file(filepath)
        name = getattr(mod, "NAME", os.path.basename(filepath))
        log.info("Loaded: %s", name)

        code = getattr(mod, "CODE", None)
        if code:
            log.info("CODE: %d bytes (skipped)", len(code))

        draw_fn = getattr(mod, "DRAW", None)
        if draw_fn:
            log.info("Running DRAW()...")
            t0 = time.time()
            draw_fn()
            log.info("DRAW() done in %.2fs", time.time() - t0)
        else:
            log.warning("No DRAW function found")
    except Exception as e:
        log.error("Error: %s", e, exc_info=True)

    # Keep window open
    import pygame
    log.info("Program finished. Close window or press any key.")
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                running = False
        pygame.time.wait(16)

def load_program_file(filepath):
    filepath = os.path.abspath(filepath)
    prog_dir = os.path.dirname(filepath)
    prog_name = os.path.splitext(os.path.basename(filepath))[0]
    if prog_dir not in sys.path:
        sys.path.append(prog_dir)
    spec = importlib.util.spec_from_file_location(prog_name, filepath)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[prog_name] = mod
    spec.loader.exec_module(mod)
    return mod

def install_fb_hooks():
    """Patch time.sleep and ti_system.get_key/wait_key to re-render framebuffer.

    This must run BEFORE any program is loaded, so that
    'from time import sleep' captures the patched version.
    """
    import time as _time
    import ti_system

    # Get fb_state from the stub A module
    A = sys.modules.get("A")
    if A is None:
        return
    fb = A._fb_state

    # Patch time.sleep — re-render fb after each sleep
    _real_sleep = _time.sleep
    def _hooked_sleep(secs):
        _real_sleep(secs)
        if fb["active"] and fb.get("render"):
            fb["render"]()
    _time.sleep = _hooked_sleep
    log.debug("Hooked time.sleep for framebuffer re-render")

    # Patch ti_system.get_key — re-render fb on each poll
    _real_get_key = ti_system.get_key
    def _hooked_get_key(nonblock=0):
        result = _real_get_key(nonblock)
        if fb["active"] and fb.get("render"):
            fb["render"]()
        return result
    ti_system.get_key = _hooked_get_key
    log.debug("Hooked ti_system.get_key for framebuffer re-render")

    # Patch ti_system.wait_key — re-render fb before waiting
    _real_wait_key = ti_system.wait_key
    def _hooked_wait_key():
        if fb["active"] and fb.get("render"):
            fb["render"]()
        return _real_wait_key()
    ti_system.wait_key = _hooked_wait_key
    log.debug("Hooked ti_system.wait_key for framebuffer re-render")

# ── Main ──
def main():
    log.info("=" * 50)
    log.info("TI-84 Evo Emulator starting")
    log.info("=" * 50)

    # Parse args
    direct_mode = False
    target_file = None
    search_dir = None

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] in ("--direct", "--no-sim"):
            direct_mode = True
            log.info("Direct mode enabled")
        elif args[i] == "--dir":
            i += 1
            if i < len(args):
                search_dir = args[i]
        elif not args[i].startswith("-"):
            target_file = args[i]
        i += 1

    # Init
    screen = setup_pygame()
    patch_modules()
    apply_scale()
    stub_A_module()
    install_fb_hooks()

    if direct_mode and target_file:
        direct_run(target_file)
    else:
        # Full simulation mode
        log.info("Full simulation mode")
        boot_screen()

        # Discover programs
        if search_dir:
            programs = discover_programs(search_dir)
        elif target_file:
            # If a directory is passed, search there
            if os.path.isdir(target_file):
                programs = discover_programs(target_file)
            else:
                # Search in the target file's directory
                programs = discover_programs(os.path.dirname(os.path.abspath(target_file)))
        else:
            # Search in emulator dir, then local examples/ and repo-root examples/
            programs = discover_programs()
            emu_dir = os.path.dirname(os.path.abspath(__file__))
            for edir in [os.path.join(emu_dir, "examples"),
                         os.path.join(emu_dir, "..", "examples")]:
                edir = os.path.normpath(edir)
                if os.path.isdir(edir):
                    programs += discover_programs(edir)

        # Run menu
        menu_loop(programs)

    log.info("Emulator shutting down")
    import pygame
    pygame.quit()
    log.info("Goodbye")

if __name__ == "__main__":
    main()
