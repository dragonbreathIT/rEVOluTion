# A.py - rEVOluTion v3.1
import gc,sys
from time import sleep
gc.collect()

_gfx=False
try:
  from ti_draw import *
  _gfx=True
except:pass
from ti_system import *

VER="v3.1"
K_UP=25;K_DN=34;K_ENT=105;K_CLR=45;K_DEL=23
VIS=6;MTOP=50;MROW=18
PX=210

# ========== BOOT ==========
def _boot():
  if not _gfx:
    disp_clr();disp_cursor(0)
    disp_at(5,"rEVOluTion","center")
    disp_at(7,"Loading...","center")
    sleep(1)
    return
  clear()
  txt="rEVOluTion"
  bx=115;by=88
  # Cursor blink
  for _ in range(3):
    set_color(0,0,0)
    draw_text(bx,by,"_")
    sleep(0.12)
    set_color(255,255,255)
    draw_text(bx,by,"_")
    sleep(0.08)
  # Type text
  for i in range(1,len(txt)+1):
    set_color(0,0,0)
    draw_text(bx,by,txt[:i])
    sleep(0.045)
  sleep(0.2)

_bx=115;_by=106;_bw=100
def _bar_init():
  if not _gfx:return
  set_color(180,180,180)
  draw_line(_bx,_by,_bx+_bw,_by)
  draw_line(_bx,_by+6,_bx+_bw,_by+6)
  draw_line(_bx,_by,_bx,_by+6)
  draw_line(_bx+_bw,_by,_bx+_bw,_by+6)

def _bar_set(pct):
  if not _gfx:return
  x2=_bx+2+(_bw-4)*pct//100
  set_color(0,0,0)
  for dy in range(4):
    draw_line(_bx+2,_by+2+dy,x2,_by+2+dy)

def _warn(cx,ty):
  """Draw big red warning triangle with !"""
  set_color(200,40,40)
  for t in range(3):
    draw_line(cx,ty+t,cx-26-t,ty+44)
    draw_line(cx,ty+t,cx+26+t,ty+44)
  for t in range(3):
    draw_line(cx-27,ty+44+t,cx+27,ty+44+t)
  # ! stem
  set_color(0,0,0)
  for dx in range(3):
    draw_line(cx-1+dx,ty+14,cx-1+dx,ty+30)
  # ! dot
  for dx in range(3):
    draw_line(cx-1+dx,ty+34,cx-1+dx,ty+37)

_launches=0

