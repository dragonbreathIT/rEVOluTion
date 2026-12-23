#!/usr/bin/env python3
"""
TI-84 Evo Python Emulator
Run rEVOluTion programs on your PC.

Usage: python run.py PROGRAM.py
       python run.py              (opens file picker)

Keys:
  Arrow keys  = Calculator arrows (up=1, down=4, left=2, right=3)
  Enter       = Enter (5)
  Escape/Bksp = Clear (9)
  Tab         = Mode (22)
  Space       = 2nd (21)
  Letters     = Alpha keys
  Numbers     = Number keys
"""
import sys
import os
import importlib
import importlib.util

# Screen dimensions matching real TI-84 Evo
SCREEN_W = 320
SCREEN_H = 240
SCALE = 2  # 2x scale for visibility on PC

def setup_pygame():
    """Initialize pygame with Evo-sized window."""
    import pygame
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W * SCALE, SCREEN_H * SCALE))
    pygame.display.set_caption("TI-84 Evo Emulator")
    screen.fill((255, 255, 255))
    pygame.display.flip()
    return screen

def patch_modules():
    """Inject our mock ti_draw/ti_system/ti_plotlib modules."""
    emu_dir = os.path.dirname(os.path.abspath(__file__))
    # Add emulator dir to front of path so our mocks take priority
    if emu_dir not in sys.path:
        sys.path.insert(0, emu_dir)
    # Pre-import to ensure they're in sys.modules
    import ti_draw
    import ti_system
    import ti_plotlib

def apply_scale():
    """Monkey-patch ti_draw to handle 2x scaling."""
    if SCALE == 1:
        return
    import ti_draw
    import pygame

    real_surface = pygame.display.get_surface()
    # Create an internal surface at native resolution
    native = pygame.Surface((SCREEN_W, SCREEN_H))
    native.fill((255, 255, 255))
    ti_draw._native_surface = native

    # Override _get_surface to return native surface
    original_get = ti_draw._get_surface
    def scaled_get():
        original_get()  # init fonts
        return native
    ti_draw._get_surface = scaled_get

    # Override _update to scale and blit
    def scaled_update():
        scaled = pygame.transform.scale(native, (SCREEN_W * SCALE, SCREEN_H * SCALE))
        real_surface.blit(scaled, (0, 0))
        pygame.display.flip()
    ti_draw._update = scaled_update

    # Also need to patch clear to clear the native surface
    original_clear = ti_draw.clear
    def scaled_clear():
        native.fill((255, 255, 255))
        scaled_update()
    ti_draw.clear = scaled_clear

def load_program(filepath):
    """Load a rEVOluTion program module."""
    filepath = os.path.abspath(filepath)
    prog_dir = os.path.dirname(filepath)
    prog_name = os.path.splitext(os.path.basename(filepath))[0]

    # Add program's directory to path so it can import siblings
    if prog_dir not in sys.path:
        sys.path.append(prog_dir)

    spec = importlib.util.spec_from_file_location(prog_name, filepath)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[prog_name] = mod
    spec.loader.exec_module(mod)
    return mod

def run_program(mod):
    """Execute a rEVOluTion program's DRAW function."""
    name = getattr(mod, "NAME", mod.__name__)
    print(f"Running: {name}")

    # Skip CODE (ARM shellcode, not applicable on PC)
    code = getattr(mod, "CODE", None)
    if code:
        print(f"  CODE: {len(code)} bytes (skipped, ARM only)")

    # Run DRAW
    draw = getattr(mod, "DRAW", None)
    if draw:
        print(f"  Running DRAW()...")
        try:
            draw()
        except SystemExit:
            pass
        except Exception as e:
            print(f"  DRAW error: {e}")
    else:
        print(f"  No DRAW function found")

def show_help():
    """Show a help screen in the emulator window."""
    import ti_draw
    ti_draw.clear()
    ti_draw.set_color(0, 0, 0)
    ti_draw.draw_text(10, 20, "TI-84 Evo Emulator")
    ti_draw.draw_text(10, 45, "No program specified.")
    ti_draw.draw_text(10, 65, "Usage:")
    ti_draw.draw_text(10, 85, "  python run.py PROGRAM.py")
    ti_draw.draw_text(10, 115, "Key mapping:")
    ti_draw.draw_text(10, 135, "  Arrows = nav")
    ti_draw.draw_text(10, 155, "  Enter  = select")
    ti_draw.draw_text(10, 175, "  Esc    = clear")
    ti_draw.draw_text(10, 195, "  Tab    = mode")
    ti_draw.draw_text(10, 215, "  Space  = 2nd")
    import ti_system
    ti_system.wait_key()

def main():
    screen = setup_pygame()
    patch_modules()
    apply_scale()

    if len(sys.argv) < 2:
        show_help()
        return

    filepath = sys.argv[1]
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    # Provide a stub 'A' module so programs can import from A
    # (for run, safe_gc, etc. — they won't work but won't crash the import)
    import types
    stub_A = types.ModuleType("A")
    stub_A.run = lambda code: None
    stub_A.safe_gc = lambda: None
    stub_A._pk = lambda: None
    stub_A._arw = None
    stub_A._cba = 0
    stub_A._m = None
    stub_A._hdr = 0
    stub_A.w32 = lambda m, o, v: None
    stub_A.fb_start = lambda: (None, 0)
    stub_A.fb_stop = lambda fb, orig: None
    sys.modules["A"] = stub_A

    mod = load_program(filepath)
    run_program(mod)

    # Keep window open after DRAW returns
    import pygame
    print("Program finished. Close window or press any key.")
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                running = False
        pygame.time.wait(16)

    pygame.quit()

if __name__ == "__main__":
    main()
