"""Original, procedural pixel artwork for DevRoom V2.

The illustration is painted on an 800×450 pixel grid, enlarged exactly 2×
with nearest-neighbor sampling; labels are then typeset at native 1600×900.
No remotely downloaded visual assets, browser scripts, or paid APIs.
"""
from __future__ import annotations
import math
import random
from functools import lru_cache
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

W,H,SCALE,FRAMES,DURATION=800,450,2,120,60
TAU=math.tau
RAIN={51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99}
SNOW={71,73,75,77,85,86}
WINDOW=(51,48,414,213)
PLAY_AREA=(142,332,467,443)
SLEEP_AREA=(525,244,727,332)

def rgb(s): return tuple(bytes.fromhex(s.lstrip("#")))
def mix(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(rgb(a) if isinstance(a,str) else a,rgb(b) if isinstance(b,str) else b))
def r(d,x,y,w,h,c):
    if w>0 and h>0:d.rectangle((int(x),int(y),int(x+w)-1,int(y+h)-1),fill=c)
def p(d,pts,c):d.polygon([(round(x),round(y)) for x,y in pts],fill=c)
def e(d,x,y,w,h,c,outline=None):d.ellipse((int(x),int(y),int(x+w),int(y+h)),fill=c,outline=outline)
def ln(d,pts,c,width=1):d.line([(round(x),round(y)) for x,y in pts],fill=c,width=width)
def smooth(t): return t*t*(3-2*t)
def pulse(t,center,width):
    v=abs((t-center+.5)%1-.5)/width
    return 0 if v>=1 else .5+.5*math.cos(math.pi*v)

@lru_cache(maxsize=25)
def font(size):return ImageFont.load_default(size=size*SCALE)

def text(im,x,y,s,size=12,color="#e6ede0",limit=None):
    f=font(size);s=str(s)
    if limit is not None and f.getlength(s)>limit*SCALE:
        while s and f.getlength(s+"…")>limit*SCALE:s=s[:-1]
        s+="…"
    ImageDraw.Draw(im).text((x*SCALE,y*SCALE),s,fill=color,font=f,anchor="lt")

def sky_base(mode,code):
    w,h=WINDOW[2]-WINDOW[0],WINDOW[3]-WINDOW[1]
    im=Image.new("RGB",(w,h));d=ImageDraw.Draw(im)
    palettes={"day":("#537d90","#d2d5ad"),"night":("#101d34","#365569"),
              "dawn":("#52677f","#f5ba8c"),"dusk":("#353e69","#dc9478")}
    a,b=palettes[mode]
    if code in RAIN|SNOW|{3,45,48}:a,b=("#405869","#8b9e9f") if mode!="night" else ("#192c40","#435963")
    for y in range(h):
        r(d,0,y,w,1,mix(a,b,round(y/(h-1)*23)/23))
    return im

def cloud(d,x,y,c,shade):
    pts=[(x,y+13),(x+7,y+13),(x+7,y+7),(x+16,y+7),(x+16,y+1),
         (x+32,y+1),(x+32,y+5),(x+46,y+5),(x+46,y+10),(x+57,y+10),
         (x+57,y+15),(x+66,y+15),(x+66,y+22),(x,y+22)]
    p(d,pts,shade);r(d,x+5,y+13,55,5,c);r(d,x+17,y+5,24,9,c)

