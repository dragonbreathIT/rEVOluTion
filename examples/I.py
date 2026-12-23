NAME="System Info"
DESC="Hardware details"
CODE=bytearray([0x55,0x20,0x70,0x47])

def DRAW():
  import gc
  import _R
  from ti_draw import draw_text,clear,set_color,draw_line
  from ti_system import wait_key

  if not _R.boot():
    clear();set_color(200,0,0)
    draw_text(10,80,"rEViVE boot failed");wait_key();return

  def rd32(addr):
    """Read 32-bit from any address (not just SRAM)"""
    return _R.safe_r32(addr)

  clear()
  set_color(0,0,0)
  draw_text(10,22,"System Info")
  y=42
  def row(label,val,c=(0,0,0)):
    nonlocal y
    set_color(120,120,120)
    draw_text(14,y,label)
    set_color(*c)
    draw_text(130,y,str(val)[:24])
    y+=18

  # CPUID
  try:
    cpuid=rd32(0xE000ED00)
    row("CPUID",hex(cpuid))
    part=(cpuid>>4)&0xFFF
    rev=cpuid&0xF
    var=(cpuid>>20)&0xF
    if part==0xD21:
      row("Core","Cortex-M33 r"+str(var)+"p"+str(rev))
    else:
      row("Core","Part "+hex(part))
  except Exception as e:
    row("CPUID",str(e)[:20],(200,40,40))

  # SRAM
  row("SRAM","3x512K = 1.5MB")

  # Free RAM
  gc.collect()
  try:
    f=gc.mem_free()
    if f>1024:
      row("Heap free",str(f//1024)+"K ("+str(f)+"B)")
    else:
      row("Heap free",str(f)+"B")
  except:
    row("Heap free","unavailable",(200,40,40))

  # Alloc test
  try:
    gc.collect()
    mx=0
    for sz in [153600,115200,76800,57600,38400,19200]:
      try:
        t=bytearray(sz)
        mx=sz;del t;break
      except:pass
    gc.collect()
    if mx>1024:
      row("Max alloc",str(mx//1024)+"K")
    else:
      row("Max alloc",str(mx)+"B")
  except:
    row("Max alloc","test failed",(200,40,40))

  # ARW
  ok=_R.arw_ok()
  if ok:
    row("ARW","active",(0,140,0))
  else:
    row("ARW","CORRUPT",(200,40,40))

  # MPU
  try:
    mpu=rd32(0xE000ED94)
    if mpu&1:
      row("MPU","enabled")
    else:
      row("MPU","disabled",(120,120,120))
  except Exception as e:
    row("MPU",str(e)[:20],(200,40,40))

  # rEViVE
  row("rEViVE",_R.status())

  # Display
  row("Display","320x240 RGB565")
  row("Draw area","320x210")

  wait_key()
