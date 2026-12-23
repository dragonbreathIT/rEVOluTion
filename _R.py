# R.py - rEViVE runtime module for the TI-84 Evo
# Shared jailbreak + native code execution for standalone programs
# by Isaiah Tucker
import gc,sys
gc.collect()

VERSION=1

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

# ========== BOOT ==========
_booted=False

def boot():
  global _booted
  if _booted:return True
  from time import sleep
  for att in range(3):
    if _init()==_INIT_OK:
      _mkbuf()
      _booted=True
      return True
    gc.enable();gc.collect();gc.disable()
    sleep(0.2)
  return False

def status():
  return "R v"+str(VERSION)+(" OK" if _booted else " NOT BOOTED")
