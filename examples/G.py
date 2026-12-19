NAME="Snake"
DESC="Full-screen snake"
CODE=bytearray([0x55,0x20,0x70,0x47])

def DRAW():
  from A import _arw,_m,_hdr,_pk,w32,r32
  from ti_system import get_key,wait_key
  from ti_draw import clear
  from time import sleep

  clear()

  # Read firmware FB address from UPBASE
  w32(_m,_hdr+12,0x40004000)
  w32(_m,_hdr+8,0x100)
  fba=r32(_arw,0x10)

  # Remap ARW to firmware FB — zero allocation
  w32(_m,_hdr+12,fba)
  w32(_m,_hdr+8,153600)

  CS=8;COLS=40;ROWS=30

  def fcell(c,r,cl,ch):
    x0=c*CS;y0=r*CS
    for dx in range(CS):
      o=(x0+dx)*480+y0*2
      for dy in range(CS):
        _arw[o]=cl;_arw[o+1]=ch
        o+=2

  snake=[(20,15),(19,15),(18,15)]
  ddx=1;ddy=0;score=0

  seed=[37]
  def rng(mx):
    seed[0]=(seed[0]*1103515245+12345)&0x7FFFFFFF
    return seed[0]%mx
  try:
    from time import ticks_ms
    seed[0]=ticks_ms()
  except:pass

  def pfood():
    for _ in range(200):
      fc=rng(COLS);fr=rng(ROWS)
      if (fc,fr) not in snake:return fc,fr
    return 0,0

  for c,r in snake:fcell(c,r,0xE0,0x07)
  fx,fy=pfood()
  fcell(fx,fy,0x00,0xF8)

  K_UP=25;K_DN=34;K_LT=24;K_RT=26;K_CLR=45
  spd=0.10

  try:
    while True:
      sleep(spd)
      k=get_key(0)
      if k==K_CLR:score=-1;break
      if k==K_UP and ddy!=1:ddx=0;ddy=-1
      elif k==K_DN and ddy!=-1:ddx=0;ddy=1
      elif k==K_LT and ddx!=1:ddx=-1;ddy=0
      elif k==K_RT and ddx!=-1:ddx=1;ddy=0

      hc,hr=snake[0]
      nc=hc+ddx;nr=hr+ddy
      if nc<0 or nc>=COLS or nr<0 or nr>=ROWS:break
      if (nc,nr) in snake:break

      snake.insert(0,(nc,nr))
      fcell(nc,nr,0xE0,0x07)

      if nc==fx and nr==fy:
        score+=1
        if spd>0.05:spd-=0.004
        fx,fy=pfood()
        fcell(fx,fy,0x00,0xF8)
      else:
        tc,tr=snake.pop()
        fcell(tc,tr,0xFF,0xFF)
  finally:
    w32(_m,_hdr+12,0x20000000)
    w32(_m,_hdr+8,0x00100000)
    _pk()

  if score<0:return
  from ti_draw import draw_text,set_color
  clear()
  set_color(0,0,0)
  draw_text(100,80,"GAME OVER")
  draw_text(110,110,"Score: "+str(score))
  set_color(140,140,140)
  draw_text(80,150,"any key to exit")
  wait_key()
