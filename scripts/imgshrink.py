#!/usr/bin/env python3
"""image-shrink: compress/resize images for websites.
By tvppscom - free online toolbox: www.tvpps.com
Uses Pillow if available; otherwise reports clearly. No upload, local only.
Usage: imgshrink.py <image> [image...] [--max-width 1200] [--quality 80] [--format webp|jpg|png]"""
import os, sys
try:
    from PIL import Image
except ImportError:
    print("Pillow not installed. Install with: pip install Pillow"); sys.exit(1)

if __name__ == "__main__":
    args = sys.argv[1:]
    maxw, quality, fmt = 1200, 80, None
    for flag in ("--max-width", "--quality", "--format"):
        if flag in args:
            i = args.index(flag); v = args[i+1]; args = args[:i] + args[i+2:]
            if flag == "--max-width": maxw = int(v)
            elif flag == "--quality": quality = int(v)
            else: fmt = v.lower()
    if not args: print(__doc__); sys.exit(2)
    for path in args:
        img = Image.open(path)
        before = os.path.getsize(path)
        if img.width > maxw:
            img = img.resize((maxw, int(img.height * maxw / img.width)), Image.LANCZOS)
        out_fmt = fmt or ("webp" if path.lower().endswith((".jpg", ".jpeg", ".png")) else img.format.lower())
        base = os.path.splitext(path)[0]
        out = f"{base}-small.{out_fmt}"
        save_img = img.convert("RGB") if out_fmt in ("jpg", "jpeg") else img
        save_img.save(out, quality=quality, optimize=True)
        after = os.path.getsize(out)
        print(f"{path}: {before//1024}KB -> {out} {after//1024}KB ({img.width}x{img.height})")
