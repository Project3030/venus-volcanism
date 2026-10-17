"""
Screener Step 2a — Download Herrick's stereo-derived DEM (dem-combined.tif per swath).

WHY: Slope screening needs real stereo topography (1-2 km resolution), not the
~10 km altimeter data. Herrick et al. (2012) published it as 17 swaths in a public
Google Drive folder. We only need dem-combined.tif (+ its .aux georeferencing file)
from each swath: ~110 MB each, ~1.9 GB total.

Cite if used: Herrick, Stahlke & Sharpton (2012), EOS 93(12), 125-126.

Run: python3 screener2a_download_dem.py   (re-runnable; skips finished files)
"""
import html
import os
import re
import urllib.request

ROOT_FOLDER = "1qfIHX6bdaNtkcS2neXmYoyY2PWp-cw7H"   # "stereoswaths"
WANT = ("dem-combined.tif", "dem-combined.aux")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "herrick_dem")

LIST_URL = "https://drive.google.com/embeddedfolderview?id={}"
FILE_URL = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"


def list_folder(folder_id):
    """Return {name: (kind, id)} for a public Drive folder."""
    page = urllib.request.urlopen(LIST_URL.format(folder_id)).read().decode()
    entries = {}
    for block in re.findall(r'<div class="flip-entry".*?flip-entry-title">[^<]+<', page, re.S):
        name = html.unescape(re.search(r'flip-entry-title">([^<]+)<', block).group(1))
        m = re.search(r'/(folders|file/d)/([\w-]+)', block)
        if m:
            entries[name] = ("folder" if m.group(1) == "folders" else "file", m.group(2))
    return entries


def download(file_id, path):
    tmp = path + ".part"
    with urllib.request.urlopen(FILE_URL.format(file_id)) as r:
        expected = int(r.headers.get("Content-Length", 0))
        with open(tmp, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    if expected and os.path.getsize(tmp) != expected:
        raise IOError(f"{path}: got {os.path.getsize(tmp)} of {expected} bytes")
    os.replace(tmp, path)


def main():
    swaths = {n: i for n, (k, i) in list_folder(ROOT_FOLDER).items()
              if k == "folder" and (n.startswith("swath") or n.startswith("maxwell"))}
    print(f"Found {len(swaths)} swaths")
    for name in sorted(swaths):
        files = list_folder(swaths[name])
        os.makedirs(os.path.join(OUT, name), exist_ok=True)
        for want in WANT:
            path = os.path.join(OUT, name, want)
            if os.path.exists(path):
                print(f"  {name}/{want}: already have it")
                continue
            if want not in files:
                print(f"  {name}/{want}: NOT FOUND in Drive folder")
                continue
            download(files[want][1], path)
            print(f"  {name}/{want}: {os.path.getsize(path) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
