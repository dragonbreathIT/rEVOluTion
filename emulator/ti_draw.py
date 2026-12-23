"""TI-84 Evo ti_draw module emulator."""
import pygame
import math

# Screen constants matching real Evo
SCREEN_W = 320
SCREEN_H = 240
DRAW_AREA_Y = 30  # draw area starts below header
DRAW_AREA_H = 210

# Internal state
_surface = None
_color = (0, 0, 0)
_pen_size = 1
_font = None
_font_small = None

def _get_surface():
    global _surface, _font, _font_small
    if _surface is None:
        _surface = pygame.display.get_surface()
    if _font is None:
        _font = pygame.font.SysFont("monospace", 14)
    if _font_small is None:
        _font_small = pygame.font.SysFont("monospace", 11)
    return _surface

def _update():
    try:
        pygame.display.flip()
    except pygame.error:
        raise SystemExit(0)

def _clamp_color(r, g, b):
    return (max(0, min(255, int(r))),
            max(0, min(255, int(g))),
            max(0, min(255, int(b))))

def set_color(r, g, b):
    global _color
    _color = _clamp_color(r, g, b)

def clear():
    s = _get_surface()
    s.fill((255, 255, 255))
    _update()

def draw_text(x, y, text):
    s = _get_surface()
    f = _font
    # Anti-aliasing OFF to match calculator and avoid white-erase ghosts
    rendered = f.render(str(text), False, _color)
    s.blit(rendered, (int(x), int(y)))
    _update()

def draw_line(x1, y1, x2, y2):
    s = _get_surface()
    pygame.draw.line(s, _color, (int(x1), int(y1)), (int(x2), int(y2)), _pen_size)
    _update()

def draw_rect(x, y, w, h):
    s = _get_surface()
    pygame.draw.rect(s, _color, (int(x), int(y), int(w), int(h)), _pen_size)
    _update()

def fill_rect(x, y, w, h):
    s = _get_surface()
    pygame.draw.rect(s, _color, (int(x), int(y), int(w), int(h)), 0)
    _update()

def draw_circle(x, y, r):
    s = _get_surface()
    pygame.draw.circle(s, _color, (int(x), int(y)), int(r), _pen_size)
    _update()

def fill_circle(x, y, r):
    s = _get_surface()
    pygame.draw.circle(s, _color, (int(x), int(y)), int(r), 0)
    _update()

def draw_arc(x, y, rx, ry, start, end):
    s = _get_surface()
    rect = (int(x - rx), int(y - ry), int(rx * 2), int(ry * 2))
    start_rad = math.radians(start)
    end_rad = math.radians(end)
    pygame.draw.arc(s, _color, rect, start_rad, end_rad, _pen_size)
    _update()

def fill_arc(x, y, rx, ry, start, end):
    # pygame doesn't have fill_arc natively, approximate with polygon
    s = _get_surface()
    points = [(int(x), int(y))]
    for angle in range(int(start), int(end) + 1, 2):
        rad = math.radians(angle)
        px = x + rx * math.cos(rad)
        py = y - ry * math.sin(rad)
        points.append((int(px), int(py)))
    if len(points) > 2:
        pygame.draw.polygon(s, _color, points, 0)
    _update()

def set_pen(size="thin", style="solid"):
    global _pen_size
    if size == "thin":
        _pen_size = 1
    elif size == "medium":
        _pen_size = 2
    elif size == "thick":
        _pen_size = 3
    else:
        try:
            _pen_size = int(size)
        except:
            _pen_size = 1

def set_window(xmin, xmax, ymin, ymax):
    # Graph window coordinates - not commonly used in rEVOluTion programs
    pass

def use_buffer():
    # Not supported on real Evo either
    raise Exception("Unsupported operation")

def paint_buffer():
    raise Exception("Unsupported operation")

def get_screen_coord(x, y):
    return (x, y)

def get_window_coord(x, y):
    return (x, y)

def plot_xy(x, y, mark=1):
    """Plot a single point with a marker (stub — draws a small dot)."""
    s = _get_surface()
    pygame.draw.circle(s, _color, (int(x), int(y)), max(2, _pen_size))
    _update()
