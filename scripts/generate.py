#!/usr/bin/env python3
"""Render an original animated pixel-art developer room. No external art assets."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from PIL import Image
import art

ROOT = Path(__file__).resolve().parents[1]
W, H, SCALE, FRAMES, DURATION = art.W, art.H, art.SCALE, art.FRAMES, art.DURATION
ZONE = ZoneInfo("Africa/Cairo")
WEATHER = {0:"Clear",1:"Mostly clear",2:"Partly cloudy",3:"Overcast",45:"Fog",48:"Fog",
           51:"Drizzle",53:"Drizzle",55:"Drizzle",56:"Drizzle",57:"Drizzle",
           61:"Rain",63:"Rain",65:"Heavy rain",66:"Freezing rain",67:"Freezing rain",
           71:"Snow",73:"Snow",75:"Snow",77:"Snow",80:"Showers",81:"Showers",
           82:"Heavy showers",85:"Snow",86:"Snow",95:"Thunderstorm",96:"Thunderstorm",99:"Thunderstorm"}
RAIN = {51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99}
SNOW = {71,73,75,77,85,86}


def request_json(url, token=None):
    headers = {"User-Agent":"KareemCodez-DevRoom/2.0", "Accept":"application/json"}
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
    url="https://api.github.com/search/commits?" + q
    try:
        data = request_json(url, token)
    except HTTPError as exc:
        # This query is public; retry anonymously if a scoped Actions token is rejected.
        if not token or exc.code not in {401,403,429}: raise
        data = request_json(url)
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
                if cache.get(name,{}).get("value") != value:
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


def draw_room(now, weather, commits, live, frame, user, demo=False):
    """Logical pixel-grid art frame. Text is separately drawn at native size."""
    mode=phase(now,weather)
    code=weather.get("code") if weather else None
    base=art.room_base(mode,code)
    return art.frame_art(base,mode,code,frame)


def render(out, now, weather, commits, live, user, demo=False):
    """Render and validate temporary assets before replacing the last good files."""
    from tempfile import TemporaryDirectory
    out.mkdir(parents=True,exist_ok=True)
    mode=phase(now,weather)
    code=weather.get("code") if weather else None
    base=art.room_base(mode,code)
    frames=[]
    palette=None
    still=None
    for i in range(FRAMES):
        full=art.frame_art(base,mode,code,i).resize((W*SCALE,H*SCALE),Image.Resampling.NEAREST)
        art.native_labels(full,now,weather,commits,live,user,WEATHER,demo)
        if palette is None:
            still=full.copy()
            palette=full.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
        frames.append(full.quantize(palette=palette,dither=Image.Dither.NONE))
    with TemporaryDirectory(prefix=".render-",dir=out) as tmp:
        tmp=Path(tmp)
        gif=tmp/"devroom.gif"
        png=tmp/"devroom.png"
        frames[0].save(gif,save_all=True,append_images=frames[1:],duration=DURATION,loop=0,disposal=1,optimize=True)
        still.save(png)
        verify_gif(gif)
        with Image.open(png) as check:
            if check.size != (W*SCALE,H*SCALE): raise ValueError("Invalid still dimensions")
            check.verify()
        # The deployed GIF only changes after the complete candidate is validated.
        png.replace(out/"devroom.png")
        gif.replace(out/"devroom.gif")


def verify_gif(path):
    """Fail rather than publish corrupt, non-looping, or incorrectly timed output."""
    with Image.open(path) as gif:
        if gif.format!="GIF" or gif.size!=(W*SCALE,H*SCALE) or gif.info.get("loop")!=0:
            raise ValueError("Invalid GIF dimensions, format or looping metadata")
        if gif.n_frames != FRAMES:
            raise ValueError(f"Expected {FRAMES} frames, got {gif.n_frames}")
        for i in range(gif.n_frames):
            gif.seek(i)
            if gif.info.get("duration") != DURATION: raise ValueError("Invalid frame duration")
            gif.load()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--user",default=os.getenv("GITHUB_USER","KareemCodez"))
    p.add_argument("--output",type=Path,default=ROOT/"assets")
    p.add_argument("--cache",type=Path,default=ROOT/"assets"/"cache.json")
    p.add_argument("--offline",action="store_true",help="Render without network; use cache if available.")
    p.add_argument("--demo",choices=["dawn","day","night","rain","dusk"],help="Use clearly labeled sample data for previews only.")
    a=p.parse_args()
    now=datetime.now(ZONE)
    if a.demo:
        hour={"dawn":6,"day":12,"night":22,"rain":15,"dusk":18}[a.demo]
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
