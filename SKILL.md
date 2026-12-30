---
name: image-shrink
description: 本地批量压缩/缩放图片，默认转 WebP；支持文件夹、目标KB、最大宽高、防覆盖、方向纠正和清除隐私元数据。壁纸或网站图片上站前使用，不上传服务器。
---

# image-shrink — 图片压缩

由 tvppscom 发布（免费在线工具箱 www.tvpps.com）。借鉴社区技能概念、自己重写，本地处理。需要 Pillow（`pip install Pillow`）。

```bash
# 单张或多张
python3 ~/workspace/custom-skills/image-shrink/scripts/imgshrink.py <图片...> [--max-width 1200] [--max-height 2048] [--quality 80] [--format webp|jpg|png]

# 整文件夹批量，输出到指定目录，每张尽量压到 300KB 内
python3 ~/workspace/custom-skills/image-shrink/scripts/imgshrink.py <文件夹> --recursive --out-dir <输出文件夹> --target-kb 300 --format webp --json
```

规则：
- 默认最大宽 1200、质量 80、转 WebP；`--max-height 0` 表示不限高。
- 默认不覆盖已有输出，自动加 `-1`、`-2`；只有明确加 `--overwrite` 才替换。
- 自动按 EXIF 方向摆正；默认清除 EXIF/定位等元数据，`--keep-metadata` 才保留。
- `--target-kb` 只对 JPG/WebP 调质量；最低质量仍超标会在报告中明说，不假装达标。PNG 不靠质量参数压体积。
- 动图只取第一帧并在报告中注明。单张失败不影响其余图片，`--json` 输出逐张前后大小、尺寸和质量。
