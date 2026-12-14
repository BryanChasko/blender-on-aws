"""alpha-over every rgba frame in a folder onto one static background plate, in place, on the instance.
    python3 composite.py <plate.png> <frames-dir>
needs pillow (python3-pillow on amazon linux 2023)."""
import glob
import sys

from PIL import Image

plate = Image.open(sys.argv[1]).convert("RGBA")
frames = sorted(glob.glob(f"{sys.argv[2]}/*.png"))
for f in frames:
    im = Image.open(f).convert("RGBA")
    out = plate.copy()
    out.alpha_composite(im)
    out.convert("RGB").save(f)
print(f"COMPOSITE {len(frames)} frames over {sys.argv[1]}")
