"""Rebuild share/venus_research_<yyyy-mm>.zip from files tracked in git (so nothing private or untracked gets in).
Run: python3 tools/build_share.py"""
import subprocess, zipfile, os, re, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
name = "venus_research_2026-11"
SKIP_NOTES = {"notes/next_session_prompt.md", "notes/volcano update.md"}   # working notes, not for sharing
def dest(f):
    base = os.path.basename(f)
    if base.startswith("stage") or f in SKIP_NOTES: return None             # early exploratory scripts and figures
    if f == "README.md": return f
    if f.startswith(("notes/", "writeups/")): return f
    if f.startswith("output/"):
        kind = "figures" if f.endswith(".png") else "tables" if f.endswith(".csv") else None
        if not kind: return None
        rest = f[len("output/"):]
        return f"{kind}/{rest}" if "/" in rest else f"{kind}/overview/{rest}"
    if f.endswith((".py", ".toml")) or f == "requirements.txt": return "code/" + f
    return None
out = os.path.join(ROOT, "share", name + ".zip"); os.makedirs(os.path.dirname(out), exist_ok=True)
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        d = dest(f)
        if d and os.path.exists(os.path.join(ROOT, f)): z.write(os.path.join(ROOT, f), f"{name}/{d}"); n += 1
print(f"wrote {out}: {n} files, {os.path.getsize(out)/1e6:.1f} MB, built {datetime.date.today()}")
