# =====================================================================
#  rEVOluTion program template
#
#  HOW TO USE:
#   1. Copy this file and rename it to a single UNUSED letter, B-Z
#      (A is the launcher; B, G, I ship as examples). Or give it a
#      name ending in EC, e.g. SNAKEEC.py.
#   2. Change NAME / DESC below and write your code inside DRAW().
#   3. Transfer it to the calculator's Archive (same place as A.py
#      and _R.py).
#   4. Run it directly (prgm -> Python App -> your file), or boot
#      rEVOluTion (run A) and select it from the menu.
#
#  REQUIRES: _R.py (the rEViVE runtime) must be in Archive on the
#  calculator. It's included in the rEVOluTion.zip download.
# =====================================================================


# ---- Launcher attributes (optional — only needed for the menu) ----

NAME = "My Program"      # name in the menu       (optional; defaults to filename)
DESC = "What it does"    # line in the status bar (optional)

# CODE must be valid ARM Thumb machine code: a bytearray/bytes, even
# length, at least 2 bytes. The launcher only uses it to confirm you're
# a real program -- you do NOT need to write native code to make one.
# This stub is:   movs r0, #85   (0x2055)
#                 bx   lr        (0x4770)
# ...a tiny function that returns 85. Leave it exactly as-is.
CODE = bytearray([0x55, 0x20, 0x70, 0x47])


# ---- Entry point ----
# If launched from the rEVOluTion menu, the launcher calls DRAW().
# If run standalone, Python runs the whole file top-to-bottom.
# This template works both ways.

def DRAW():
    import gc
    import _R
    from ti_draw import clear, set_color, draw_text, draw_line
    from ti_system import wait_key

    gc.enable()  # GC is off when launched from the menu — re-enable it

    # Boot the jailbreak (safe to call even if A already booted it —
    # _R.boot() returns True immediately if already booted)
    if not _R.boot():
        clear(); set_color(200, 0, 0)
        draw_text(10, 80, "rEViVE boot failed")
        wait_key(); return

    # --- Evo key codes (see docs/CREATEUI.md) ---
    K_UP, K_DN, K_LT, K_RT = 25, 34, 24, 26
    K_ENT, K_CLR, K_DEL    = 105, 45, 23

    # --- Screen facts ---
    #   Full screen : 320 x 240
    #   Your area   : 320 x 210   (top 30px is reserved by the system)
    #   draw_text(x, y, s) anchors at the TOP-LEFT of the text, so y is
    #   the top edge, not the baseline. Font is fixed, ~8-10px per char.

    # --- rEViVE API (import _R) ---
    #   _R.boot()           fire the jailbreak (3 retries), True/False
    #   _R.run(code)        execute ARM Thumb bytearray, returns int
    #   _R.sram_addr(buf)   physical SRAM address of a bytearray
    #   _R.fb_start(buf)    redirect display to your framebuffer
    #   _R.fb_stop()        restore normal display
    #   _R.safe_gc()        GC safely (parks ARW first)
    #   _R.arw_ok()         health check on exploit state
    #   _R.safe_r32(addr)   read 32-bit from any address
    #   _R.safe_w32(a, v)   write 32-bit to any address

    # ---------------------------- helpers ----------------------------

    def title(text):
        # fill_rect is unreliable for erasing, so build the title bar
        # from lines. fill_rect DOES work for drawing black.
        set_color(0, 0, 0)
        for dy in range(22):
            draw_line(6, 2 + dy, 314, 2 + dy)
        set_color(255, 255, 255)
        draw_text(115, 22, text)

    def box(x, y, w, h, color):
        # Filled rectangle via horizontal lines. Keep boxes small --
        # each line is its own draw call and big fills are slow.
        set_color(*color)
        for dy in range(h):
            draw_line(x, y + dy, x + w, y + dy)

    def erase_text(x, y, text):
        # "Erase" by redrawing the same text in white -- much faster
        # than clearing and repainting the whole screen.
        set_color(255, 255, 255)
        draw_text(x, y, text)

    # ------------------------- initial screen ------------------------

    gc.collect()                 # free memory before drawing
    clear()                      # clear to white
    title("My Program")

    msg = "Hello from my program!"
    set_color(0, 0, 0)
    draw_text(14, 60, msg)

    set_color(120, 120, 120)     # gray key hints along the bottom
    draw_text(14, 204, "enter:action   clear:exit")

    # ---------------------------- input loop -------------------------
    #
    # wait_key() blocks until a key is pressed and returns its code.
    # For real-time programs (games, animation) poll instead -- get_key
    # returns 0 when nothing is pressed and never blocks:
    #
    #     from ti_system import get_key
    #     import time
    #     while True:
    #         k = get_key(0)
    #         # ...update and redraw one frame, then check keys...
    #         time.sleep(0.05)
    #
    while True:
        k = wait_key()

        if k == K_CLR:
            return               # exit back to the launcher

        if k == K_ENT:
            erase_text(14, 60, msg)       # wipe the current line...
            msg = "You pressed enter!"
            set_color(0, 0, 0)
            draw_text(14, 60, msg)        # ...and draw the new one
