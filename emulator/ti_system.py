"""TI-84 Evo ti_system module emulator.

Key codes follow the calculator's row*10+col physical layout:
  Row 2: 2nd=21, mode=22, del=23, left=24, up=25, right=26
  Row 3: alpha=31, xt0n=32, stat=33, down=34
  Row 4: math=41, apps=42, prgm=43, clear=45
  Row 7: log=71, 7=72, 8=73, 9=74, multiply=75
  Row 8: ln=81, 4=82, 5=83, 6=84, subtract=85
  Row 9: sto=91, 1=92, 2=93, 3=94, add=95
  Row 10: on=101, 0=102, dot=103, neg=104, enter=105
"""
import pygame
import json
import os
import time

# PC key -> Evo key code (row*10 + col)
_KEY_MAP = {
    # Navigation
    pygame.K_UP: 25,
    pygame.K_DOWN: 34,
    pygame.K_LEFT: 24,
    pygame.K_RIGHT: 26,
    pygame.K_RETURN: 105,
    pygame.K_KP_ENTER: 105,
    # Control keys
    pygame.K_ESCAPE: 45,       # clear
    pygame.K_BACKSPACE: 45,    # clear (alt)
    pygame.K_TAB: 22,          # mode
    pygame.K_SPACE: 21,        # 2nd
    pygame.K_DELETE: 23,       # del
    # Number keys (row 7-10)
    pygame.K_0: 102,
    pygame.K_1: 92,
    pygame.K_2: 93,
    pygame.K_3: 94,
    pygame.K_4: 82,
    pygame.K_5: 83,
    pygame.K_6: 84,
    pygame.K_7: 72,
    pygame.K_8: 73,
    pygame.K_9: 74,
    # Numpad
    pygame.K_KP_0: 102,
    pygame.K_KP_1: 92,
    pygame.K_KP_2: 93,
    pygame.K_KP_3: 94,
    pygame.K_KP_4: 82,
    pygame.K_KP_5: 83,
    pygame.K_KP_6: 84,
    pygame.K_KP_7: 72,
    pygame.K_KP_8: 73,
    pygame.K_KP_9: 74,
    # Math ops
    pygame.K_PLUS: 95,
    pygame.K_MINUS: 85,
    pygame.K_ASTERISK: 75,
    pygame.K_SLASH: 65,
    pygame.K_KP_PLUS: 95,
    pygame.K_KP_MINUS: 85,
    pygame.K_KP_MULTIPLY: 75,
    pygame.K_KP_DIVIDE: 65,
    pygame.K_PERIOD: 103,
    # Function keys (row 1)
    pygame.K_F1: 11,   # y=
    pygame.K_F2: 12,   # window
    pygame.K_F3: 13,   # zoom
    pygame.K_F4: 14,   # trace
    pygame.K_F5: 15,   # graph
    # Other rows
    pygame.K_LSHIFT: 31,     # alpha
    pygame.K_RSHIFT: 31,     # alpha
    pygame.K_HOME: 41,       # math
    pygame.K_END: 42,        # apps
    pygame.K_PAGEUP: 43,     # prgm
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
        pygame.time.wait(16)

def get_key(nonblock=0):
    """Get key press. If nonblock=0, returns 0 if no key pressed."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit(0)
        if event.type == pygame.KEYDOWN:
            code = _KEY_MAP.get(event.key, 0)
            if code > 0:
                return code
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

def store_real(name, value):
    """Store a TI real variable (emulated via JSON storage)."""
    storage = _load_storage()
    storage["_real_" + str(name)] = float(value)
    _save_storage()

def recall_real(name):
    """Recall a stored TI real variable."""
    storage = _load_storage()
    key = "_real_" + str(name)
    if key in storage:
        return float(storage[key])
    return 0.0

def eval_function(name, x):
    """Evaluate a calculator function (stub)."""
    return 0
