#!/usr/bin/env python3
"""Render an original animated pixel-art developer room. No external art assets."""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import sys
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H, SCALE, FRAMES = 480, 280, 2, 32
ZONE = ZoneInfo("Africa/Cairo")
WEATHER = {0:"Clear",1:"Mostly clear",2:"Partly cloudy",3:"Overcast",45:"Fog",48:"Fog",
           51:"Drizzle",53:"Drizzle",55:"Drizzle",56:"Drizzle",57:"Drizzle",
           61:"Rain",63:"Rain",65:"Heavy rain",66:"Freezing rain",67:"Freezing rain",
           71:"Snow",73:"Snow",75:"Snow",77:"Snow",80:"Showers",81:"Showers",
           82:"Heavy showers",85:"Snow",86:"Snow",95:"Thunderstorm",96:"Thunderstorm",99:"Thunderstorm"}
RAIN = {51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99}
SNOW = {71,73,75,77,85,86}


def request_json(url, token=None):
    headers = {"User-Agent":"KareemCodez-DevRoom/1.0", "Accept":"application/json"}
    if url.startswith("https://api.github.com/"):
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
        if token:
            headers["Authorization"] = "Bearer " + token
    with urlopen(Request(url, headers=headers), timeout=12) as response:
        return json.load(response)


def get_weather():
    q = urlencode({"latitude":30.0444,"longitude":31.2357,
                   "current":"temperature_2m,weather_code,is_day",
                   "daily":"sunrise,sunset","timezone":"Africa/Cairo","forecast_days":1})
    data = request_json("https://api.open-meteo.com/v1/forecast?" + q)
    c, d = data["current"], data["daily"]
    return {"temp":float(c["temperature_2m"]), "code":int(c["weather_code"]),
            "day":bool(c["is_day"]), "sunrise":d["sunrise"][0], "sunset":d["sunset"][0],
            "observed":c["time"]}


def get_commits(user, token=None):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", user):
        raise ValueError("Invalid GitHub username")
    q = urlencode({"q":f"author:{user} is:public","sort":"committer-date","order":"desc","per_page":30})
    data = request_json("https://api.github.com/search/commits?" + q, token)
    if data.get("incomplete_results"):
        raise ValueError("GitHub returned incomplete search results")
    commits, seen = [], set()
    for item in data["items"]:
        repo, commit = item["repository"], item["commit"]
        message = commit["message"].splitlines()[0] if commit["message"].splitlines() else "(no message)"
        sha = item["sha"]
        if repo.get("private") or sha in seen or message.startswith("chore(devroom):"):
            continue
        seen.add(sha)
        commits.append({"repo":repo["full_name"],"message":message,"date":commit["committer"]["date"],"sha":sha})
        if len(commits) == 4:
            break
    return commits


def load_cache(path):
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_cache(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def collect(user, token, cache_path, offline=False):
    cache = load_cache(cache_path)
    live = {}
    for name, fetch in (("weather", get_weather), ("commits", lambda: get_commits(user, token))):
        if not offline:
            try:
                value = fetch()
                cache[name] = {"value":value,"fetched":datetime.now(timezone.utc).isoformat()}
                live[name] = True
                continue
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                print(f"{name} unavailable ({type(exc).__name__}); using cache if present", file=sys.stderr)
        live[name] = False
    if not offline:
        save_cache(cache_path, cache)
    return cache.get("weather",{}).get("value"), cache.get("commits",{}).get("value"), live


def phase(now, weather):
    if weather:
        try:
            rise = datetime.fromisoformat(weather["sunrise"]).replace(tzinfo=ZONE)
            setting = datetime.fromisoformat(weather["sunset"]).replace(tzinfo=ZONE)
            if rise.date() == now.date():
                if abs(now-rise) < timedelta(minutes=45): return "dawn"
                if abs(now-setting) < timedelta(minutes=45): return "dusk"
                return "day" if rise < now < setting else "night"
        except (ValueError, KeyError, TypeError):
            pass
    h = now.hour
    return "dawn" if h == 6 else "dusk" if h == 18 else "day" if 7 <= h < 18 else "night"


@lru_cache(maxsize=16)
def font(size):
    return ImageFont.load_default(size=size)


def label(im, xy, value, color="#c5eee0", size=9, limit=None):
    value = str(value)
    f = font(size)
    if limit is not None and f.getlength(value) > limit:
        while value and f.getlength(value+"…") > limit: value = value[:-1]
        value += "…"
    # Binary mask preserves hard-edged pixel lettering.
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).text(xy, value, font=f, fill=255, anchor="lt")
    im.paste(color, (0,0), mask.point(lambda a: 255 if a >= 125 else 0))


