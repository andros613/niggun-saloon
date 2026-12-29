#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Render PNG page images of each niggun's sheet-music PDF for the website.

Browsers show PDFs in an <iframe> unreliably (phones often show nothing or only page 1), so the niggun
page shows these images instead, with Download / Open buttons for the real PDF (same approach as
chitas-checklist).

Output: web/public/assets/<dir>/previews/<pdf stem>-p<N>.png, one per page. Only (re)renders when a
preview is missing or older than its PDF, unless --force. Stale pages (the PDF got shorter) are removed.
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

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
PUBLIC = ROOT / "web" / "public"
WIDTH_PX = 1200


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
