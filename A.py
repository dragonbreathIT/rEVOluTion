# A.py - rEVOluTion, by Isaiah Tucker
import gc,sys
gc.collect()

_gfx=False
try:
  from ti_draw import *
  _gfx=True
except:pass
from ti_system import *

VER="4.1"
K_UP=25;K_DN=34;K_ENT=105
K_CLR=45;K_MODE=22

# ---- layout (text y = bottom of capital letters) ----
TY=6          # draw_text leaves 6px under the letters
CW=10         # letter width
MX=29         # letters that fit on a line
LX=12         # left column
SX=132        # value column (error details)
R0=42;ROW=18  # first row, row spacing
PV=8          # programs shown at once

def _blk():set_color(0,0,0)
def _red():set_color(200,40,40)
def _wht():set_color(255,255,255)
def _t(x,y,s):draw_text(x,y+TY,s)

_fr=None
def _bar(y,s,er=False):
  global _fr
  if er:_red()
  else:_blk()
  if _fr is None:
    try:fill_rect(8,y,300,19);_fr=True
    except:_fr=False
  if _fr:fill_rect(8,y,300,19)
  else:
    for i in range(19):draw_line(8,y+i,308,y+i)
  _wht()
  _t(158-len(s)*CW//2,y+14,s)

def _foot(s):
  if _gfx:_bar(185,s)
  else:disp_at(11,s[:26]+" "*(26-len(s)),"left")

def _page(title,foot,er=False):
  safe_gc()
  if _gfx:
    clear()
    _bar(6,title,er)
    _blk()
  else:
    disp_clr();disp_cursor(0)
    disp_at(1,title[:26],"center")
  _foot(foot)
  if _gfx:_blk()

def _item(ps,i,top,on,wipe=True):
  p=ps[i]
  if not _gfx:
    disp_at(2+i-top,(">" if on else " ")+p[0][:24],"left")
    return
  b=R0+(i-top)*ROW
  if wipe:
    _wht()
    for y in range(b-12,b+3):draw_line(8,y,308,y)
  if p[2]:_red()
  else:_blk()
  _t(LX,b,p[0][:MX-1])
  if on:_t(298,b,"<")
  elif i==top and top:_t(298,b,"^")
  elif i==top+PV-1 and i<len(ps)-1:_t(298,b,"v")

# ========== ERRORS ==========
def _memfree():
  try:
    f=gc.mem_free()
    if f>1024:return str(f//1024)+"K"
    return str(f)+"B"
  except:return "?"

_launches=0

def _err_line(e):
  try:
    tb=sys.exc_info()[2]
    while tb.tb_next:tb=tb.tb_next
    return str(tb.tb_lineno)
  except:pass
  try:
    from io import StringIO
    b=StringIO()
    sys.print_exception(e,b)
    s=b.getvalue()
    s=s[s.rfind("line ")+5:]
    n=""
    for c in s:
      if not c.isdigit():break
      n+=c
    return n
  except:return ""

def _wrap(s,w,mx):
  out=[]
  while s and len(out)<mx:
    if len(s)<=w:
      out.append(s);break
    i=s.rfind(" ",0,w+1)
    if i<1:i=w
    out.append(s[:i])
    s=s[i:].strip()
  return out

def _wait_quit():
  while True:
    k=wait_key()
    if k==K_ENT:return True
    if k==K_MODE or k==K_CLR:return False

def _lines(ls,b):
  for x in ls:
    if _gfx:_t(LX,b,x)
    else:
      r=(b-R0)//ROW+2
      if r<11:disp_at(r,x[:26],"left")
    b+=ROW

def _pairs(ps,b):
  for x,y in ps:
    if _gfx:
      _t(LX,b,x);_t(SX,b,y)
    else:disp_at((b-R0)//ROW+2,x+": "+y,"left")
    b+=ROW

def _error(name,kind,msg,line=""):
  _page("ERROR: "+name[:18],"ENTER: Details -- MODE: Back",True)
  ls=_wrap(msg,MX,5)
  if line:ls.append("Line "+line)
  if _gfx:_red()
  _lines([kind[:MX]],R0)
  if _gfx:_blk()
  _lines(ls,R0+ROW)
  if not _wait_quit():return
  up="?"
  try:
    from time import ticks_ms
    up=str(ticks_ms()//1000)+"s"
  except:pass
  _page("ERROR DETAILS","MODE: Back",True)
  _pairs((("Program",name[:17]),("Line",line or "?"),
    ("Launches",str(_launches)),("Free RAM",_memfree()),
    ("Uptime",up),("Version",VER)),R0)
  if _gfx:_red()
  _lines([kind[:MX]],R0+6*ROW)
  if _gfx:_blk()
  _lines(_wrap(msg,MX,1),R0+7*ROW)
  _wait_quit()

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

_INIT_OK=0;_INIT_UAF=1;_INIT_ARW=2
_INIT_VERIFY=3;_INIT_TYPESCAN=4

_INIT_MSGS={
  _INIT_UAF:"UAF: header not found",
  _INIT_ARW:"ARW: no corrupted buf",
  _INIT_VERIFY:"ARW: verify failed",
  _INIT_TYPESCAN:"Type ptr scan failed"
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

def sram_addr(buf):
  _upk()
  a=r32(_arw,(id(buf)-0x20000000)+12)
  _pk()
  return a

def safe_r32(addr):
  _upk();v=r32(_arw,addr-0x20000000);_pk();return v

def safe_w32(addr,val):
  _upk();w32(_arw,addr-0x20000000,val);_pk()

def safe_r8(addr):
  _upk();v=_arw[addr-0x20000000];_pk();return v

def safe_w8(addr,val):
  _upk();_arw[addr-0x20000000]=val&0xFF;_pk()

def arw_ok():
  try:
    _upk();v=r32(_arw,id(_fake)-0x20000000);_pk()
    return v==0x00560490
  except:
    try:_pk()
    except:pass
    return False

def fb_start(buf,center=True):
  global _orig_upbase
  ba=sram_addr(buf);W=len(buf)//480
  _upk()
  w32(_m,_hdr+12,0x40004000);w32(_m,_hdr+8,0x100)
  _orig_upbase=r32(_arw,0x10)
  dest=ba
  if center and W<320:dest=ba-((320-W)//2)*480
  w32(_arw,0x10,dest)
  w32(_m,_hdr+12,0x20000000);w32(_m,_hdr+8,0x00100000)
  _pk();return ba

def fb_stop():
  try:
    _upk()
    w32(_m,_hdr+12,0x40004000);w32(_m,_hdr+8,0x100)
    w32(_arw,0x10,_orig_upbase)
    w32(_m,_hdr+12,0x20000000);w32(_m,_hdr+8,0x00100000)
    _pk()
  except:
    try:_pk()
    except:pass

def run(code):
  if _arw is None or _cbuf is None:return None
  if len(code)>len(_cbuf):return None
  for i in range(len(code)):_cbuf[i]=code[i]
  n=len(code)
  if n+4<=len(_cbuf):
    _cbuf[n]=0x00;_cbuf[n+1]=0xBF
    _cbuf[n+2]=0x70;_cbuf[n+3]=0x47
  sct=_cba|1
  _fake[_co]=sct&0xFF;_fake[_co+1]=(sct>>8)&0xFF
  _fake[_co+2]=(sct>>16)&0xFF;_fake[_co+3]=(sct>>24)&0xFF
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
  _pk();return r

def safe_gc():
  try:_pk()
  except:pass
  gc.enable();gc.collect();gc.disable()

# ========== DISCOVERY ==========
# program = (name, modname, error) -- no module objects kept while browsing

def _load(nm):
  try:
    mod=__import__(nm)
    if not hasattr(mod,"CODE"):return None
    c=mod.CODE
    er=""
    if c is None:er="CODE is empty"
    elif not isinstance(c,(bytearray,bytes)):
      er="CODE is the wrong type"
    elif len(c)<2:er="CODE is too short"
    elif len(c)%2:er="CODE has an odd length"
    return (str(getattr(mod,"NAME",nm)),nm,er)
  except ImportError:return None
  except Exception as e:
    return (nm,nm,type(e).__name__+": "+str(e))

def _key(p):return p[0].lower()

def _cache_load():
  _pk()
  gc.enable()
  try:
    raw=recall_list("REVO")
  except:
    gc.collect();gc.disable()
    return None
  names=[];nm=""
  for v in raw:
    c=int(round(v))
    if c==0:
      if nm:names.append(nm)
      nm=""
    elif c>31 and c<127:nm+=chr(c)
  if nm:names.append(nm)
  gc.collect();gc.disable()
  return names if names else None

def _cache_save(progs):
  _pk()
  gc.enable()
  try:
    data=[]
    for p in progs:
      nm=p[1]
      i=0
      while i<len(nm):
        data.append(float(ord(nm[i])))
        i+=1
      data.append(0.0)
    store_list("REVO",data)
  except:pass
  gc.collect();gc.disable()

K_2ND=21
_PBL=108;_PBR=208;_PBY=100

def _scan():
  names=[chr(c) for c in range(66,91)]
  names+=["NEVOSEC","SMBLDR"]
  for b in ("CPUTST","GAME","DEMO","TEST",
    "TOOL","HACK","APP"):
    names.append(b+"EC");names.append(b)
  total=len(names)
  if _gfx:
    clear()
    _blk()
    _t(_PBL,_PBY-18,"rEVOluTion")
  progs=[];n=0
  for nm in names:
    n+=1
    p=_load(nm)
    if nm in sys.modules:del sys.modules[nm]
    if p:progs.append(p)
    if _gfx:
      x=_PBL+(_PBR-_PBL)*n//total
      draw_line(_PBL,_PBY,x,_PBY)
    if n%6==0:safe_gc()
  safe_gc()
  progs.sort(key=_key)
  _cache_save(progs)
  return progs

def _discover(rescan=False):
  if not rescan:
    cached=_cache_load()
    if cached:
      progs=[]
      for nm in cached:
        p=_load(nm)
        if nm in sys.modules:del sys.modules[nm]
        if p:progs.append(p)
      if progs:
        safe_gc()
        progs.sort(key=_key)
        return progs
  return _scan()

# ========== PROGRAMS ==========

def _programs(ps,sel,top):
  _page("rEVOluTion SHELL "+VER,"ENTER: Run -- MODE: Quit")
  if not ps:_lines(["No ASM programs found!"],R0)
  for i in range(top,min(top+PV,len(ps))):
    _item(ps,i,top,i==sel,False)

def _free(nm):
  if nm in sys.modules:del sys.modules[nm]
  safe_gc()

def _run(p):
  global _launches
  if p[2]:
    _error(p[0],"Can't run this program",p[2])
    return
  nm=p[1]
  safe_gc()
  try:
    mod=__import__(nm)
    code=getattr(mod,"CODE",None)
    d=getattr(mod,"DRAW",None)
    mod=None
  except Exception as e:
    _free(nm)
    _error(p[0],type(e).__name__,str(e),_err_line(e))
    return
  # execute native CODE
  if code is not None:
    try:
      run(code)
    except Exception as e:
      ln=_err_line(e)
      code=None;d=None;_free(nm)
      _error(p[0],type(e).__name__,str(e),ln)
      return
  code=None
  # call DRAW
  if d is None:
    _free(nm)
    _error(p[0],"Nothing to run","No DRAW function found")
    return
  _launches+=1
  safe_gc()
  if _gfx:
    clear();_blk()
  else:disp_clr()
  try:
    d()
    wait_key()
  except Exception as e:
    ln=_err_line(e)
    d=None;_free(nm)
    _error(p[0],type(e).__name__,str(e),ln)
    return
  d=None;_free(nm)

# ========== SHELL ==========

def _hover(ps,old,new,top):
  bo=R0+(old-top)*ROW
  bn=R0+(new-top)*ROW
  _wht()
  _t(298,bo,"<")
  _blk()
  _t(298,bn,"<")

def _flash(ps,sel,top):
  if _gfx:
    from time import sleep
    b=R0+(sel-top)*ROW
    p=ps[sel]
    ec=p[2]
    for i in range(10):
      if i%2==0:_wht()
      else:
        if ec:_red()
        else:_blk()
      _t(LX,b,p[0][:MX-1])
      sleep(0.075)
    if ec:_red()
    else:_blk()
    _t(LX,b,p[0][:MX-1])
  _run(ps[sel])

def shell():
  from time import sleep
  result=_INIT_UAF
  for att in range(3):
    result=_init()
    if result==_INIT_OK:break
    gc.enable();gc.collect();gc.disable()
    sleep(0.2)
  if result!=_INIT_OK:
    msg=_INIT_MSGS.get(result,"Unknown")
    _error("init","Exploit failed",
      "Stage: "+msg+" | Attempt: "+str(att+1)+"/3")
    gc.enable();return
  _mkbuf()
  ps=_discover()
  n=len(ps)
  sel=0;top=0
  _programs(ps,sel,top)
  while True:
    k=wait_key()
    if k==K_MODE or k==K_CLR:
      if _gfx:clear()
      else:disp_clr()
      gc.enable();return
    if (k==K_UP and sel>0) or (k==K_DN and sel<n-1):
      old=sel
      sel+=1 if k==K_DN else -1
      if top<=sel<top+PV:
        _hover(ps,old,sel,top)
        continue
      top=sel if sel<top else sel-PV+1
    elif k==K_ENT and n:
      _flash(ps,sel,top)
      if not arw_ok():
        _error(ps[sel][0],"ARW corrupted",
          "Exploit state damaged. Restart Python app.")
        gc.enable();return
    elif k==K_2ND:
      ps=_discover(rescan=True)
      n=len(ps);sel=0;top=0
    else:continue
    _programs(ps,sel,top)

shell()
