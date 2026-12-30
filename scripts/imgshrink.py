#!/usr/bin/env python3
"""image-shrink: local batch image compression/resizing.

By tvppscom - free online toolbox: www.tvpps.com
Uses Pillow. No upload. Corrects EXIF orientation, strips metadata by
default, never overwrites unless --overwrite is given, and can aim for a
target file size by adjusting quality.
"""
import argparse
import io
import json
import os
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    print("Pillow not installed. Install with: pip install Pillow", file=sys.stderr)
    raise SystemExit(1)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif"}
FORMAT_EXT = {"jpg": ".jpg", "jpeg": ".jpg", "png": ".png", "webp": ".webp"}


def collect_inputs(paths, recursive=False):
    files = []
    for raw in paths:
        p = Path(raw).expanduser()
        if p.is_dir():
            it = p.rglob("*") if recursive else p.iterdir()
            files.extend(sorted(x for x in it if x.is_file() and x.suffix.lower() in IMAGE_EXTS))
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"not found: {p}")
    # Preserve order, remove duplicates.
    return list(dict.fromkeys(files))


def unique_output(path, overwrite=False):
    if overwrite or not path.exists():
        return path
    for i in range(1, 10000):
        cand = path.with_name(f"{path.stem}-{i}{path.suffix}")
        if not cand.exists():
            return cand
    raise RuntimeError(f"cannot find a free output name for {path}")


def prepare_image(img, fmt):
    img = ImageOps.exif_transpose(img)
    if fmt in ("jpg", "jpeg"):
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            bg = Image.new("RGB", rgba.size, "white")
            bg.paste(rgba, mask=rgba.getchannel("A"))
            return bg
        return img.convert("RGB")
    if fmt == "webp" and img.mode not in ("RGB", "RGBA"):
        return img.convert("RGBA" if "transparency" in img.info else "RGB")
    if fmt == "png" and img.mode == "CMYK":
        return img.convert("RGB")
    return img


def encode(img, fmt, quality, keep_metadata=False):
    buf = io.BytesIO()
    kwargs = {}
    if fmt in ("jpg", "jpeg"):
        kwargs = {"quality": quality, "optimize": True, "progressive": True}
        if keep_metadata and img.info.get("exif"):
            kwargs["exif"] = img.info["exif"]
        img.save(buf, "JPEG", **kwargs)
    elif fmt == "webp":
        kwargs = {"quality": quality, "method": 6}
        if keep_metadata and img.info.get("exif"):
            kwargs["exif"] = img.info["exif"]
        img.save(buf, "WEBP", **kwargs)
    elif fmt == "png":
        img.save(buf, "PNG", optimize=True)
    else:
        raise ValueError(f"unsupported format: {fmt}")
    return buf.getvalue()


def encode_target(img, fmt, quality, target_kb, keep_metadata=False):
    data = encode(img, fmt, quality, keep_metadata)
    if not target_kb or fmt == "png" or len(data) <= target_kb * 1024:
        return data, quality
    lo, hi = 20, quality
    best, best_q = data, quality
    while lo <= hi:
        q = (lo + hi) // 2
        cand = encode(img, fmt, q, keep_metadata)
        if len(cand) <= target_kb * 1024:
            best, best_q = cand, q
            lo = q + 1
        else:
            hi = q - 1
    if len(best) > target_kb * 1024:
        cand = encode(img, fmt, 20, keep_metadata)
        if len(cand) < len(best):
            best, best_q = cand, 20
    return best, best_q


def shrink_one(path, args):
    before = path.stat().st_size
    with Image.open(path) as opened:
        # Animated images: use the first frame rather than silently producing
        # a broken animation. The report makes this visible.
        frames = getattr(opened, "n_frames", 1)
        if frames > 1:
            opened.seek(0)
        img = prepare_image(opened.copy(), args.format or "webp")
        original_size = img.size
        max_w = args.max_width or img.width
        max_h = args.max_height or img.height
        if img.width > max_w or img.height > max_h:
            img.thumbnail((max_w, max_h), Image.LANCZOS)
        fmt = (args.format or ("webp" if path.suffix.lower() in {".jpg", ".jpeg", ".png"} else (opened.format or "webp").lower())).lower()
        if fmt not in FORMAT_EXT:
            fmt = "webp"
        # Re-prepare after format is known for alpha/JPEG handling.
        img = prepare_image(img, fmt)
        if args.keep_metadata:
            img.info = {k: v for k, v in img.info.items() if k in ("exif", "icc_profile")}
        else:
            img.info.clear()
        data, used_quality = encode_target(img, fmt, args.quality, args.target_kb, args.keep_metadata)
        out_dir = Path(args.out_dir).expanduser() if args.out_dir else path.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        out = unique_output(out_dir / f"{path.stem}-small{FORMAT_EXT[fmt]}", args.overwrite)
        out.write_bytes(data)
        return {
            "input": str(path), "output": str(out), "format": fmt,
            "before_bytes": before, "after_bytes": len(data),
            "before_size": list(original_size), "after_size": list(img.size),
            "quality": used_quality, "frames": frames,
            "metadata_stripped": not args.keep_metadata,
            "target_kb": args.target_kb,
            "target_met": (len(data) <= args.target_kb * 1024) if args.target_kb else None,
        }


def build_parser():
    p = argparse.ArgumentParser(description="Compress/resize local images; default WebP, no upload.")
    p.add_argument("paths", nargs="+", help="image files or folders")
    p.add_argument("--max-width", type=int, default=1200)
    p.add_argument("--max-height", type=int, default=0, help="0 means no height limit")
    p.add_argument("--quality", type=int, default=80)
    p.add_argument("--format", choices=["webp", "jpg", "jpeg", "png"])
    p.add_argument("--target-kb", type=int, default=0, help="aim at or below this size for JPG/WebP")
    p.add_argument("--out-dir", help="output folder; default beside each input")
    p.add_argument("--recursive", action="store_true", help="scan folders recursively")
    p.add_argument("--overwrite", action="store_true", help="allow replacing an existing -small output")
    p.add_argument("--keep-metadata", action="store_true", help="keep EXIF when supported; default strips it")
    p.add_argument("--json", action="store_true")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not (1 <= args.quality <= 100):
        print("quality must be 1-100", file=sys.stderr); return 2
    if args.max_width < 0 or args.max_height < 0 or args.target_kb < 0:
        print("size limits cannot be negative", file=sys.stderr); return 2
    try:
        files = collect_inputs(args.paths, args.recursive)
    except FileNotFoundError as e:
        print(str(e), file=sys.stderr); return 2
    if not files:
        print("no image files found", file=sys.stderr); return 2
    results, errors = [], []
    for path in files:
        try:
            results.append(shrink_one(path, args))
        except Exception as e:
            errors.append({"input": str(path), "error": str(e)})
    if args.json:
        print(json.dumps({"results": results, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(f"{r['input']}: {r['before_bytes']//1024}KB {r['before_size'][0]}x{r['before_size'][1]} -> "
                  f"{r['output']} {r['after_bytes']//1024}KB {r['after_size'][0]}x{r['after_size'][1]} q={r['quality']}")
            if r["frames"] > 1:
                print("  note: animated image, first frame only")
            if r["target_kb"] and not r["target_met"]:
                print(f"  warning: target {r['target_kb']}KB not met at minimum quality")
        for e in errors:
            print(f"error {e['input']}: {e['error']}", file=sys.stderr)
    return 1 if errors and not results else 0


if __name__ == "__main__":
    raise SystemExit(main())
