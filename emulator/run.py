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
    """Provide stub 'A' module so programs can import from A."""
    stub = types.ModuleType("A")
    stub.run = lambda code: (log.debug("A.run() called (%d bytes, skipped)", len(code)), None)[1]
    stub.safe_gc = lambda: None
    stub._pk = lambda: None
    stub._arw = None
    stub._cba = 0
    stub._m = None
    stub._hdr = 0
    stub.w32 = lambda m, o, v: None
    stub.fb_start = lambda: (log.debug("A.fb_start() called (stub)"), (None, 0))[1]
    stub.fb_stop = lambda fb, orig: log.debug("A.fb_stop() called (stub)")
    stub.VER = VER
    sys.modules["A"] = stub
    log.debug("Stub A module registered")

# ── Program discovery ──
def discover_programs(search_dir=None):
    """Find rEVOluTion-compatible .py files."""
    if search_dir is None:
        search_dir = os.path.dirname(os.path.abspath(__file__))
    log.info("Discovering programs in: %s", search_dir)
    programs = []
    skip = {"run", "ti_draw", "ti_system", "ti_plotlib", "__init__"}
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
            # Search in emulator directory and examples/
            programs = discover_programs()
            examples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples")
            if os.path.isdir(examples_dir):
                programs += discover_programs(examples_dir)

        # Run menu
        menu_loop(programs)

    log.info("Emulator shutting down")
    import pygame
    pygame.quit()
    log.info("Goodbye")

if __name__ == "__main__":
    main()
