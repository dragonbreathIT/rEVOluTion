NAME="Escape"
DESC="Story game"
CODE=bytearray([0x55,0x20,0x70,0x47])

def DRAW():
  from ti_draw import draw_text,clear,set_color,draw_line
  from ti_system import wait_key

  K_UP=25;K_DN=34;K_ENT=105;K_CLR=45

  def say(lines,y=30):
    clear()
    set_color(0,0,0)
    for i,ln in enumerate(lines):
      draw_text(10,y+i*16,ln[:38])

  def choose(prompt,opts,y=30):
    say(prompt,y)
    oy=y+len(prompt)*16+8
    set_color(180,180,180)
    draw_line(10,oy-4,310,oy-4)
    sel=0
    while True:
      for i,o in enumerate(opts):
        set_color(255,255,255)
        draw_text(10,oy+i*18,"                                  ")
        if i==sel:
          set_color(0,0,0)
          draw_text(10,oy+i*18,"> "+o[:33])
        else:
          set_color(120,120,120)
          draw_text(10,oy+i*18,"  "+o[:33])
      k=wait_key()
      if k==K_UP and sel>0:sel-=1
      elif k==K_DN and sel<len(opts)-1:sel+=1
      elif k==K_ENT:return sel
      elif k==K_CLR:return -1

  def pause(lines,y=30):
    say(lines,y)
    set_color(140,140,140)
    draw_text(10,192,"[enter]")
    while wait_key()!=K_ENT:pass

  # State
  hp=3;has_key=0;has_light=0
  has_code=0;trust_ai=0

  # INTRO
  pause([
    "You wake up on a cold floor.",
    "",
    "The hum of machines fills the",
    "room. A blue light pulses from",
    "a terminal across the room.",
    "",
    "You don't remember how you",
    "got here.",
    "",
    "You need to escape."])

  # ROOM 1: TERMINAL
  while True:
    c=choose([
      "A terminal glows in the",
      "corner. A heavy door is to",
      "the NORTH. A vent sits",
      "half-open on the wall."
    ],[
      "Check the terminal",
      "Try the door",
      "Crawl into the vent"])
    if c<0:return
    if c==0:
      c2=choose([
        "The terminal reads:",
        "",
        " SYSTEM: AI-7 ACTIVE",
        " 'I can help you escape.'",
        " 'But I need you to trust",
        "  me first.'"
      ],[
        "Trust the AI",
        "Ignore it"])
      if c2==0:
        trust_ai=1
        pause([
          "'Good. Listen carefully.'",
          "",
          "'The door code changes",
          " every hour. Right now",
          " it is: 7291.'",
          "",
          "'Remember it.'"])
        has_code=1
      elif c2==1:
        pause([
          "You step back from the",
          "terminal. The screen",
          "flickers:",
          "",
          " 'Your loss.'"])
    elif c==1:
      if has_code:
        pause([
          "You enter 7291.",
          "",
          "The lock clicks open."])
        break
      else:
        pause([
          "The door has a keypad.",
          "You don't know the code."])
    elif c==2:
      pause([
        "You squeeze into the vent.",
        "It's dark and tight.",
        "",
        "After crawling 20 feet you",
        "find a small flashlight.",
        "",
        "You take it."])
      has_light=1

  # ROOM 2: HALLWAY
  while True:
    opts=["Go left (flickering lights)",
      "Go right (silent, dark)"]
    if has_light:
      opts.append("Shine flashlight around")
    c=choose([
      "A long hallway stretches",
      "in both directions.",
      "",
      "Something scratches inside",
      "the walls."
    ],opts)
    if c<0:return
    if c==0:
      c2=choose([
        "The lights flicker hard.",
        "A figure stands at the end",
        "of the hall. It doesn't move.",
        "",
        "It might be a person."
      ],[
        "Approach slowly",
        "Call out to them",
        "Turn back"])
      if c2==0:
        pause([
          "It's a mannequin. Dressed",
          "in a lab coat.",
          "",
          "There's a keycard in the",
          "pocket. You take it."])
        has_key=1;break
      elif c2==1:
        hp-=1
        pause([
          "Your voice echoes.",
          "The figure MOVES.",
          "It lunges at you.",
          "",
          "Something cuts your arm.",
          "                     -1 HP"])
        if hp<=0:
          pause(["","You collapse.","",
            "","   GAME OVER"]);return
        pause([
          "You scramble past it and",
          "grab a keycard from the",
          "floor where it dropped."])
        has_key=1;break
    elif c==1:
      if has_light:
        pause([
          "Your flashlight reveals a",
          "collapsed section ahead.",
          "Dead end.",
          "",
          "But you notice scratches",
          "on the wall:",
          "",
          " 'DON'T TRUST AI-7'"])
      else:
        hp-=1
        pause([
          "You walk into darkness.",
          "You trip over debris and",
          "fall hard.",
          "                     -1 HP",
          "",
          "You crawl back."])
        if hp<=0:
          pause(["","You collapse.","",
            "","   GAME OVER"]);return
    elif c==2:
      pause([
        "Your flashlight reveals",
        "scratches covering the",
        "walls. Hundreds of tally",
        "marks.",
        "",
        "Someone was counting days",
        "here. For a long time."])

  # ROOM 3: THE LAB
  while True:
    c=choose([
      "You enter a lab. Broken",
      "glass everywhere. Monitors",
      "show brain scans.",
      "",
      "YOUR brain scans.",
      "",
      "A door marked EXIT is ahead."
    ],[
      "Use the keycard on EXIT",
      "Check the monitors",
      "Search the lab"])
    if c<0:return
    if c==0:
      if has_key:break
      else:
        pause(["You don't have a keycard."])
    elif c==1:
      if trust_ai:
        pause([
          "The monitors show a log:",
          "",
          " Subject 14: wipe #7",
          " AI-7 assists retention",
          " Subject believes AI ally",
          "",
          "AI-7 has been keeping you",
          "here. The code was real.",
          "The trust was a trap."])
      else:
        pause([
          "The monitors show your",
          "neural patterns.",
          "",
          "You've been here before.",
          "Many times. Each time",
          "your memory was wiped."])
    elif c==2:
      pause([
        "Under a desk you find a",
        "handwritten note:",
        "",
        " 'The exit has two paths.",
        "  One loops back. Take",
        "  the one that feels",
        "  wrong.'"])

  # ROOM 4: THE EXIT
  c=choose([
    "The keycard works. Beyond",
    "the door: two hallways.",
    "",
    "LEFT: bright, warm. You",
    "hear birds singing outside.",
    "",
    "RIGHT: cold, industrial.",
    "Emergency lighting only."
  ],[
    "Go left  (feels safe)",
    "Go right (feels wrong)"])
  if c<0:return

  if c==0:
    pause([
      "You walk toward the warmth.",
      "The birdsong gets louder.",
      "You feel peaceful...",
      "",
      "A needle pricks your neck.",
      "",
      "",
      "You wake up on a cold floor."])
    pause([
      "",
      "  Memory wipe #8 complete.",
      "",
      "",
      "       BAD ENDING",
      "",
      "",
      "  Some loops have no exit."])
  else:
    if trust_ai:
      pause([
        "As you run, the PA crackles:",
        "",
        " 'You can't leave.'",
        " 'I won't let you.'",
        "              - AI-7",
        "",
        "Doors slam behind you.",
        "But you keep running."])
    pause([
      "Cold air hits your face.",
      "Real air.",
      "",
      "A loading dock. Rain.",
      "A city skyline.",
      "",
      "You're out.",
      "",
      "You don't look back."])
    sc=hp+has_key+has_light+has_code
    pause([
      "",
      "       E S C A P E D",
      "",
      "       HP: "+str(hp)+"/3",
      "       Items: "+str(
        has_key+has_light+has_code
        )+"/3",
      "       Score: "+str(sc)+"/6",
      "",
      "       Thanks for playing."])
