"""
Stage 1: Find which Magellan orbits cover Maat Mons (0.5°N, 194.5°E)

WHY THIS SCRIPT EXISTS:
The Magellan spacecraft imaged Venus in strips — each orbit covered a long
narrow swath from near the north pole to near the south pole. Each strip
covered a slightly different longitude band. We need to find which specific
orbits imaged the Maat Mons volcano area in BOTH the C1 (left-look) and
C2 (right-look) passes so we can compare them for surface changes.

HOW IT WORKS:
1. Read our inventory CSV to get all orbit numbers
2. For each orbit, download its tiny XML label file (~10KB each)
3. Extract the longitude and latitude coverage from the label
4. Check if that coverage includes our target location
5. Note whether it's a Left-look (C1) or Right-look (C2) pass
6. Save results to a file we can use in later stages
"""

import re
import csv
import time
import urllib.request
from pathlib import Path

# ── Target: Maat Mons ────────────────────────────────────────────────────────
TARGET_LAT = 0.5    # degrees North
TARGET_LON = 194.5  # degrees East
TOLERANCE  = 5.0    # degrees — how close the orbit swath must come to our target

BASE_URL = "https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data"
INVENTORY = Path("data/collection_data_inventory.csv")
OUTPUT    = Path("data/orbits_covering_maat_mons.csv")

# ── Step 1: Parse inventory to get unique orbit numbers ──────────────────────
print("Step 1: Reading inventory to find all orbit numbers...")

orbit_versions = {}  # orbit_number -> version string (e.g. "v2")

with open(INVENTORY) as f:
    for line in f:
        # Lines look like: P,urn:nasa:pds:magellan_fbidr:data:fbidr_0614_v2_eq::1.0
        match = re.search(r'fbidr_(\d{4})_(v\d)_eq', line)
        if match:
            orbit_num = int(match.group(1))
            version   = match.group(2)
            orbit_versions[orbit_num] = version

print(f"  Found {len(orbit_versions)} unique orbits in inventory")
print(f"  Orbit range: {min(orbit_versions)} to {max(orbit_versions)}")

# ── Step 2: Check each orbit's XML label for coverage ───────────────────────
print(f"\nStep 2: Checking XML labels for coverage of {TARGET_LAT}°N, {TARGET_LON}°E...")
print("  (This downloads ~10KB per orbit — please be patient)\n")

results = []
checked = 0
errors  = 0

for orbit_num in sorted(orbit_versions.keys()):
    version = orbit_versions[orbit_num]
    folder_start = (orbit_num // 100) * 100
    folder_end   = folder_start + 99
    folder  = f"orbits_{folder_start:04d}_to_{folder_end:04d}"
    subdir  = f"fbidr_{orbit_num:04d}_{version}"
    xml_url = f"{BASE_URL}/{folder}/{subdir}/fbidr_{orbit_num:04d}_{version}_eq.xml"

    try:
        with urllib.request.urlopen(xml_url, timeout=10) as resp:
            xml = resp.read().decode('utf-8', errors='ignore')

        # Extract values from XML
        def extract(tag, text):
            m = re.search(rf'<{tag}[^>]*>(.*?)</{tag}>', text)
            return float(m.group(1)) if m else None

        start_lat = extract('geom:start_latitude', xml)
        stop_lat  = extract('geom:stop_latitude',  xml)
        start_lon = extract('geom:start_longitude', xml)
        stop_lon  = extract('geom:stop_longitude',  xml)
        look_m    = re.search(r'<mgn:radar_look_direction>(\w+)', xml)
        look      = look_m.group(1) if look_m else 'Unknown'

        if None in (start_lat, stop_lat, start_lon, stop_lon):
            errors += 1
            continue

        # Normalize: start/stop may be in either order
        lat_min = min(start_lat, stop_lat)
        lat_max = max(start_lat, stop_lat)
        lon_min = min(start_lon, stop_lon)
        lon_max = max(start_lon, stop_lon)

        # Check if target falls within this orbit's swath (with tolerance)
        lat_ok = (lat_min - TOLERANCE) <= TARGET_LAT <= (lat_max + TOLERANCE)
        lon_ok = (lon_min - TOLERANCE) <= TARGET_LON <= (lon_max + TOLERANCE)

        checked += 1
        if checked % 100 == 0:
            print(f"  Checked {checked} orbits, found {len(results)} matches so far...")

        if lat_ok and lon_ok:
            results.append({
                'orbit':     orbit_num,
                'version':   version,
                'look':      look,
                'lat_min':   round(lat_min, 2),
                'lat_max':   round(lat_max, 2),
                'lon_min':   round(lon_min, 2),
                'lon_max':   round(lon_max, 2),
            })
            print(f"  ✓ MATCH — Orbit {orbit_num} ({look} look): "
                  f"lon {lon_min:.1f}–{lon_max:.1f}°E")

        time.sleep(0.05)  # be polite to the server

    except Exception as e:
        errors += 1
        continue

# ── Step 3: Save results ─────────────────────────────────────────────────────
print(f"\nStep 3: Saving results...")
print(f"  Checked: {checked} orbits")
print(f"  Errors/missing: {errors}")
print(f"  Matches found: {len(results)}")

if results:
    with open(OUTPUT, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    left  = [r for r in results if r['look'] == 'Left']
    right = [r for r in results if r['look'] == 'Right']

    print(f"\n{'='*50}")
    print(f"ORBITS COVERING MAAT MONS ({TARGET_LAT}°N, {TARGET_LON}°E):")
    print(f"  Left-look (C1) passes:  {len(left)}")
    print(f"  Right-look (C2) passes: {len(right)}")
    print(f"\nLeft-look orbits:  {[r['orbit'] for r in left]}")
    print(f"Right-look orbits: {[r['orbit'] for r in right]}")
    print(f"\nResults saved to: {OUTPUT}")
    print(f"\nNEXT STEP: Download the image files for one Left + one Right orbit")
else:
    print("\nNo matches found — try increasing TOLERANCE or check target coordinates")
