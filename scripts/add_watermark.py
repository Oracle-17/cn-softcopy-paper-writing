#!/usr/bin/env python3
"""给 PDF 叠加斜向文字水印（水印在文字下层）。

依赖：reportlab（生成水印层）、pypdf（合并）、中文字体用 reportlab 内置 CID 字体。

用法：
  python add_watermark.py --pdf a.pdf [b.pdf ...] --text "示例系统 V1.0" \
      [--angle 35] [--size 46] [--alpha 0.26] [--gray 0.45] \
      [--suffix _水印版] [--skip-pages 1] [--no-tile]

说明：
- 默认平铺（每页多行），--no-tile 时只画居中一条
- --skip-pages 支持 "1" 或 "1,2,3"（页码从 1 开始），用于跳过封面
- 加密 / 损坏的 PDF 会跳过并记入失败汇总
退出码：0 全部成功；1 存在失败文件。
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from pypdf import PdfWriter, PdfReader
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

FONT_NAME = "STSong-Light"
pdfmetrics.registerFont(UnicodeCIDFont(FONT_NAME))


def make_wm(size, text, angle, font_size, alpha, gray, tile=True):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=size)
    c.setFont(FONT_NAME, font_size)
    c.setFillColorRGB(gray, gray, gray, alpha=alpha)
    w, h = size
    c.translate(w / 2, h / 2)
    c.rotate(angle)
    if tile:
        rows = 6
        step = h / rows
        for i in range(rows):
            y = -h / 2 + step * (i + 0.5)
            x = w * 0.18 if i % 2 else -w * 0.18
            c.drawCentredString(x, y, text)
    else:
        c.drawCentredString(0, 0, text)
    c.save()
    buf.seek(0)
    return buf


def stamp(src: Path, out: Path, text, angle, font_size, alpha, gray,
          skip=(), tile=True) -> int:
    writer = PdfWriter(clone_from=str(src))
    done = 0
    for idx, page in enumerate(writer.pages, 1):
        if idx in skip:
            continue
        box = page.mediabox
        wm_stream = make_wm((float(box.width), float(box.height)),
                            text, angle, font_size, alpha, gray, tile)
        wm = PdfReader(wm_stream).pages[0]
        page.merge_page(wm, over=False)
        done += 1
    with open(out, "wb") as fh:
        writer.write(fh)
    return done


def parse_skip(raw: str) -> set:
    out = set()
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="给 PDF 加斜向文字水印（文字下层）")
    ap.add_argument("--pdf", nargs="+", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--angle", type=float, default=35)
    ap.add_argument("--size", type=float, default=46)
    ap.add_argument("--alpha", type=float, default=0.26)
    ap.add_argument("--gray", type=float, default=0.45)
    ap.add_argument("--suffix", default="_水印版")
    ap.add_argument("--skip-pages", default="", help="跳过的页码，如 1 或 1,2 或 1-2")
    ap.add_argument("--no-tile", action="store_true", help="不平铺，只画居中一条")
    a = ap.parse_args()

    skip = parse_skip(a.skip_pages)
    failures = []
    for p in a.pdf:
        src = Path(p)
        if not src.is_file():
            failures.append((p, "文件不存在"))
            print(f"跳过 {p}：文件不存在", file=sys.stderr)
            continue
        out = src.with_name(src.stem + a.suffix + ".pdf")
        try:
            n = stamp(src, out, a.text, a.angle, a.size, a.alpha, a.gray,
                      skip=skip, tile=not a.no_tile)
            total = len(PdfReader(str(src)).pages)
            print(f"{out.name}  水印 {n}/{total} 页（跳过 {total - n} 页）")
        except Exception as exc:
            failures.append((p, str(exc)))
            print(f"跳过 {p}：{exc}", file=sys.stderr)

    if failures:
        print(f"失败 {len(failures)} 个", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
