"""mechanical gate: mean brightness plus non-background pixel share."""
import sys

from PIL import Image

THRESH = 12


def stats(path):
    im = Image.open(path).convert("RGB")
    px = list(im.getdata())
    n = len(px)
    mean = sum(r + g + b for r, g, b in px) / (3 * n) / 255
    lum = [(r + g + b) / 3 for r, g, b in px]
    share = sum(1 for v in lum if v > THRESH) / n
    return im.size, round(mean, 4), round(share, 4)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        size, mean, share = stats(path)
        print(f"{path} size={size} mean={mean} share={share}")