def sky_scene(mode,code,t):
    im=sky_base(mode,code);d=ImageDraw.Draw(im);w,h=im.size
    rng=random.Random(731)
    over=code in RAIN|SNOW|{3,45,48}
    if mode=="night" and not over:
        for i in range(61):
            x,y=rng.randrange(w),rng.randrange(10,103)
            v=(math.sin(TAU*t*2+i)+1)/2
            r(d,x,y,1+(i%13==0),1,mix("#52768a","#dde5dc",round(v*4)/4))
        e(d,263,17,28,28,"#e7e1bb");e(d,273,12,28,26,"#182b41")
        r(d,267,29,3,2,"#c6c9b8")
    elif not over:
        cx=53 if mode=="dawn" else 303 if mode=="dusk" else 246
        cy=80 if mode in {"dawn","dusk"} else 20
        e(d,cx-6,cy-6,43,43,mix("#eab48a","#e5dca7",.45))
        e(d,cx,cy,30,30,"#f9dfa7")
    if code in {1,2,3,45,48}|RAIN|SNOW:
        for i in range(5 if over else 3):
            x=9+i*82+round(12*math.sin(TAU*t+i));y=9+(i%3)*20
            cloud(d,x,y,"#c7d4c8" if not over and mode!="night" else "#7e98a1",
                  "#aabdb9" if mode!="night" and not over else "#587482")
    # Distant hills and the Nile below the stylized Cairo skyline.
    far="#647f81" if mode=="day" else "#394e62"
    near="#3c5b62" if mode=="day" else "#273c4b"
    p(d,[(0,99),(24,91),(54,102),(93,87),(133,99),(174,83),(219,96),(273,86),(322,103),(363,91),(363,138),(0,138)],far)
    rng=random.Random(42)
    for x in range(-3,w,13):
        ht=rng.randrange(10,35);r(d,x,127-ht,12,ht+3,far)
        r(d,x+2,129-ht,2,ht-3,mix(far,"#b0c1b0",.18))
    for i,(x,ww,ht) in enumerate([(0,26,44),(30,33,29),(67,26,51),(98,29,38),(134,23,35),(159,24,47),(187,27,34),(227,35,50),(269,20,31),(295,30,43),(331,34,55)]):
        y=131-ht
        r(d,x,y,ww,ht,near);r(d,x,y,ww,2,mix(near,"#a9b1a4",.35))
        r(d,x+ww-4,y+2,4,ht-2,mix(near,"#142b36",.4))
        if i%2==0:r(d,x+ww//2-3,y-5,6,5,near)
        for xx in range(x+4,x+ww-5,6):
            for yy in range(y+7,127,9):
                if rng.random()>.3:r(d,xx,yy,3,4,"#dbba78" if mode!="day" and rng.random()>.2 else "#78989b")
    # Cairo Tower inspired silhouette, with a narrow lattice shaft.
    x=212;r(d,x,51,5,81,near);r(d,x-5,47,15,7,near);r(d,x-3,44,11,3,near);r(d,x+2,30,1,15,near)
    for y in range(55,123,6):r(d,x+1,y,3,2,"#789b98")
    # Nile waterfront and pixel reflections.
    r(d,0,131,w,34,"#315768" if mode=="day" else "#243c52")
    r(d,0,131,w,3,"#627e79" if mode=="day" else "#53646a")
    for i in range(45):
        x=rng.randrange(w-16);y=rng.randrange(138,h);l=rng.randrange(4,18)
        r(d,x+round(2*math.sin(TAU*t+i)),y,l,1,
          "#638d91" if mode=="day" else ("#987e5b" if i%5==0 else "#406477"))
    if code in RAIN:
        for i in range(95):
            # Periodic rows wrap through the glass edge, exactly one cycle.
            x=(i*61+round(15*math.sin(TAU*t+i)))%w;y=(i*37+round(t*h*4))%h
            ln(d,[(x,y),(x-3,y+9)],"#b5d4d6",1)
    if code in SNOW:
        for i in range(66):
            x=(i*53+round(8*math.sin(TAU*t+i)))%w;y=(i*23+round(t*h*2))%h
            r(d,x,y,2,2,"#e2e9e1")
    if code in {45,48}:
        for y in range(31,h,21):r(d,0,y,w,3,"#8d9f9e")
    return im

def wood(d,x,y,w,h,base="#956d4d"):
    r(d,x,y,w,h,base);r(d,x,y,w,2,mix(base,"#e5bc88",.65))
    r(d,x,y+h-3,w,3,mix(base,"#322b28",.58))
    rng=random.Random(x+y)
    for i in range(max(4,w//6)):
        xx=x+rng.randrange(max(1,w-12));yy=y+rng.randrange(3,max(4,h-2))
        r(d,xx,yy,min(rng.randrange(5,18),x+w-xx),1,mix(base,"#534335",.25))
def plant(d,x,y,scale=1):
    # x,y is pot base; individually shaded sculptural leaves.
    def q(v):return round(v*scale)
    r(d,x-q(12),y-q(21),q(24),q(19),"#9a6850");r(d,x-q(14),y-q(23),q(28),q(5),"#c29471")
    r(d,x-q(8),y-q(18),q(3),q(13),"#b98762");r(d,x-q(13),y-2,q(26),q(2),"#4f4336")
    for dx,dy,ww,hh in [(-24,-56,18,10),(5,-62,21,11),(-14,-77,16,12),(12,-40,22,11),(-27,-37,20,11),(0,-50,16,13)]:
        ln(d,[(x,y-q(20)),(x+q(dx+ww//2),y+q(dy+hh//2))],"#5b9475",max(1,q(2)))
        p(d,[(x+q(dx),y+q(dy+hh//2)),(x+q(dx+5),y+q(dy)),(x+q(dx+ww),y+q(dy+1)),(x+q(dx+ww-4),y+q(dy+hh)),(x+q(dx+4),y+q(dy+hh))],"#397e64")
        ln(d,[(x+q(dx+4),y+q(dy+3)),(x+q(dx+ww-4),y+q(dy+3))],"#79b28c")
def book(d,x,y,h,w,c):
    r(d,x,y-h,w,h,c);r(d,x+1,y-h+2,w-2,2,"#c9b78c")
    r(d,x+1,y-7,w-2,2,"#aa9d7f");r(d,x+w-2,y-h+2,2,h-2,mix(c,"#223830",.45))

def room_base(mode,code):
    im=Image.new("RGB",(W,H));d=ImageDraw.Draw(im)
    # Emerald wall, radial ambient lighting quantized to deliberate pixel bands.
    a="#1b3933" if mode!="night" else "#142c2d"; b="#43665a" if mode=="day" else "#2d5148"
    for y in range(315):
        r(d,0,y,W,1,mix(a,b,round((.25+.55*y/315)*18)/18))
    for x in range(0,W,48):
        r(d,x,0,1,313,"#203e36");r(d,x+1,0,1,313,"#35574b" if mode=="day" else "#25443b")
    # Warm lamp illumination, polygonal light bands, and wall moulding.
    for i in range(6,0,-1):
        p(d,[(393-i*16,231-i*12),(430+i*15,231-i*12),(473+i*12,313),(342-i*12,313)],mix(a,"#866d47",.06+(7-i)*.035))
    r(d,0,0,W,9,"#101f20");r(d,0,9,W,3,"#4f6a5e")
    r(d,0,305,W,5,"#577267");r(d,0,310,W,6,"#152b27")
    # Floorboards with perspective.
    r(d,0,316,W,134,"#293b35")
    for yy in [329,349,375,409,449]:
        r(d,0,yy,W,2,"#1c2e2a")
        r(d,0,yy+2,W,1,"#3c4e44")
    for xx in range(-440,1300,94):ln(d,[(400+(xx-400)*.52,316),(xx,450)],"#1c302b",2)
    rng=random.Random(5)
    for i in range(220):
        x,y=rng.randrange(W),rng.randrange(320,450);r(d,x,y,rng.randrange(3,12),1,"#31473e")
    # Window casing and shadow. Glass is composited dynamically.
    r(d,36,36,388,192,"#142824");r(d,39,35,385,186,"#496c60")
    r(d,42,38,379,180,"#a0b5a0");r(d,46,43,371,172,"#1c3933")
    r(d,36,213,394,9,"#8fa99a");r(d,36,222,394,5,"#3b5a4c")
    # Curtain and brass rod
    r(d,31,28,405,3,"#ad9d6d");e(d,27,25,8,8,"#d3b783");e(d,434,25,8,8,"#d3b783")
    for x in [34,413]:
        p(d,[(x,32),(x+13,32),(x+16,106),(x+9,144),(x+13,206),(x-4,206),(x,144),(x-6,106)],"#264b42")
        ln(d,[(x+3,33),(x+6,106),(x+2,144),(x+6,201)],"#50806b",2)
        r(d,x-2,143,15,3,"#b7a477")
    # Framed commit board, inset charcoal green, brass screws.
    r(d,449,38,319,194,"#132823");r(d,445,33,322,193,"#957b58");r(d,448,36,316,187,"#c1a67b")
    r(d,451,39,310,181,"#172e29");r(d,454,42,304,175,"#203a32")
    for x in [449,761]:
        for y in [37,223]:e(d,x,y,3,3,"#e5c997")
    r(d,465,71,281,1,"#587b65")
    for i in range(4):
        yy=79+i*32
        r(d,466,yy,280,27,"#253e34" if i%2==0 else "#203a31")
        r(d,470,yy+6,3,15,"#78ba94")
    # Shelf with books, retro speaker, plant.
    wood(d,505,255,238,8,"#896746");r(d,520,263,7,7,"#665740");r(d,720,263,7,7,"#665740")
    for i,(ht,c) in enumerate([(21,"#8e694e"),(25,"#577e73"),(18,"#6d8d9b"),(23,"#a58d62"),(20,"#597c62")]):
        book(d,513+i*9,255,ht,8,c)
    r(d,563,235,26,20,"#283d36");r(d,566,238,20,14,"#162b26");e(d,572,241,8,8,"#55786c")
    plant(d,718,256,.33)
    # Desk with angular pixel shadows and grain.
    p(d,[(54,295),(428,295),(452,360),(101,376),(51,343)],"#182e29")
    wood(d,57,286,380,12,"#9b754f");r(d,62,298,369,6,"#68513a")
    for x in (69,416):
        wood(d,x,304,13,91,"#77583d");r(d,x+8,305,5,90,"#473b2e")
    r(d,70,376,358,5,"#584632")
    # drawers and handles
    wood(d,61,305,66,62,"#796044")
    for yy in [308,337]:
        r(d,65,yy,57,24,"#967554");r(d,65,yy,57,2,"#ae8e67")
        r(d,87,yy+8,15,3,"#c8ad82");r(d,87,yy+11,15,1,"#574a37")
    # Large monitor on desk
    r(d,106,225,171,56,"#112421");r(d,110,221,171,56,"#314f47");r(d,113,224,165,50,"#102b27")
    r(d,115,226,161,46,"#173f34");r(d,117,228,157,42,"#0e2825")
    r(d,119,230,153,2,"#31634a")
    r(d,192,276,9,8,"#536f63");r(d,170,284,50,3,"#6f8270")
    # Keyboard, trackpad and headphones.
    p(d,[(144,280),(235,280),(243,287),(137,287)],"#748177")
    for y in [282,285]:
        for x in range(146,235,6):r(d,x,y,4,1,"#c0c7ac")
    e(d,253,279,19,8,"#697b6c");r(d,262,279,1,5,"#a8b79e")
    e(d,300,259,21,22,"#142622");e(d,303,262,15,15,"#66816f")
    r(d,298,271,6,10,"#263d35");r(d,318,271,5,10,"#263d35")
    # Espresso mug, book, desktop plant.
    wood(d,344,277,30,6,"#7c9777");wood(d,341,271,34,6,"#9a6a50")
    e(d,291,270,14,8,"#dbbf91");r(d,291,270,14,12,"#ba9874");e(d,291,268,14,5,"#edd2a2");e(d,294,269,8,2,"#473d31")
    e(d,302,273,9,6,"#d8b78f");e(d,305,274,4,3,"#554a36")
    plant(d,82,287,.82)
    # Articulated lamp, warm pool of light and metal lamp shade.
    e(d,385,280,40,7,"#685937");r(d,404,256,4,27,"#a99062")
    ln(d,[(406,257),(390,240),(414,226)],"#b9a677",4)
    e(d,386,236,8,8,"#dbc58b");e(d,410,222,7,7,"#dcc48c")
    p(d,[(405,222),(430,224),(443,242),(397,242)],"#b79e6b")
    r(d,400,239,40,3,"#ffe3a0");r(d,409,222,19,2,"#e6cd90")
    # Low sofa, quilted back, arm rests, cushion.
    p(d,[(489,319),(748,319),(774,364),(469,370)],"#1b302a")
    r(d,513,273,218,55,"#263f36");r(d,509,286,225,45,"#416554")
    for x in range(516,723,24):
        r(d,x,286,2,32,"#37594a");r(d,x+3,287,18,1,"#6a8c6c")
    r(d,503,311,238,20,"#648270");r(d,508,312,228,3,"#8da58a")
    r(d,503,328,238,9,"#2d493d")
    for x in [499,730]:r(d,x,292,17,42,"#4c7360");r(d,x,292,17,4,"#84a18a")
    r(d,513,337,9,23,"#8a6b48");r(d,722,337,9,23,"#8a6b48")
    p(d,[(535,300),(554,291),(697,291),(716,300),(712,319),(541,319)],"#986f5b")
    p(d,[(540,298),(556,288),(696,288),(711,299),(708,312),(546,312)],"#be9778")
    ln(d,[(547,309),(707,309)],"#d5b18b",2)
    # Pillow to the right; woven rug on the floor.
    p(d,[(685,273),(713,269),(722,297),(693,301)],"#7b9477")
    ln(d,[(686,273),(711,270),(720,296)],"#b0b99b")
    p(d,[(175,367),(447,367),(482,439),(132,439)],"#527968")
    p(d,[(183,373),(440,373),(464,433),(150,433)],"#829b82")
    p(d,[(190,379),(433,379),(451,427),(163,427)],"#3e6657")
    for x in range(189,435,15):
        p(d,[(x,383),(x+4,383),(x+7,387),(x+3,387)],"#72937b")
        p(d,[(x,418),(x+4,418),(x+7,422),(x+3,422)],"#72937b")
    for x in range(142,480,10):ln(d,[(x,439),(x-2,444)],"#b2b99a")
    return im

def play_motion(t):
    # continuous shuttle; approach, chase, jump, recover and pause near turns.
    u=(1-math.cos(TAU*t))/2
    x=200+197*u
    direction=1 if math.sin(TAU*t)>=0 else -1
    jump=12*pulse(t,.25,.10)+16*pulse(t,.74,.095)
    gait=math.sin(TAU*t*12)
    pace=abs(math.sin(TAU*t))
    return x,direction,jump,gait,pace

def play_cat(im,t):
    d=ImageDraw.Draw(im);x,face,jump,gait,pace=play_motion(t)
    y=404-jump
    # The yarn follows a phase-shifted smooth trajectory rather than teleporting.
    bx=x+42*math.sin(TAU*t)
    by=422-5*pulse(t,.25,.1)-6*pulse(t,.74,.1)
    e(d,bx-9,by+5,20,5,"#29493e")
    e(d,bx-8,by-10,17,17,"#b66f63");e(d,bx-6,by-8,12,11,"#d8927d")
    for i in range(4):
        dy=(i*4+round(t*16))%13
        ln(d,[(bx-6,by-8+dy),(bx+4,by-5+dy)],"#e7af95")
    ln(d,[(bx+7,by+2),(bx+13,by+5),(bx+20,by+3)],"#d18c78")
    e(d,x-31,420,64,7,"#28483d")
    # Locally drawn 76×49 cat, then mirrored. Subpixel poses are rounded.
    cat=Image.new("RGBA",(84,62));c=ImageDraw.Draw(cat)
    dark="#6f4734"; fur="#d89960"; shadow="#b7754b"; light="#ebbc83";cream="#f3ddbb"
    # Tail joint and tip move cyclically, raised while running.
    tip=11+round(7*math.sin(TAU*t*3))
    ln(c,[(23,36),(12,28),(6,tip+10),(11,tip)],dark,7)
    ln(c,[(23,35),(12,27),(7,tip+10),(12,tip)],fur,4)
    ln(c,[(7,tip+10),(9,tip+5)],shadow,3)
    # Far legs, alternating stance.
    stride=round(gait*5*pace)
    for lx,shift in [(25,-stride),(49,stride)]:
        p(c,[(lx,39),(lx+8,40),(lx+8+shift,50),(lx+shift,52),(lx-2+shift,46)],dark)
        r(c,lx+shift,48,8,4,shadow)
    e(c,16,22,43,25,dark);e(c,18,23,40,22,fur)
    e(c,20,28,30,17,shadow);e(c,22,24,28,13,fur)
    # Stripes and belly.
    for xx,yy in [(27,25),(36,25),(45,26)]:p(c,[(xx,yy),(xx+4,yy),(xx+2,yy+8),(xx-1,yy+5)],shadow)
    e(c,41,34,17,10,cream)
    # Foreground legs with stepping paws.
    for lx,shift in [(22,stride),(49,-stride)]:
        p(c,[(lx,38),(lx+8,39),(lx+8+shift,48),(lx+shift,52),(lx-2+shift,46)],dark)
        r(c,lx+shift,45,7,5,fur);r(c,lx+shift,49,8,3,cream)
    # Face, triangular ears, whiskers and nose. Ear flick uses smooth pulse.
    ear=round(3*pulse(t,.48,.055))
    p(c,[(50,25),(49,9),(58,16),(66,14),(75,7+ear),(77,27)],dark)
    p(c,[(52,22),(52,12),(60,20)],fur);p(c,[(69,21),(75,11+ear),(75,24)],fur)
    p(c,[(53,16),(57,21),(53,21)],"#d9a498");p(c,[(73,15+ear),(73,22),(70,22)],"#d9a498")
    e(c,48,18,31,24,dark);e(c,50,20,27,20,light)
    p(c,[(57,21),(60,21),(59,29),(56,26)],shadow);p(c,[(68,21),(71,21),(69,28)],shadow)
    e(c,52,30,12,10,cream);e(c,64,30,12,10,cream)
    blink=pulse(t,.50,.025)>.5
    if blink:ln(c,[(55,29),(59,30)],dark);ln(c,[(68,29),(72,28)],dark)
    else:
        r(c,55,27,3,5,"#243c31");r(c,69,27,3,5,"#243c31");r(c,56,27,1,1,"#e5eee0");r(c,70,27,1,1,"#e5eee0")
    p(c,[(62,32),(67,32),(64,35)],"#b67570");ln(c,[(64,35),(64,37),(61,38)],dark);ln(c,[(64,37),(67,38)],dark)
    ln(c,[(52,35),(47,34)],"#eee1c8");ln(c,[(75,35),(80,34)],"#eee1c8")
    if face<0:cat=cat.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im.paste(cat,(round(x-42),round(y-42)),cat)

def sleep_cat(im,t):
    d=ImageDraw.Draw(im);breath=round(2*math.sin(TAU*t*3));stretch=pulse(t,.65,.14)
    x,y=622,295
    e(d,x-61,y+5,117,12,"#785c4f")
    # Curled grey tabby body with visible layered fur and sleeping face.
    e(d,x-50,y-22-breath,91+round(8*stretch),38+breath,"#4b5b57")
    e(d,x-47,y-20-breath,85+round(8*stretch),34+breath,"#8d9b91")
    e(d,x-35,y-13,65,26,"#b5bfb1")
    for i in range(5):
        xx=x-28+i*12;p(d,[(xx,y-18-breath),(xx+6,y-19-breath),(xx+2,y-8),(xx-2,y-9)],"#677970")
    # Curled tail covers the paws and gently flicks at the tip.
    tip=round(5*pulse(t,.37,.07))
    ln(d,[(x+37,y-8),(x+43,y+1),(x+32,y+12),(x+9,y+10),(x-2,y+7-tip)],"#50625b",10)
    ln(d,[(x+37,y-8),(x+43,y+1),(x+32,y+12),(x+9,y+10),(x-2,y+7-tip)],"#a2afa1",6)
    for xx,yy in [(x+37,y-3),(x+32,y+9),(x+18,y+10)]:r(d,xx,yy,3,5,"#788b7f")
    # Tiny stretched front paw, white chest.
    e(d,x-44-round(15*stretch),y+6,29+round(9*stretch),8,"#d4dcd1")
    hx=x-42-round(5*stretch);hy=y-11-breath//2
    ear=round(4*pulse(t,.37,.055))
    p(d,[(hx-13,hy+4),(hx-14,hy-16+ear),(hx-2,hy-7),(hx+10,hy-9),(hx+19,hy-17),(hx+20,hy+4)],"#536560")
    p(d,[(hx-11,hy-9+ear),(hx-5,hy-3),(hx-11,hy)],"#c6a3a0")
    p(d,[(hx+15,hy-10),(hx+17,hy-1),(hx+10,hy-4)],"#c6a3a0")
    e(d,hx-16,hy-7,40,28,"#52635d");e(d,hx-14,hy-5,36,25,"#adb9ad")
    e(d,hx-12,hy+7,16,12,"#dfe3d5");e(d,hx+5,hy+7,16,12,"#dfe3d5")
    ln(d,[(hx-9,hy+6),(hx-5,hy+8),(hx-1,hy+6)],"#42524c",2)
    ln(d,[(hx+8,hy+6),(hx+12,hy+8),(hx+16,hy+6)],"#42524c",2)
    p(d,[(hx+2,hy+10),(hx+7,hy+10),(hx+4,hy+13)],"#b77f7c")
    ln(d,[(hx+4,hy+13),(hx+4,hy+15),(hx+1,hy+16)],"#53645b")
    # Soft, periodic z symbols. Fade at wrap boundaries.
    for i in range(3):
        u=(t*2+i/3)%1;alpha=math.sin(math.pi*u)
        xx=600+i*17+round(u*9); yy=266-round(u*30)
        col=mix("#385749","#c9e7cb",alpha)
        s=4+i
        ln(d,[(xx,yy),(xx+s,yy),(xx,yy+s),(xx+s,yy+s)],col,1)

def frame_art(base,mode,code,frame):
    t=(frame%FRAMES)/FRAMES
    im=base.copy();im.paste(sky_scene(mode,code,t),WINDOW[:2]);d=ImageDraw.Draw(im)
    # mullions and glass glints, always over the weather layer.
    r(d,229,48,8,165,"#26463d");r(d,229,48,2,165,"#9eb6a4")
    r(d,51,129,363,6,"#36584e");r(d,51,129,363,1,"#adc3af")
    for x in (54,239):r(d,x,49,1,163,"#c1d1bc")
    # Window highlights, desk indicator, and lamp.
    r(d,269,269,3,2,"#84dcad" if math.sin(TAU*t*3)>0 else "#2f654d")
    play_cat(im,(t+.12)%1);sleep_cat(im,t)
    return im

def native_labels(im,now,weather,commits,live,user,weather_names,demo=False):
    # Labels are rendered at actual output resolution (no upscaled bitmap text).
    text(im,465,49,"RECENT COMMITS",13,"#dbedda")
    state="DEMO" if demo else "SYNCED" if live["commits"] else "CACHED" if commits is not None else "OFFLINE"
    text(im,701,52,state,9,"#9ac5a5",46)
    if commits:
        for i,c in enumerate(commits[:4]):
            yy=80+i*32
            text(im,480,yy,c["repo"].split("/")[-1],11,"#91d1ad",211)
            try: date=datetime.fromisoformat(c["date"].replace("Z","+00:00")).astimezone(now.tzinfo).strftime("%d %b")
            except (TypeError,ValueError):date=""
            text(im,710,yy+1,date,9,"#b8c7ae",35)
            text(im,480,yy+13,c["message"],11,"#ebecde",262)
    else:
        text(im,481,92,"No public commits found" if commits==[] else "Waiting for GitHub sync",12,"#d9e4d5",250)
        text(im,481,113,"Refresh from GitHub Actions.",10,"#9cb9a5",250)
    weather_text=(f"{weather['temp']:.0f}°C · {weather_names.get(weather['code'],'Unknown')}" if weather else "Weather unavailable")
    if weather and not live["weather"] and not demo:weather_text+=" · cached"
    text(im,49,15,"CAIRO  "+now.strftime("%H:%M"),10,"#e1e9d4")
    text(im,157,15,weather_text,10,"#c4d9c4",248)
    text(im,123,236,"> "+user,11,"#80e1b5",135)
    text(im,123,249,"$ git status",10,"#94bca4",135)
    # Tiny clock tag: visible snapshot, no distracting global header/footer.
    text(im,464,211,"DEMO DATA" if demo else "Updated "+now.strftime("%d %b · %H:%M Cairo"),8,"#8eac97",275)
    return im