def rect(d, x,y,w,h,c):
    if w > 0 and h > 0: d.rectangle((x,y,x+w-1,y+h-1),fill=c)


def cloud(d,x,y,c):
    rect(d,x,y+6,37,7,c); rect(d,x+4,y+3,28,11,c)
    rect(d,x+10,y,14,12,c); rect(d,x+23,y+4,7,10,c)


def window(im, now, weather, frame):
    # Render at the exact local pixel resolution, then clip all weather to the glass.
    sky = Image.new("RGB",(164,104))
    d = ImageDraw.Draw(sky)
    mode = phase(now,weather)
    colors = {"night":("#101b38","#34566c"),"day":("#487da0","#b6d7c6"),
              "dawn":("#30466c","#f1aa86"),"dusk":("#29395e","#e39480")}
    code = weather.get("code") if weather else None
    top,bottom = (tuple(bytes.fromhex(c[1:])) for c in colors[mode])
    if code in {3,45,48}|RAIN|SNOW:
        top=tuple(round(c*.75) for c in top)
        bottom=tuple(round(c*.83) for c in bottom)
    for y in range(0,104,4):
        t=y/100
        rgb=tuple(round(a+(b-a)*t) for a,b in zip(top,bottom))
        rect(d,0,y,164,4,rgb)
    rng=random.Random(19)
    if mode=="night" and code not in {3,45,48}|RAIN|SNOW:
        for i in range(42):
            x,y=rng.randrange(3,161),rng.randrange(4,71)
            rect(d,x,y,1+(i%11==0),1,"#d2e5d8" if (i+frame//4)%4 else "#769cb0")
        d.ellipse((119,11,138,30),fill="#f0e9c7")
        d.ellipse((125,7,140,24),fill="#182844")
    elif mode!="night" and code not in {3,45,48}|RAIN|SNOW:
        x = 30 if mode=="dawn" else 121 if mode=="dusk" else 81
        y = 57 if mode in {"dawn","dusk"} else 18
        d.ellipse((x,y,x+18,y+18),fill="#ffe0a1")
    if code in {1,2,3,45,48}|RAIN|SNOW:
        for i in range(4 if code==3 or code in RAIN else 2):
            cloud(d,((8+i*51+frame//5)%200)-20,12+i%2*19,
                  "#7696a5" if mode=="night" or code in RAIN else "#d2e0d7")
    # Distant Cairo-inspired skyline; original, fictional silhouettes.
    rng=random.Random(7)
    for x in range(-4,164,12):
        height=rng.randrange(13,27)
        rect(d,x,104-height,11,height,"#476673" if mode=="day" else "#304552")
    for x,w,h in [(0,17,33),(19,19,24),(43,16,41),(65,24,29),(92,16,35),(117,22,23),(143,21,42)]:
        y=104-h
        rect(d,x,y,w,h,"#263f49" if mode!="day" else "#42636b")
        rect(d,x+w//2-2,y-3,4,3,"#263f49")
        for xx in range(x+3,x+w-2,5):
            for yy in range(y+5,100,8):
                if rng.random()>.27: rect(d,xx,yy,2,3,"#dcb379" if mode=="night" else "#86a4a0")
    # A slender tower on the skyline.
    rect(d,108,54,3,50,"#293d48"); rect(d,105,56,9,5,"#293d48"); rect(d,109,46,1,8,"#293d48")
    if code in RAIN:
        for i in range(55):
            x=(i*37-frame*3)%166; y=(i*19+frame*6)%109
            d.line((x,y,x-2,y+5),fill="#b2d2d8",width=1)
    elif code in SNOW:
        for i in range(40):
            rect(d,(i*43+frame//4)%164,(i*17+frame*2)%104,1,2,"#e0eae5")
    elif code in {45,48}:
        for y in range(20,104,14): rect(d,0,y,164,3,"#829c9d")
    im.paste(sky,(34,42))
    d=ImageDraw.Draw(im)
    rect(d,113,42,5,104,"#263e3b");rect(d,114,42,1,104,"#76978b")
    rect(d,34,94,164,4,"#263e3b")
    rect(d,29,146,174,5,"#8ca797");rect(d,29,151,174,4,"#35554b")
    for x in [34,118]: rect(d,x,42,1,104,"#aac2b5")


def plant(d,x,y):
    rect(d,x-3,y+12,24,4,"#233432");rect(d,x,y+10,17,11,"#a56d55")
    rect(d,x+2,y+10,13,2,"#d0956e");rect(d,x+7,y-10,2,21,"#57947b")
    for xx,yy in [(x-5,y-7),(x+9,y-14),(x+15,y-3),(x-5,y+2),(x+3,y-19)]:
        rect(d,xx,yy,9,5,"#397c64");rect(d,xx+2,yy,7,2,"#78b494")


def sprite(d,x,y,pattern,palette,scale=2,flip=False):
    for yy,row in enumerate(pattern):
        if flip: row=row[::-1]
        for xx,ch in enumerate(row):
            if ch in palette: rect(d,x+xx*scale,y+yy*scale,scale,scale,palette[ch])


CAT={"o":"#9b5239","a":"#d99055","l":"#f4c78c","w":"#f6e5c6","e":"#26332d","p":"#d98c86"}
KITTEN=[
"........o........",
".......oao.......",
".......oao...o.o.",
"........ao..oaoao",
"....oooooo..opapo",
"...oaaaalaooalalo",
"..oaaaaaalaoawewo",
"..oaalaaaaaaawpwo",
"..oaaaaaaaalawwlo",
"...oaaaaaaaooooo.",
"....ooaaooao.....",
".....ooo..oo.....",
]
SLEEP={"o":"#6b7772","a":"#a1aaa1","l":"#d7ded2","w":"#f1e9d5","e":"#23352f","p":"#d2928b"}
SLEEPER=[
"..................",
".....oo..oo.......",
"....oalooolo......",
"...oalalalalo.....",
"..oaalalaaaalo....",
".oaaalalalalalo...",
".oaaaalaaalaloo...",
".oalaaaalaaaaoo...",
"..oaaalaaaaoo.....",
"...oooooooooooo...",
]
# Separate curled tail, head and closed eyes on the sleeping kitten.
HEAD=[".o...o.","oao.oao","olalalo","oeeweeo","olwpwlo",".ooooo."]


def draw_room(now, weather, commits, live, frame, user, demo=False):
    im=Image.new("RGB",(W,H),"#102724");d=ImageDraw.Draw(im)
    # Wall paneling and ambient green tones.
    for y in range(0,203,4):
        c=(20+int(y/22),43+int(y/22),39+int(y/30))
        rect(d,0,y,W,4,c)
    for x in range(0,W,24): rect(d,x,30,1,171,"#1b3b34")
    rect(d,0,0,W,4,"#0b1b1a"); rect(d,0,27,W,2,"#376052")
    rect(d,0,30,W,2,"#102622")
    label(im,(19,10),user.upper()+" / DEVROOM","#a2e6c4",13,196)
    label(im,(338,11),now.strftime("CAIRO  %H:%M"),"#d1eee1",12)
    # Window shadow and frame
    rect(d,25,38,181,119,"#0d211f");rect(d,28,35,176,114,"#55786c")
    rect(d,31,38,170,110,"#223f37");rect(d,31,37,170,2,"#a0b6a5")
    window(im,now,weather,frame)
    d=ImageDraw.Draw(im)
    # Weather in the header, clear of the desktop furniture.
    status = (f"{weather['temp']:.0f}°C  {WEATHER.get(weather['code'],'Unknown')}" if weather else "Weather unavailable")
    if weather and not live["weather"] and not demo: status += " *"
    label(im,(221,11),status,"#b3dfcb",10,111)
    # Commit board
    rect(d,219,38,242,132,"#0b201c");rect(d,216,34,242,133,"#698275")
    rect(d,219,37,236,127,"#132d27");rect(d,221,39,232,123,"#1a3930")
    for x,y in [(220,38),(453,38),(220,163),(453,163)]:rect(d,x,y,2,2,"#b0c3ad")
    rect(d,226,44,5,5,"#81d8af")
    label(im,(235,41),"RECENT COMMITS","#d0f2db",12)
    label(im,(387,44),"DEMO" if demo else "SYNCED" if live["commits"] else "CACHED" if commits is not None else "OFFLINE","#92c4ac",8,62)
    rect(d,226,57,221,1,"#4e7761")
    if commits:
        for i,c in enumerate(commits[:4]):
            yy=62+i*24
            rect(d,228,yy+3,4,4,"#80d8ab")
            if i<3: rect(d,229,yy+7,1,18,"#3f7159")
            repo=c["repo"].split("/")[-1]
            try: date=datetime.fromisoformat(c["date"].replace("Z","+00:00")).astimezone(ZONE).strftime("%d %b")
            except (ValueError,TypeError): date=""
            label(im,(237,yy),repo,"#99d6b4",10,158)
            label(im,(414,yy),date,"#9cb7a5",8,32)
            label(im,(237,yy+11),c["message"],"#dce5d5",9,210)
    else:
        label(im,(237,77),"No public commits found" if commits==[] else "Waiting for GitHub sync","#c1dfc9",11,208)
        label(im,(237,93),"Run the refresh workflow.","#83ad96",9,207)
    # Floor perspective
    rect(d,0,201,W,79,"#263630"); rect(d,0,201,W,4,"#102520")
    for yy in [216,235,260,279]:rect(d,0,yy,W,1,"#182b25")
    for xx in range(-220,710,43):d.line((240+(xx-240)*.55,202,xx,279),fill="#1a302a",width=1)
    # desk lamp and workstation
    rect(d,33,183,208,12,"#0c231f")
    rect(d,32,180,210,9,"#a07d57");rect(d,32,181,210,2,"#d0a878")
    rect(d,35,189,204,4,"#624e3b")
    rect(d,42,193,9,52,"#594c3c");rect(d,44,193,2,52,"#957858")
    rect(d,223,193,9,52,"#594c3c");rect(d,225,193,2,52,"#957858")
    # monitor: placed on desk, lower left (not blocking window label)
    rect(d,67,151,73,30,"#0d1f1e");rect(d,69,153,69,25,"#45655b")
    rect(d,71,155,65,21,"#0c2925");rect(d,99,178,9,6,"#59776b");rect(d,88,184,32,2,"#466157")
    label(im,(75,157),"> hello, world","#8ee9b6",8)
    label(im,(75,166),"$ git status","#92b6a4",8)
    if frame%16<8:rect(d,121,172,3,1,"#9de1bc")
    rect(d,146,181,38,5,"#526e67")
    for xx in range(148,182,4):rect(d,xx,182,2,1,"#99a99a")
    rect(d,190,181,10,5,"#e0baa1");rect(d,193,178,4,4,"#e0baa1")
    # small plant on desk and lit lamp
    plant(d,47,160)
    rect(d,212,157,3,24,"#c7a76c");rect(d,204,179,18,3,"#a07d4e")
    rect(d,202,150,22,8,"#c3a977");rect(d,206,146,14,4,"#bca06f");rect(d,201,157,24,2,"#f9dc99")
    # low bench to the right, books and trailing plant
    rect(d,272,205,176,5,"#8d7253");rect(d,272,210,176,6,"#554c39")
    rect(d,278,216,7,25,"#66543d");rect(d,434,216,7,25,"#66543d")
    for i,(color,height) in enumerate([("#b98259",24),("#58947b",29),("#6b8d9d",20),("#ae9471",26)]):
        x=417+i*6;rect(d,x,205-height,5,height,color);rect(d,x,208-height,5,2,"#d0b98a")
    plant(d,282,185)
    # Sleeping kitten on a cushion
    rect(d,321,197,79,8,"#6f5148");rect(d,325,192,71,7,"#b18b70");rect(d,330,191,61,3,"#d1ab82")
    breathe = 1 if frame//8%2 else 0
    sprite(d,340,173-breathe,SLEEPER,SLEEP,2)
    sprite(d,329,181,HEAD,SLEEP,2)
    rect(d,330,194,12,2,"#f1e9d5")
    label(im,(375+frame//12*3,172-frame//4),"z","#d4ead4",9)
    label(im,(386+frame//16*2,162-frame//4),"Z","#9acfb1",10)
    # rug and the playing kitten, tracking a rolling ball of yarn.
    d.polygon([(86,242),(264,242),(283,271),(66,271)],fill="#537163")
    d.polygon([(92,247),(259,247),(270,266),(80,266)],fill="#34594e")
    for x in range(92,260,13):rect(d,x,249,4,2,"#9ab39c");rect(d,x,264,4,2,"#9ab39c")
    angle=frame*2*math.pi/FRAMES
    pos=math.sin(angle-0.65)
    catx=151+int(pos*30); jump=max(0,int(5*math.sin(frame*4*math.pi/FRAMES)))
    d.ellipse((catx+1,255,catx+37,260),fill="#29463c")
    flip=math.cos(frame*2*math.pi/FRAMES)<0
    sprite(d,catx,233-jump,KITTEN,CAT,2,flip)
    ballx=179+int(math.sin(angle)*45)
    d.ellipse((ballx,252,ballx+8,260),fill="#c87b6e")
    d.line((ballx+2,253,ballx+6,258),fill="#f1b19a",width=1)
    d.line((ballx+1,257,ballx+6,254),fill="#f1b19a",width=1)
    d.line((ballx+7,259,ballx+13,261,ballx+17,259),fill="#c87b6e",width=1)
    # Bottom timestamp and signature
    rect(d,0,272,W,8,"#102822")
    label(im,(8,273),"KAREEM  /  PIXEL STUDIO" + ("  /  * WEATHER CACHED" if weather and not live["weather"] and not demo else ""),"#8dac9c",7,280)
    label(im,(300,273),("DEMO SCENE" if demo else "UPDATED "+now.strftime("%d %b %H:%M")+" CAIRO"),"#8dac9c",7)
    return im


def render(out, now, weather, commits, live, user, demo=False):
    out.mkdir(parents=True,exist_ok=True)
    frames=[draw_room(now,weather,commits,live,i,user,demo).resize((W*SCALE,H*SCALE),Image.Resampling.NEAREST) for i in range(FRAMES)]
    # A single shared palette avoids animation color flashing.
    palette_image=frames[0].quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    frames=[f.quantize(palette=palette_image,dither=Image.Dither.NONE) for f in frames]
    frames[0].save(out/"devroom.gif",save_all=True,append_images=frames[1:],duration=110,loop=0,disposal=1,optimize=True)
    frames[0].convert("RGB").save(out/"devroom.png")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--user",default=os.getenv("GITHUB_USER","KareemCodez"))
    p.add_argument("--output",type=Path,default=ROOT/"assets")
    p.add_argument("--cache",type=Path,default=ROOT/"assets"/"cache.json")
    p.add_argument("--offline",action="store_true",help="Render without network; use cache if available.")
    p.add_argument("--demo",choices=["day","night","rain","dusk"],help="Use clearly labeled sample data for previews only.")
    a=p.parse_args()
    now=datetime.now(ZONE)
    if a.demo:
        hour={"day":12,"night":22,"rain":15,"dusk":18}[a.demo]
        now=now.replace(hour=hour,minute=15)
        weather={"temp":22,"code":61 if a.demo=="rain" else 2 if a.demo=="day" else 0,
                 "day":hour<18,"sunrise":now.replace(hour=6,minute=10).isoformat(timespec="minutes"),
                 "sunset":now.replace(hour=18,minute=15).isoformat(timespec="minutes")}
        commits=[{"repo":"sample/"+repo,"message":message,"date":now.isoformat()} for repo,message in [
            ("Ascend","feat: improve study planner"),("TRAIL","test: validate math feedback"),
            ("DevRoom","feat: animate pixel kittens"),("Sandbox","docs: update project notes")]]
        live={"weather":False,"commits":False}
    else:
        weather,commits,live=collect(a.user,os.getenv("GITHUB_TOKEN"),a.cache,a.offline)
    render(a.output,now,weather,commits,live,a.user,bool(a.demo))
    print(f"Rendered {a.output/'devroom.gif'} and PNG ({W*SCALE}x{H*SCALE}, {FRAMES} frames).")


if __name__=="__main__": main()
