# -*- coding: utf-8 -*-
"""받은 out 폴더의 PNG를 사이트용 WebP로 바꾼다.
python3 import_images.py <out 폴더> <img 출력 폴더> [--refs <설정시트 보관 폴더>]
가로(1536×1024)는 가운데를 16:9로 잘라 1200×675(키가 cover로 시작하면 1600×900), 세로(1024×1536)는 600×900, 정사각은 900×900.
키가 ref_로 시작하는 설정 시트는 --refs 폴더에 PNG로 보관한다."""
import argparse, glob, os
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--refs", default="")
a = ap.parse_args(); os.makedirs(a.dst, exist_ok=True); n = 0
for f in sorted(glob.glob(os.path.join(a.src, "**", "*.png"), recursive=True)):
    key = os.path.basename(f)[:-4]; im = Image.open(f).convert("RGB"); w, h = im.size
    if key.startswith("ref_") and a.refs:
        os.makedirs(a.refs, exist_ok=True); im.thumbnail((1200, 1200)); im.save(os.path.join(a.refs, key + ".png"), optimize=True); continue
    if w > h:
        nh = int(w * 9 / 16); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im = im.resize((1600, 900) if key.startswith("cover") else (1200, 675), Image.LANCZOS)
    elif h > w:
        im = im.resize((600, 900), Image.LANCZOS)
    else:
        im = im.resize((900, 900), Image.LANCZOS)
    im.save(os.path.join(a.dst, key + ".webp"), quality=86, method=6); n += 1
print("webp", n, "→", a.dst)
