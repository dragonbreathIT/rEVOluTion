NAME="Hello World"
DESC="Example program"
CODE=bytearray([0x55,0x20,0x70,0x47])

def DRAW():
  import gc
  import _R
  from ti_draw import draw_text,clear,set_color,draw_line
  from ti_system import wait_key

  if not _R.boot():
    clear();set_color(200,0,0)
    draw_text(10,80,"rEViVE boot failed");wait_key();return

  clear()
  set_color(0,0,0)
  draw_text(10,20,"Hello from rEVOluTion!")
  set_color(120,120,120)
  draw_text(10,44,"This is a demo program.")
  draw_text(10,60,"It shows how to use the APIs:")

  set_color(0,0,0)
  y=84
  # Demo: sram_addr
  buf=bytearray(16)
  ba=_R.sram_addr(buf)
  draw_text(10,y,"sram_addr: "+hex(ba))
  y+=16

  # Demo: arw_ok
  ok=_R.arw_ok()
  draw_text(10,y,"ARW: "+("OK" if ok else "BAD"))
  y+=16

  # Demo: free RAM
  try:
    f=gc.mem_free()
    draw_text(10,y,"Free: "+str(f//1024)+"K")
  except:
    draw_text(10,y,"Free: ?")
  y+=20

  # Demo: framebuffer
  set_color(120,120,120)
  draw_text(10,y,"[enter] = framebuffer demo")
  y+=16
  draw_text(10,y,"[clear] = exit")

  k=wait_key()
  if k!=105:return

  # Framebuffer demo
  gc.collect()
  fb=bytearray(38400)  # 80x240
  # Draw a gradient
  W=len(fb)//480
  for x in range(W):
    for y in range(240):
      # RGB565: red gradient left-right
      r=x*31//W
      g=y*63//240
      c=(r<<11)|(g<<5)
      o=x*480+y*2
      fb[o]=c&0xFF;fb[o+1]=(c>>8)&0xFF

  ba=_R.fb_start(fb)
  wait_key()
  _R.fb_stop()
  del fb
  gc.collect()
