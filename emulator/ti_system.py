"""TI-84 Evo ti_system module emulator."""
import pygame
import json
import os
import time

# Key code mapping: PC key -> Evo key code
_KEY_MAP = {
    # --- verified against real hardware (CREATEUI.md) ---
    pygame.K_UP: 25,
    pygame.K_DOWN: 34,
    pygame.K_LEFT: 24,
    pygame.K_RIGHT: 26,
    pygame.K_RETURN: 105,
    pygame.K_KP_ENTER: 105,
    pygame.K_ESCAPE: 45,       # clear
    pygame.K_BACKSPACE: 45,    # clear (alt)
    pygame.K_DELETE: 23,       # del

    # --- NOT verified on hardware: placeholders, likely wrong ---
    pygame.K_TAB: 22,          # mode
    pygame.K_SPACE: 21,        # 2nd
    pygame.K_0: 142, pygame.K_1: 143, pygame.K_2: 144, pygame.K_3: 145,
    pygame.K_4: 146, pygame.K_5: 147, pygame.K_6: 148, pygame.K_7: 149,
    pygame.K_8: 150, pygame.K_9: 151,
    pygame.K_PLUS: 112, pygame.K_MINUS: 113, pygame.K_ASTERISK: 114, pygame.K_SLASH: 115,
    pygame.K_a: 65, pygame.K_b: 66, pygame.K_c: 67, pygame.K_d: 68, pygame.K_e: 69,
    pygame.K_f: 70, pygame.K_g: 71, pygame.K_h: 72, pygame.K_i: 73, pygame.K_j: 74,
    pygame.K_k: 75, pygame.K_l: 76, pygame.K_m: 77, pygame.K_n: 78, pygame.K_o: 79,
    pygame.K_p: 80, pygame.K_q: 81, pygame.K_r: 82, pygame.K_s: 83, pygame.K_t: 84,
    pygame.K_u: 85, pygame.K_v: 86, pygame.K_w: 87, pygame.K_x: 88, pygame.K_y: 89,
    pygame.K_z: 90,
}

# Persistent storage file
_STORAGE_FILE = os.path.join(os.path.dirname(__file__), ".evo_storage.json")
_storage = None

def _load_storage():
    global _storage
    if _storage is None:
        try:
            with open(_STORAGE_FILE, "r") as f:
                _storage = json.load(f)
        except:
            _storage = {}
    return _storage

def _save_storage():
    if _storage is not None:
        with open(_STORAGE_FILE, "w") as f:
            json.dump(_storage, f)

def _pump_events():
    """Process pygame events to keep window responsive."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit(0)
        if event.type == pygame.KEYDOWN:
            return event.key
    return None

def wait_key():
    """Block until a key is pressed. Returns Evo key code."""
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit(0)
            if event.type == pygame.KEYDOWN:
                code = _KEY_MAP.get(event.key, 0)
                if code > 0:
                    return code
        pygame.time.wait(16)  # ~60fps polling

def get_key(nonblock=0):
    """Get key press. If nonblock=0, returns 0 if no key pressed."""
    _pump_events()
    keys = pygame.key.get_pressed()
    for pg_key, evo_code in _KEY_MAP.items():
        if keys[pg_key]:
            return evo_code
    return 0

def disp_at(row, text, style="left"):
    """Display text at a row in the shell-style display."""
    s = pygame.display.get_surface()
    font = pygame.font.SysFont("monospace", 14)
    y = int(row) * 16
    rendered = font.render(str(text), True, (0, 0, 0))
    s.blit(rendered, (0, y))
    pygame.display.flip()

def disp_clr():
    """Clear the shell display."""
    s = pygame.display.get_surface()
    s.fill((255, 255, 255))
    pygame.display.flip()

def disp_cursor(row, col=0):
    """Set cursor position (no-op in emulator)."""
    pass

def store_list(name, data):
    """Store a TI list variable (persists to disk)."""
    storage = _load_storage()
    storage[str(name)] = list(data)
    _save_storage()

def recall_list(name):
    """Recall a stored TI list variable."""
    storage = _load_storage()
    key = str(name)
    if key in storage:
        return list(storage[key])
    return None

def eval_function(name, x):
    """Evaluate a calculator function (stub)."""
    return 0
