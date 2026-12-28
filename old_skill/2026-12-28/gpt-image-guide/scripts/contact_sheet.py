# -*- coding: utf-8 -*-
"""받은 그림을 이름표와 함께 한 장에 모아 눈으로 검수한다. python3 contact_sheet.py <out 폴더> <출력.jpg> [접두어 ...]"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
src, out, pre = sys.argv[1], sys.argv[2], tuple(sys.argv[3:]) or ("",)
fs = sorted(f for f in glob.glob(os.path.join(src, "**", "*.png"), recursive=True) if os.path.basename(f).startswith(pre))
try: F = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 22)
except Exception: F = ImageFont.load_default()
cols, w = 3, 520; ims = []
for f in fs:
    im = Image.open(f).convert("RGB"); im.thumbnail((w, w)); ims.append((os.path.basename(f), im))
if not ims: sys.exit("그림 없음")
H = max(i.height for _, i in ims) + 30; rows = (len(ims) + cols - 1) // cols
o = Image.new("RGB", (cols * w, rows * H), "white"); d = ImageDraw.Draw(o)
for k, (n, im) in enumerate(ims):
    x, y = (k % cols) * w, (k // cols) * H; o.paste(im, (x, y + 30)); d.text((x + 5, y + 2), n, font=F, fill="red")
o.save(out); print(len(ims), "→", out)
