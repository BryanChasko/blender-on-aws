"""convert the xwd framebuffer files xvfb writes with -fbdir into png, then webp.
    python3 xwd2png.py <in.xwd> <out.png|out.webp>
needs pillow (python3-pillow on amazon linux 2023). handles the 24-bit truecolor layout xvfb uses:
32 bits a pixel, byte order from the header."""
import struct
import sys

from PIL import Image

data = open(sys.argv[1], "rb").read()
f = struct.unpack(">25I", data[:100])
header_size, width, height, byte_order, bpp, bpl, ncolors = f[0], f[4], f[5], f[7], f[11], f[12], f[19]
if bpp != 32:
    sys.exit(f"xwd2png: {bpp} bits a pixel is not handled, start xvfb with -screen 0 WxHx24")
start = header_size + ncolors * 12
raw = data[start : start + bpl * height]
mode = "BGRX" if byte_order == 0 else "XRGB"
img = Image.frombuffer("RGB", (width, height), raw, "raw", mode, bpl, 1)
out = sys.argv[2]
img.save(out, **({"quality": 82, "method": 6} if out.endswith(".webp") else {}))
print(f"XWD2PNG {width}x{height} -> {out}")
