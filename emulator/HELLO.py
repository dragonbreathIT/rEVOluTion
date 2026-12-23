NAME = "Hello World"
CODE = bytearray(b'\x00\xBF\x70\x47')

def DRAW():
    from ti_draw import clear, draw_text, set_color, fill_rect, draw_rect
    from ti_system import wait_key

    clear()

    # Draw a border
    set_color(0, 0, 200)
    draw_rect(5, 5, 310, 230)
    draw_rect(6, 6, 308, 228)

    # Title
    set_color(0, 0, 0)
    draw_text(80, 40, "rEVOluTion")
    draw_text(60, 60, "TI-84 Evo Jailbreak")

    # Color bars
    for i in range(8):
        r = (i & 1) * 255
        g = ((i >> 1) & 1) * 255
        b = ((i >> 2) & 1) * 255
        set_color(r, g, b)
        fill_rect(30 + i * 33, 100, 30, 30)

    # Info
    set_color(0, 0, 0)
    draw_text(30, 150, "Screen: 320x240")
    draw_text(30, 170, "ARM Cortex-M33 @ 156MHz")
    draw_text(30, 190, "Press any key to exit")

    wait_key()
