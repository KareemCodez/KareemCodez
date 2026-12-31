import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate as g

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=g.ZONE)
WEATHER={"temp":21, "code":0, "day":True, "sunrise":"2026-12-31T06:45", "sunset":"2026-12-31T17:05"}
LIVE={"weather":True,"commits":True}


class DevRoomTests(unittest.TestCase):
    def test_cairo_phases(self):
        for hour, minute, expected in [(6,30,"dawn"),(12,0,"day"),(17,0,"dusk"),(23,0,"night")]:
            self.assertEqual(g.phase(NOW.replace(hour=hour,minute=minute),WEATHER),expected)

    def test_weather_payload(self):
        payload={"current":{"temperature_2m":19.5,"weather_code":61,"is_day":1,"time":"2026-12-31T12:00"},
                 "daily":{"sunrise":["2026-12-31T06:45"],"sunset":["2026-12-31T17:05"]}}
        with patch.object(g,"request_json",return_value=payload) as request:
            self.assertEqual(g.get_weather()["code"],61)
            self.assertIn("Africa%2FCairo",request.call_args.args[0])

    def test_commit_filter(self):
        def item(sha, msg, private=False):
            return {"sha":sha,"repository":{"private":private,"full_name":"KareemCodez/Ascend"},
                    "commit":{"message":msg,"committer":{"date":"2026-12-31T10:00:00Z"}}}
        payload={"items":[item("a","chore(devroom): refresh room"),item("b","Secret",True),
                          item("c","feat: useful\nbody"),item("c","Duplicate"),item("d","fix: test")]}
        with patch.object(g,"request_json",return_value=payload) as request:
            self.assertEqual([c["message"] for c in g.get_commits("KareemCodez","test")],["feat: useful","fix: test"])
            self.assertIn("is%3Apublic",request.call_args.args[0])

    def test_incomplete_search_is_failure(self):
        with patch.object(g,"request_json",return_value={"incomplete_results":True}):
            with self.assertRaises(ValueError):g.get_commits("KareemCodez")

    def test_offline_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"cache.json"
            self.assertEqual(g.collect("KareemCodez",None,path,True),(None,None,{"weather":False,"commits":False}))
            self.assertFalse(path.exists())

    def test_failed_fetch_preserves_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"cache.json"
            with patch.object(g,"get_weather",return_value=WEATHER),patch.object(g,"get_commits",return_value=[]):
                self.assertEqual(g.collect("KareemCodez",None,path),(WEATHER,[],LIVE))
            old=json.loads(path.read_text())
            with patch.object(g,"get_weather",side_effect=OSError),patch.object(g,"get_commits",side_effect=OSError):
                result=g.collect("KareemCodez",None,path)
            self.assertEqual(result,(WEATHER,[],{"weather":False,"commits":False}))
            self.assertEqual(json.loads(path.read_text()),old)

    def test_weather_and_time_change_window(self):
        def glass(now,weather,frame=0):
            return g.draw_room(now,weather,[],LIVE,frame,"KareemCodez").crop((34,42,198,146))
        self.assertIsNotNone(ImageChops.difference(glass(NOW,WEATHER),glass(NOW.replace(hour=22),WEATHER)).getbbox())
        self.assertIsNotNone(ImageChops.difference(glass(NOW,WEATHER),glass(NOW,{**WEATHER,"code":61})).getbbox())

    def test_kittens_animate(self):
        a=g.draw_room(NOW,WEATHER,[],LIVE,0,"KareemCodez")
        b=g.draw_room(NOW,WEATHER,[],LIVE,9,"KareemCodez")
        for area in [(100,228,240,269),(325,170,406,201)]:
            self.assertIsNotNone(ImageChops.difference(a.crop(area),b.crop(area)).getbbox())

    def test_render_valid_gif(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            g.render(out,NOW,WEATHER,[],LIVE,"KareemCodez")
            with Image.open(out/"devroom.gif") as gif:
                self.assertEqual(gif.n_frames,g.FRAMES)
                self.assertEqual(gif.size,(960,560))
                self.assertEqual(gif.info["loop"],0)
                for idx in range(gif.n_frames):
                    gif.seek(idx); gif.load()
            with Image.open(out/"devroom.png") as png:
                self.assertEqual(png.size,(960,560)); png.verify()


if __name__ == "__main__": unittest.main()
