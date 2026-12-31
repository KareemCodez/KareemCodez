# Upgrade the existing KareemCodez profile to V2

The public raw files on the existing main branch were compared with the V1
delivered source. README.md, SETUP.md, scripts/generate.py,
tests/test_generate.py and requirements.txt matched byte-for-byte.
The workflow and .gitignore returned 404; ensure both hidden files are
installed in the repository. The full repository tree and authenticated push
were not available here, so verify your working tree before copying.

1. In your existing local clone of github.com/KareemCodez/KareemCodez, check
   git status and pull the latest main branch without overwriting local edits.
2. Extract this archive, then copy the contents of DevRoom-V2 to the repository
   root, including .github and .gitignore. If any file changed since this
   inspection, merge the relevant changes rather than overwrite them.
   Existing unrelated profile files should remain untouched.
3. Run the tests and regenerate the assets:
   ```bash
   python -m pip install -r requirements.txt
   python -m unittest discover -s tests -v
   python scripts/generate.py
   ```
4. Review the GIF and git diff. The following commands stage only DevRoom
   files and make one implementation commit and one push:
   ```bash
   git add README.md SETUP.md UPGRADE.md requirements.txt .gitignore scripts/art.py scripts/generate.py tests/test_generate.py assets/devroom.gif assets/devroom.png assets/cache.json .github/workflows/devroom.yml
   git commit -m "feat: upgrade DevRoom to continuous high-resolution animation"
   git push origin main
   ```
5. Enable repository Actions if needed and run Refresh DevRoom. Subsequent
   scheduled automation commits are normal; generated refresh commits are
   filtered from the live board. The embedded GIF loops without JavaScript.
   Viewer settings or GitHub's image caching may still affect display or
   how soon new weather/commits appear.

The included image uses actual successful public API data, not demo data.
Run --demo day, --demo night, --demo rain, --demo dawn or --demo dusk with an
output directory outside assets to preview other types of weather.