def _memfree():
  try:
    f=gc.mem_free()
    if f>1024:return str(f//1024)+"K"
    return str(f)+"B"
  except:return "?"

def _crash_report(title,lines,src):
  """Full crash report screen"""
  if _gfx:
    clear()
    set_color(0,0,0)
    draw_text(10,24,"CRASH REPORT")
    set_color(100,100,100)
    draw_text(10,44,"rEVOluTion "+VER)
    draw_text(10,60,"Program: "+(src if src else "?"))
    draw_text(10,76,"Launch #: "+str(_launches))
    draw_text(10,92,"Free RAM: "+_memfree())
    ms="?"
    try:
      from time import ticks_ms
      ms=str(ticks_ms())+"ms"
    except:pass
    draw_text(10,108,"Uptime: "+ms)
    arw="OK" if arw_ok() else "CORRUPT"
    draw_text(10,124,"ARW: "+arw)
    set_color(200,40,40)
    draw_text(10,148,title[:34])
    set_color(80,80,80)
    y=166
    for ln in lines:
      if y>186:break
      draw_text(14,y,str(ln)[:34])
      y+=16
    set_color(100,100,100)
    draw_text(10,204,"[clear] back to menu")
  else:
    disp_clr();disp_cursor(0)
    disp_at(1,"CRASH REPORT","center")
    disp_at(3,(src if src else "?"),"left")
    disp_at(4,"RAM:"+_memfree()+" #"+str(_launches),"left")
    r=6
    for ln in lines:
      if r>10:break
      disp_at(r,str(ln)[:26],"left")
      r+=1

def _err_screen(title,lines,src=""):
  if _gfx:
    clear()
    _warn(160,6)
    set_color(200,40,40)
    draw_text(14,82,title[:34])
    set_color(80,80,80)
    y=108
    for ln in lines:
      if y>164:break
      draw_text(18,y,str(ln)[:34])
      y+=18
    # Bottom info
    set_color(160,160,160)
    dbg="rEVO("+VER+"):"+_memfree()
    if src:dbg+=":"+src[:14]
    draw_text(10,188,dbg[:38])
    set_color(100,100,100)
    draw_text(10,204,"[enter] crash report")
  else:
    disp_clr();disp_cursor(0)
    disp_at(1,"/!\\ rEVOluTion","center")
    disp_at(3,title[:26],"center")
    r=5
    for ln in lines:
      if r>10:break
      disp_at(r," "+str(ln)[:25],"left")
      r+=1
  # Wait for key — enter opens report
  while True:
    k=wait_key()
    if k==K_ENT and _gfx:
      _crash_report(title,lines,src)
      wait_key()
      return
    else:
      return

def _prog_err(title,exc,src=""):
  """Error screen from an exception"""
  en=type(exc).__name__
  em=str(exc)
  lines=[en]
  while em:
    lines.append(em[:34])
    em=em[34:]
  _err_screen(title,lines,src)

# ========== JAILBREAK ==========
def r32(b,o):
  return b[o]|(b[o+1]<<8)|(b[o+2]<<16)|(b[o+3]<<24)
def w32(b,o,v):
  b[o]=v&0xFF;b[o+1]=(v>>8)&0xFF
  b[o+2]=(v>>16)&0xFF;b[o+3]=(v>>24)&0xFF

_arw=None;_m=None;_hdr=-1;_co=-1
_fake=None;_fi=0;_trig=None;_tid=0
_keep=None;_cbuf=None;_cba=0
_orig_upbase=0

def _pk():
  w32(_m,_hdr+8,8)
def _upk():
  w32(_m,_hdr+12,0x20000000)
  w32(_m,_hdr+8,0x00100000)

# Failure codes for _init
_INIT_OK=0
_INIT_UAF=1       # memoryview UAF failed
_INIT_ARW=2       # corrupted bytearray not found
_INIT_VERIFY=3    # ARW verification failed
_INIT_TYPESCAN=4  # type pointer scan failed
_INIT_FAKE=5      # fake type setup failed

_INIT_MSGS={
  _INIT_UAF:"UAF: header not found",
  _INIT_ARW:"ARW: no corrupted buf",
  _INIT_VERIFY:"ARW: verify failed",
  _INIT_TYPESCAN:"Type ptr scan failed",
  _INIT_FAKE:"Fake type setup failed"
}

def _init():
  global _arw,_m,_hdr,_co
  global _fake,_fi,_trig,_tid,_keep
  gc.collect();gc.disable()
  v=bytearray(64)
  for i in range(64):v[i]=0xAA
  s1=bytearray(64);s2=bytearray(32)
  f=[None]*60;_m=memoryview(v)
  v.extend(bytearray(512))
  for i in range(60):
    x=bytearray(8);x[0]=i;f[i]=x
  _keep=(v,s1,s2,f)
  T=0x00560490;_hdr=-1
  for o in range(0,52,4):
    if r32(_m,o)==T and o+16<=64:
      if r32(_m,o+12)>0x20000000:
        _hdr=o;break
  if _hdr<0:return _INIT_UAF
  w32(_m,_hdr+8,0x00100000)
  w32(_m,_hdr+12,0x20000000)
  _arw=None
  for i in range(60):
    if f[i] is None:continue
    try:
      if len(f[i])>1000:_arw=f[i];break
    except:pass
  if _arw is None:return _INIT_ARW
  if r32(_arw,id(f[5])-0x20000000)!=T:
    return _INIT_VERIFY
  def trig():return 0
  _trig=trig;_tid=id(trig)
  ftp=r32(_arw,_tid-0x20000000)
  w32(_m,_hdr+8,0x00800000)
  w32(_m,_hdr+12,0x00000000)
  _co=-1
  for off in range(4,64,4):
    fv=r32(_arw,ftp+off)
    bv=r32(_arw,T+off)
    if fv!=0 and bv==0 and fv>0x100000:
      _co=off;break
  if _co<0:
    w32(_m,_hdr+8,0x00100000)
    w32(_m,_hdr+12,0x20000000)
    return _INIT_TYPESCAN
  _fake=bytearray(80)
  for off in range(0,80,4):
    val=r32(_arw,ftp+off)
    _fake[off]=val&0xFF
    _fake[off+1]=(val>>8)&0xFF
    _fake[off+2]=(val>>16)&0xFF
    _fake[off+3]=(val>>24)&0xFF
  w32(_m,_hdr+8,0x00100000)
  w32(_m,_hdr+12,0x20000000)
  _fi=r32(_arw,id(_fake)+12-0x20000000)
  _pk()
  return _INIT_OK

def _mkbuf():
  global _cbuf,_cba
  _cbuf=bytearray(512)
  _upk()
  _cba=r32(_arw,id(_cbuf)+12-0x20000000)
  _pk()

# ========== SAFE ARW HELPERS ==========

def sram_addr(buf):
  """Get SRAM data address of a bytearray"""
  _upk()
  a=r32(_arw,(id(buf)-0x20000000)+12)
  _pk()
  return a

def safe_r32(addr):
  """Read 32-bit value from SRAM address"""
  _upk()
  v=r32(_arw,addr-0x20000000)
  _pk()
  return v

def safe_w32(addr,val):
  """Write 32-bit value to SRAM address"""
  _upk()
  w32(_arw,addr-0x20000000,val)
  _pk()

def safe_r8(addr):
  """Read byte from SRAM address"""
  _upk()
  v=_arw[addr-0x20000000]
  _pk()
  return v

def safe_w8(addr,val):
  """Write byte to SRAM address"""
  _upk()
  _arw[addr-0x20000000]=val&0xFF
  _pk()

def arw_ok():
  """Quick health check — verify ARW reads a known pattern"""
  try:
    _upk()
    # Read the typecode of _fake (should be bytearray type)
    v=r32(_arw,id(_fake)-0x20000000)
    _pk()
    return v==0x00560490
  except:
    try:_pk()
    except:pass
    return False

# ========== UPBASE FRAMEBUFFER API ==========

def fb_start(buf,center=True):
  """Redirect LCD to buf. Returns buf's SRAM addr.
  Call fb_stop() when done (use try/finally!)."""
  global _orig_upbase
  ba=sram_addr(buf)
  W=len(buf)//480
  _upk()
  # Read LCDC UPBASE
  w32(_m,_hdr+12,0x40004000)
  w32(_m,_hdr+8,0x100)
  _orig_upbase=r32(_arw,0x10)
  # Set new UPBASE
  dest=ba
  if center and W<320:
    dest=ba-((320-W)//2)*480
  w32(_arw,0x10,dest)
  # Restore ARW to SRAM
  w32(_m,_hdr+12,0x20000000)
  w32(_m,_hdr+8,0x00100000)
  _pk()
  return ba

def fb_stop():
  """Restore original UPBASE. Always call this."""
  try:
    _upk()
    w32(_m,_hdr+12,0x40004000)
    w32(_m,_hdr+8,0x100)
    w32(_arw,0x10,_orig_upbase)
    w32(_m,_hdr+12,0x20000000)
    w32(_m,_hdr+8,0x00100000)
    _pk()
  except:
    try:_pk()
    except:pass

# ========== NATIVE CODE EXECUTION ==========

def run(code):
  """Execute Thumb code up to 512B. Returns R0 as MicroPython int."""
  if _arw is None or _cbuf is None:
    return None
  if len(code)>len(_cbuf):return None
  for i in range(len(code)):
    _cbuf[i]=code[i]
  n=len(code)
  if n+4<=len(_cbuf):
    _cbuf[n]=0x00;_cbuf[n+1]=0xBF
    _cbuf[n+2]=0x70;_cbuf[n+3]=0x47
  sct=_cba|1
  _fake[_co]=sct&0xFF
  _fake[_co+1]=(sct>>8)&0xFF
  _fake[_co+2]=(sct>>16)&0xFF
  _fake[_co+3]=(sct>>24)&0xFF
  _upk()
  otp=r32(_arw,_tid-0x20000000)
  w32(_arw,_tid-0x20000000,_fi)
  try:
    r=_trig()
    w32(_arw,_tid-0x20000000,otp)
  except:
    try:w32(_arw,_tid-0x20000000,otp)
    except:pass
    r=None
  _pk()
  return r

# ========== SAFE GC ==========

def safe_gc():
  """Collect garbage safely (parks ARW first)"""
  try:_pk()
  except:pass
  gc.enable()
  gc.collect()
  gc.disable()

# ========== HIDDEN PROGRAMS ==========
_hidden=set()

def _load_hidden():
  """Load hidden program list from TI list 'RH'"""
  global _hidden
  try:
    lst=recall_list("RH")
    if lst:
      # Each element is a hash of the program name
      _hidden=set(int(x) for x in lst)
  except:pass

def _save_hidden():
  """Save hidden set to TI list 'RH'"""
  try:
    if _hidden:
      store_list("RH",list(_hidden))
    else:
      store_list("RH",[0])  # placeholder
  except:pass

def _name_hash(nm):
  """Simple hash of a name for storage"""
  h=0
  for c in nm:h=h*31+ord(c)
  return h&0x7FFFFFFF

def _confirm_hide(nm):
  """Inline hide confirmation via status bar"""
  _smsg('Hide "'+nm[:14]+'"? enter/clear')
  while True:
    k=wait_key()
    if k==K_ENT:return True
    if k==K_CLR:return False

# ========== SETTINGS ==========

def _draw_chk(x,y,on):
  """Draw a checkbox at x,y — checked if on"""
  set_color(0,0,0)
  # Box outline
  draw_line(x,y,x+8,y)
  draw_line(x,y+8,x+8,y+8)
  draw_line(x,y,x,y+8)
  draw_line(x+8,y,x+8,y+8)
  if on:
    draw_line(x+2,y+2,x+6,y+6)
    draw_line(x+2,y+6,x+6,y+2)

def _draw_settings(hid_names,sel):
  """Draw settings screen"""
  if _gfx:
    safe_gc()
    clear()
    # Title bar
    set_color(0,0,0)
    for dy in range(22):
      draw_line(6,2+dy,314,2+dy)
    set_color(255,255,255)
    draw_text(130,22,"Settings")
    y=42
    # -- Section: About --
    set_color(0,0,0)
    draw_text(10,y,"About")
    y+=MROW
    set_color(120,120,120)
    draw_text(10,y,"rEVOluTion "+VER)
    y+=MROW
    draw_text(10,y,"Built by Isaiah Tucker")
    y+=MROW
    draw_text(10,y,"RAM: "+_memfree()+"  ARW: "+("OK" if arw_ok() else "BAD"))
    y+=MROW+4
    # -- Section: Hidden Programs --
    set_color(0,0,0)
    draw_text(10,y,"Hidden Programs")
    y+=MROW
    if not hid_names:
      set_color(140,140,140)
      draw_text(10,y,"None")
    else:
      for i,item in enumerate(hid_names):
        if i>=4:break
        nm=item[0]
        set_color(140,140,140)
        draw_text(20,y,nm[:18])
        _draw_chk(258,y-12,True)
        if i==sel:
          set_color(0,0,0)
          draw_text(20,y,nm[:18])
          draw_text(276,y,"<")
        y+=MROW
    # Footer
    set_color(140,140,140)
    if hid_names:
      draw_text(10,192,"enter:unhide  clear:back")
    else:
      draw_text(10,192,"clear:back")
  else:
    disp_clr();disp_cursor(0)
    disp_at(1,"Settings","center")
    disp_at(3,"Ver: "+VER,"left")
    if not hid_names:
      disp_at(5,"No hidden programs","center")
    else:
      disp_at(5,"Hidden:","left")
      for i,item in enumerate(hid_names[:4]):
        pfx="< " if i==sel else "  "
        disp_at(6+i,"[x] "+item[0]+pfx,"left")
    disp_at(10,"enter:unhide clear:back","left")

def _settings(hid_names):
  """Settings screen — takes hidden names from discovery"""
  sel=0
  _draw_settings(hid_names,sel)
  while True:
    k=wait_key()
    if k==K_CLR:return False
    if k==K_UP and sel>0:
      sel-=1
      _draw_settings(hid_names,sel)
    elif k==K_DN and sel<len(hid_names)-1:
      sel+=1
      _draw_settings(hid_names,sel)
    elif k==K_ENT and hid_names:
      item=hid_names[sel]
      _hidden.discard(_name_hash(item[0]))
      _save_hidden()
      hid_names.pop(sel)
      if sel>=len(hid_names) and sel>0:sel-=1
      return item[1]  # return module name

# ========== DISCOVERY ==========

def _discover():
  p=[]
  _names=[chr(c) for c in range(66,91)]
  _names+=["NEVOSEC","SMBLDR"]
  for base in ["CPUTST","GAME","DEMO",
    "TEST","TOOL","HACK","APP"]:
    nm=base+"EC"
    if nm not in _names:_names.append(nm)
    if base not in _names:_names.append(base)
  seen=set()
  hid=[]  # hidden program names
  for nm in _names:
    if nm in seen:continue
    seen.add(nm)
    if nm in sys.modules:
      del sys.modules[nm]
    try:
      mod=__import__(nm)
      if hasattr(mod,'CODE'):
        lb=getattr(mod,'NAME',nm)
        if _name_hash(lb) in _hidden:
          hid.append((lb,nm))
          continue
        dr=getattr(mod,'DRAW',None)
        ds=getattr(mod,'DESC',"")
        code=mod.CODE
        err=""
        if code is None:err="nil CODE"
        elif not isinstance(code,
          (bytearray,bytes)):err="bad type"
        elif len(code)<2:err="too short"
        elif len(code)%2:err="odd len"
        if err:
          p.append(("!"+lb,None,None,err,err,nm))
        else:
          if not ds:ds=str(len(code))+"B"
          p.append((lb,code,dr,"",ds,nm))
    except ImportError:pass
    except Exception as e:
      es=type(e).__name__+":"+str(e)
      p.append(("!"+nm,None,None,es[:24],es[:24]))
  return p,hid

# ========== MENU ==========
_top=0;_lmsg=""
def _smsg(msg):
  global _lmsg
  if _gfx:
    if _lmsg:
      set_color(255,255,255)
      draw_text(4,188,_lmsg)
    set_color(0,0,0)
    _lmsg=msg[:28]
    draw_text(4,188,_lmsg)
  else:disp_at(11," "+msg,"left")

def _empty_screen():
  """Styled empty state when no programs found"""
  if _gfx:
    clear()
    # Draw big ? mark
    cx=160;ty=24
    set_color(170,170,170)
    # Top arc
    for dy in range(3):
      draw_line(cx-6,ty+dy,cx+6,ty+dy)
    for dy in range(3,6):
      draw_line(cx-10,ty+dy,cx-6,ty+dy)
      draw_line(cx+6,ty+dy,cx+10,ty+dy)
    # Right side down
    for dy in range(6,16):
      draw_line(cx+6,ty+dy,cx+10,ty+dy)
    # Curve inward
    for dy in range(16,20):
      draw_line(cx+2,ty+dy,cx+8,ty+dy)
    # Stem
    for dy in range(20,30):
      draw_line(cx-2,ty+dy,cx+2,ty+dy)
    # Dot
    for dy in range(36,42):
      draw_line(cx-2,ty+dy,cx+2,ty+dy)
    # Text
    set_color(0,0,0)
    draw_text(84,98,"No programs found")
    set_color(100,100,100)
    draw_text(16,124,"rEVOluTion couldn't find any")
    draw_text(16,140,"valid programs to display.")
    draw_text(16,164,"Please confirm your files")
    draw_text(16,180,"have the CODE attribute and")
    draw_text(16,196,'the "EC" suffix in the name.')
  else:
    disp_clr();disp_cursor(0)
    disp_at(3,"No programs found","center")
    disp_at(5,"Need CODE attr +","center")
    disp_at(6,"EC suffix in name","center")

def _menu(progs,sel,msg):
  global _top,_lmsg
  n=len(progs)
  if n==0:
    _empty_screen()
    return
  _top=max(0,sel-VIS+1)
  bot=min(_top+VIS,n)
  if _gfx:
    clear();_lmsg=""
    # Black title bar
    set_color(0,0,0)
    for dy in range(22):
      draw_line(6,2+dy,314,2+dy)
    set_color(255,255,255)
    draw_text(115,22,"rEVOluTion")
    for i in range(_top,bot):
      y=MTOP+(i-_top)*MROW
      nm=progs[i][0]
      if progs[i][3]:set_color(180,60,60)
      else:set_color(0,0,0)
      draw_text(6,y,str(i+1))
      draw_text(16,y,":")
      draw_text(26,y,nm)
      if i==sel:
        draw_text(PX,y,"<")
    # Settings option below programs
    sy=MTOP+(bot-_top)*MROW+4
    if sel==n:
      set_color(0,0,0)
    else:
      set_color(120,120,120)
    draw_text(6,sy,"Settings")
    if sel==n:
      draw_text(PX,sy,"<")
    set_color(160,160,160)
    if _top>0:draw_text(155,MTOP-14,"^")
    if bot<n:
      draw_text(155,MTOP+(bot-_top)*MROW+2,"v")
    # Key hints
    set_color(170,170,170)
    draw_text(10,204,"enter:run  del:hide  clear:exit")
  else:
    disp_clr();disp_cursor(0)
    disp_at(1,"rEVOluTion","center")
    for i in range(_top,bot):
      pfx="< " if i==sel else "  "
      disp_at(3+i-_top,
        str(i+1)+":"+progs[i][0]+pfx,"left")
  _smsg(msg)

def _sety(n):
  """Y position of the Settings row"""
  bot=min(_top+VIS,n)
  return MTOP+(bot-_top)*MROW+4

def _move(progs,old,new,msg):
  global _top
  n=len(progs)
  new_top=max(0,min(new,n-1)-VIS+1)
  if new_top!=_top:
    _menu(progs,new,msg)
    return
  if _gfx:
    # Erase old arrow
    if old==n:
      oy=_sety(n)
      set_color(120,120,120)
      draw_text(6,oy,"Settings")
    else:
      oy=MTOP+(old-_top)*MROW
    set_color(255,255,255)
    draw_text(PX,oy,"<")
    # Draw new arrow
    if new==n:
      ny=_sety(n)
      set_color(0,0,0)
      draw_text(6,ny,"Settings")
    else:
      ny=MTOP+(new-_top)*MROW
    set_color(0,0,0)
    draw_text(PX,ny,"<")
    _smsg(msg)
  else:
    _menu(progs,new,msg)

def _flash(sel,progs):
  if not _gfx:return
  y=MTOP+(sel-_top)*MROW
  nm=progs[sel][0]
  for _ in range(5):
    set_color(255,255,255)
    draw_text(26,y,nm)
    sleep(0.075)
    set_color(0,0,0)
    draw_text(26,y,nm)
    sleep(0.075)

# ========== SHELL ==========
def shell():
  _boot()
  _bar_init()
  _bar_set(10)
  result=_INIT_UAF
  for att in range(3):
    result=_init()
    if result==_INIT_OK:break
    gc.enable();gc.collect()
    gc.disable()
    sleep(0.2)
  if result!=_INIT_OK:
    msg=_INIT_MSGS.get(result,"Unknown")
    _err_screen("Exploit failed",[
      "Stage: "+msg,
      "Attempt: "+str(att+1)+"/3",
      "",
      "Try: restart Python app"],
      "init")
    gc.enable();return
  _bar_set(50)
  _mkbuf()
  _bar_set(70)
  _load_hidden()
  progs,hid_names=_discover()
  progs.sort(key=lambda p:p[0].lower())
  ct=len(progs)
  _bar_set(100)
  sleep(0.2)
  sel=0
  msg=str(ct)+" programs" if ct!=1 else "1 program"
  if not ct:msg="No programs"
  _menu(progs,sel,msg)
  while True:
    k=wait_key()
    if k==K_CLR:
      if _gfx:clear()
      else:disp_clr()
      gc.enable();return
    elif k==K_UP and sel>0:
      old=sel;sel-=1
      if sel<len(progs):
        ds=progs[sel][4] if len(progs[sel])>4 else""
        _move(progs,old,sel,ds if ds else msg)
      else:
        _move(progs,old,sel,msg)
    elif k==K_DN and sel<len(progs):
      old=sel;sel+=1
      if sel<len(progs):
        ds=progs[sel][4] if len(progs[sel])>4 else""
        _move(progs,old,sel,ds if ds else msg)
      else:
        _move(progs,old,sel,"Settings")
    elif k==K_DEL and len(progs)>0 and sel<len(progs):
      p=progs[sel]
      nm=p[0]
      if _confirm_hide(nm):
        _hidden.add(_name_hash(nm))
        _save_hidden()
        hid_names.append((nm,p[5] if len(p)>5 else nm))
        progs.pop(sel)
        ct=len(progs)
        if sel>=ct and sel>0:sel-=1
        msg=str(ct)+" programs" if ct!=1 else "1 program"
        if not ct:msg="No programs"
      _menu(progs,sel,msg)
    elif k==K_ENT and sel==len(progs):
      # Open settings
      restored=_settings(hid_names)
      if restored:
        # Add restored program directly — no re-scan
        nm=restored
        try:
          mod=__import__(nm)
          lb=getattr(mod,'NAME',nm)
          dr=getattr(mod,'DRAW',None)
          ds=getattr(mod,'DESC',"")
          code=mod.CODE
          if not ds:ds=str(len(code))+"B"
          progs.append((lb,code,dr,"",ds))
        except:pass
        ct=len(progs)
        sel=0
        msg=str(ct)+" programs" if ct!=1 else "1 program"
        if not ct:msg="No programs"
      safe_gc()
      _menu(progs,sel,msg)
    elif k==K_ENT and len(progs)>0:
      p=progs[sel]
      _flash(sel,progs)
      if p[3]:
        _err_screen("Validation: "+p[0],
          [p[3]],p[0])
      elif p[1] is not None:
        global _launches
        _launches+=1
        if _gfx:clear()
        else:disp_clr()
        try:
          r=run(p[1])
        except Exception as e:
          _prog_err("Exec: "+p[0],e,p[0])
          safe_gc()
          _menu(progs,sel,msg)
          continue
        if p[2] is not None:
          safe_gc()
          try:p[2]()
          except Exception as e:
            _prog_err("Draw: "+p[0],e,p[0])
        else:
          if _gfx:
            set_color(0,0,0)
            draw_text(80,70,p[0])
            draw_text(80,100,str(r))
          else:
            disp_at(4,p[0],"center")
            disp_at(6,str(r),"center")
        wait_key()
      # Health check + safe gc between programs
      safe_gc()
      if not arw_ok():
        _err_screen("ARW corrupted",[
          "A program damaged the",
          "exploit state.",
          "",
          "Restart Python app."],
          p[0])
        while wait_key()!=K_CLR:pass
        gc.enable();return
      _menu(progs,sel,msg)

shell()
