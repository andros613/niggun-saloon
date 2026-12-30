#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Render PNG page images of each niggun's sheet-music PDF for the website.

Browsers show PDFs in an <iframe> unreliably (phones often show nothing or only page 1), so the niggun
page shows these images instead, with Download / Open buttons for the real PDF (same approach as
chitas-checklist).

Output: web/public/assets/<dir>/previews/<pdf stem>-p<N>.png, one per page, plus <pdf stem>-incipit.png:
the opening bars of the first staff, shown on the home page cards. Only (re)renders when a preview is
missing or older than its PDF, unless --force. Stale pages (the PDF got shorter) are removed.
Needs poppler (brew install poppler).
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
PUBLIC = ROOT / "web" / "public"
WIDTH_PX = 1200
INCIPIT_WIDTH = 0.62  # fraction of the page width kept from the staff's left edge (about 2 bars)


def find_first_staff(gray: np.ndarray) -> tuple[int, int, int]:
    """(top line y, bottom line y, left x) of the first five-line staff in a page image."""
    ink = gray < 128
    rows = np.where(ink.mean(1) > 0.5)[0]
    lines: list[list[int]] = []
    for r in rows:
        if lines and r - lines[-1][-1] <= 1:
            lines[-1].append(r)
        else:
            lines.append([int(r)])
    centers = [int(np.mean(line)) for line in lines]
    for i in range(len(centers) - 4):
        gaps = np.diff(centers[i:i + 5])
        if gaps.min() > 4 and gaps.max() - gaps.min() <= 2 and gaps.mean() < 30:
            top, bot = centers[i], centers[i + 4]
            cols = np.where(ink[top:bot + 1].mean(0) > 0.6)[0]
            return top, bot, int(cols.min())
    raise ValueError("no five-line staff found")


def render_incipit(page1: Path, out: Path) -> None:
    """Crop the opening of the first staff (with the notes above and the lyric line below)."""
    img = Image.open(page1).convert("L")
    gray = np.asarray(img)
    try:
        top, bot, left = find_first_staff(gray)
    except ValueError as e:
        raise ValueError(f"{page1}: {e}") from e
    h = bot - top
    x0 = max(0, left - 10)
    x1 = min(img.width, x0 + int(INCIPIT_WIDTH * img.width))
    blank = ~(gray[:, x0:x1] < 160).any(1)  # rows with no ink across the crop
    # Split the rows around the staff into bands of ink separated by white gaps (>= 2 rows). Keep bands that
    # start close to the staff: tempo and rehearsal marks above, low notes, slurs and the lyric line below.
    # Title-block text above and the next staff below start farther away and are dropped.
    lo, hi = max(0, top - int(1.7 * h)), min(img.height, bot + int(2.0 * h))
    bands, start, gap = [], None, 0
    for y in range(lo, hi):
        if not blank[y]:
            if start is None:
                start = y
            gap, end = 0, y
        elif start is not None:
            gap += 1
            if gap >= 2:
                bands.append((start, end))
                start = None
    if start is not None:
        bands.append((start, end))
    near = top - int(1.1 * h)
    staff_rows = (gray[:, x0:x1] < 128).mean(1) > 0.5

    def is_next_staff(s0: int, e0: int) -> bool:
        return s0 > bot and bool(staff_rows[s0:e0 + 1].any())  # lyrics never contain staff lines

    keep = [(max(s0, near), e0) for s0, e0 in bands
            if s0 <= top <= e0 or (near <= s0 <= bot + int(1.3 * h) and not is_next_staff(s0, e0))]
    y0 = max(0, min(s0 for s0, _ in keep) - 4)
    y1 = min(img.height, max(e0 for _, e0 in keep) + 5, bot + int(1.9 * h))
    box = (x0, y0, x1, y1)
    crop = np.asarray(img.crop(box)).copy()
    # Above the staff only the tempo mark (at the left) belongs to the opening; header text (e.g. the
    # "Arranged by" line) and rehearsal letters can sit there too. Remove each ink shape that lies wholly
    # above the staff, reaches into the header zone and starts right of the tempo mark.
    staff_top, header_y, tempo_x = top - y0, top - int(0.45 * h) - y0, int(0.2 * crop.shape[1])
    labels, _ = ndimage.label(crop < 160)
    for i, sl in enumerate(ndimage.find_objects(labels), start=1):
        ys, xs = sl
        if ys.stop <= staff_top and ys.start < header_y and xs.start >= tempo_x:
            erase = np.zeros(crop.shape, bool)
            erase[sl] = labels[sl] == i
            crop[ndimage.binary_dilation(erase, iterations=2)] = 255  # include the anti-aliased edge
    Image.fromarray(crop).save(out, optimize=True)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Render website page images for each niggun's sheet-music PDF")
    p.add_argument("--force", action="store_true", help="Re-render every preview")
    return p.parse_args()


def page_count(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], check=True, capture_output=True, text=True).stdout
    m = re.search(r"^Pages:\s+(\d+)", out, re.MULTILINE)
    if not m:
        raise ValueError(f"pdfinfo reported no page count for {pdf}")
    return int(m.group(1))


def render_previews(pdf: Path, force: bool = False) -> list[Path]:
    """Render every page of `pdf` to <pdf dir>/previews/<stem>-p<N>.png. Returns the pages rendered."""
    for tool in ("pdftoppm", "pdfinfo"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} not found: install poppler (brew install poppler)")
    if not pdf.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf}")
    out_dir = pdf.parent / "previews"
    n = page_count(pdf)
    wanted = {out_dir / f"{pdf.stem}-p{i}.png" for i in range(1, n + 1)}
    for stale in out_dir.glob(f"{pdf.stem}-p*.png"):
        if stale not in wanted:
            stale.unlink()
            logger.info(f"Removed stale {stale.relative_to(ROOT) if stale.is_relative_to(ROOT) else stale}")
    rendered = []
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(1, n + 1):
        out = out_dir / f"{pdf.stem}-p{i}.png"
        if out.exists() and not force and out.stat().st_mtime >= pdf.stat().st_mtime:
            continue
        subprocess.run(
            ["pdftoppm", "-png", "-gray", "-scale-to-x", str(WIDTH_PX), "-scale-to-y", "-1",
             "-singlefile", "-f", str(i), "-l", str(i), str(pdf), str(out.with_suffix(""))],
            check=True,
        )
        rendered.append(out)
    incipit = out_dir / f"{pdf.stem}-incipit.png"
    page1 = out_dir / f"{pdf.stem}-p1.png"
    if page1 in rendered or force or not incipit.exists():
        render_incipit(page1, incipit)
    return rendered


def main() -> None:
    t0 = time.time()
    args = parse_args()
    nigguns = json.loads(CATALOG.read_text())["nigguns"]
    with_pdf = [n for n in nigguns if (n.get("asset_urls") or {}).get("pdf")]
    if not with_pdf:
        raise ValueError(f"No niggun in {CATALOG} has a PDF")
    total = 0
    for n in with_pdf:
        rendered = render_previews(PUBLIC / n["asset_urls"]["pdf"], args.force)
        total += len(rendered)
        if rendered:
            logger.info(f"{n['dir']}: rendered {len(rendered)} page(s)")
    logger.info(f"{len(with_pdf)}/{len(nigguns)} niggunim have a PDF; rendered {total} page image(s)")
    elapsed = time.time() - t0
    logger.info(f"Completed in {int(elapsed // 60)}m {elapsed % 60:.1f}s")


if __name__ == "__main__":
    main()
