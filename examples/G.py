NAME="Snake"
DESC="Full-screen snake"
CODE=bytearray([0x55,0x20,0x70,0x47])

def DRAW():
  import gc
  import _R
  from ti_system import get_key,wait_key
  import time

  if not _R.boot():return

  _R.safe_gc()
  gc.enable()
  fb=None;W=0
  for w in [240,160,80]:
    try:
      fb=bytearray(w*480);W=w;break
    except:gc.collect()
  if fb is None:
    gc.disable();return
  gc.disable()

  CS=8;COLS=W//CS;ROWS=30

  def fcell(c,r,cl,ch):
    x0=c*CS;y0=r*CS
    for dx in range(CS):
      o=(x0+dx)*480+y0*2
      for dy in range(CS):
        fb[o]=cl;fb[o+1]=ch
        o+=2

  snake=[(COLS//2,15),(COLS//2-1,15),(COLS//2-2,15)]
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

  ba=_R.fb_start(fb)

  K_UP=25;K_DN=34;K_LT=24;K_RT=26;K_CLR=45
  spd=0.10

  try:
    while True:
      time.sleep(spd)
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
        fcell(tc,tr,0,0)
  finally:
    _R.fb_stop()

  del fb
  gc.enable();gc.collect()

  if score<0:return
  from ti_draw import draw_text,clear,set_color
  clear()
  set_color(0,0,0)
  draw_text(100,80,"GAME OVER")
  draw_text(110,110,"Score: "+str(score))
  set_color(140,140,140)
  draw_text(80,150,"any key to exit")
  wait_key()
