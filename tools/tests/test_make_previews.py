"""Tests for tools/make_previews.py. Run: uv run --with pytest --with pyluach --with pydantic --with numpy --with pillow --with scipy pytest tools/tests"""

import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import make_previews as mp

pytestmark = pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="poppler not installed")
REPO = Path(__file__).resolve().parents[2]


def _multi_page_pdf() -> Path:
    for pdf in sorted((REPO / "data").glob("niggun-*/*.pdf")):
        if mp.page_count(pdf) >= 2:
            return pdf
    pytest.skip("no multi-page PDF in data/")


def test_renders_one_png_per_page_and_skips_up_to_date(tmp_path: Path) -> None:
    src = _multi_page_pdf()
    pdf = tmp_path / src.name
    shutil.copy2(src, pdf)
    n = mp.page_count(pdf)
    rendered = mp.render_previews(pdf)
    assert [p.name for p in rendered] == [f"{pdf.stem}-p{i}.png" for i in range(1, n + 1)]
    assert all(p.stat().st_size > 10_000 for p in rendered)
    assert mp.render_previews(pdf) == []  # up to date
    assert len(mp.render_previews(pdf, force=True)) == n


def test_removes_stale_pages(tmp_path: Path) -> None:
    src = _multi_page_pdf()
    pdf = tmp_path / src.name
    shutil.copy2(src, pdf)
    stale = tmp_path / "previews" / f"{pdf.stem}-p99.png"
    stale.parent.mkdir()
    stale.write_bytes(b"old")
    other = tmp_path / "previews" / "unrelated.png"
    other.write_bytes(b"keep")
    mp.render_previews(pdf)
    assert not stale.exists()
    assert other.exists()


def test_missing_pdf_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="PDF not found"):
        mp.render_previews(tmp_path / "nope.pdf")


def test_incipit_crops_first_staff_with_lyrics(tmp_path: Path) -> None:
    src = REPO / "data" / "niggun-003-eishet-chayil" / "niggun_003_eishet_chayil.pdf"
    if not src.exists():
        pytest.skip("Eishet Chayil PDF not in data/")
    pdf = tmp_path / src.name
    shutil.copy2(src, pdf)
    mp.render_previews(pdf)
    incipit = tmp_path / "previews" / f"{pdf.stem}-incipit.png"
    assert incipit.exists()
    from PIL import Image
    w, h = Image.open(incipit).size
    assert w == int(mp.INCIPIT_WIDTH * mp.WIDTH_PX)
    assert 90 < h < 220  # one staff plus marks and a lyric line, not half a page


def test_find_first_staff_raises_on_blank_page() -> None:
    import numpy as np
    with pytest.raises(ValueError, match="no five-line staff"):
        mp.find_first_staff(np.full((400, 300), 255, dtype=np.uint8))
