"""Run: uv run --with pytest --with pyluach --with pydantic --with numpy --with pillow --with scipy pytest tools/tests"""

import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import seed_niggun as sn

REAL_ROOT = Path(__file__).resolve().parents[2]
TODAY = dt.date(2026, 11, 29)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    for name in ["niggun-001-r-eade", "niggun-027-yedid-nefesh", "niggun-026-x", "niggun-026a-x-2", "stray-dir"]:
        (data / name).mkdir(parents=True)
    shutil.copy(REAL_ROOT / "tag_defs.json", tmp_path / "tag_defs.json")
    (tmp_path / "tags.json").write_text(sn.dump_tags({"niggun-001-r-eade": ["anytime"]}))
    return tmp_path


def test_next_number_and_files(repo: Path) -> None:
    seed = sn.seed_niggun(repo, "Lecha Dodi", key="d minor", time_sig="3/4", tempo=72,
                          tags=["shabbat"], today=TODAY)
    assert seed.dir_name == "niggun-028-lecha-dodi"
    d = repo / "data" / seed.dir_name
    assert sorted(p.name for p in d.iterdir()) == sorted(
        ["niggun_028_lecha_dodi.ly", "run.sh", *sn.WORD_FILES])
    ly = (d / "niggun_028_lecha_dodi.ly").read_text()
    assert 'title = "Niggun 028 - Lecha Dodi"' in ly
    assert "Kislev 5787 / November 2026" in ly
    assert "\\key d \\minor" in ly and "\\time 3/4" in ly and "\\tempo 4 = 72" in ly
    run = (d / "run.sh").read_text()
    assert "render.sh\" niggun_028_lecha_dodi " in run
    assert (d / "run.sh").stat().st_mode & 0o111
    tags = json.loads((repo / "tags.json").read_text())
    assert list(tags) == ["niggun-001-r-eade", "niggun-028-lecha-dodi"]
    assert tags["niggun-028-lecha-dodi"] == ["shabbat"]


def test_variant_takes_next_letter(repo: Path) -> None:
    assert sn.seed_niggun(repo, "X 3", variant_of="026", today=TODAY).nid == "026b"
    assert sn.seed_niggun(repo, "Yedid Piano", variant_of="027", today=TODAY).nid == "027a"


def test_built_metadata_parses_seed(repo: Path) -> None:
    import build_metadata as bm
    seed = sn.seed_niggun(repo, "Lecha Dodi", key="bes major", tempo=90, today=TODAY)
    meta = bm.build_metadata(repo / "data" / seed.dir_name)
    assert meta["title"] == "Lecha Dodi"
    assert meta["key"] == "Bb major"
    assert meta["tempo_bpm"] == 90
    assert meta["date_hebrew"] == "Kislev 5787"


def test_dry_run_writes_nothing(repo: Path) -> None:
    before = (repo / "tags.json").read_text()
    sn.seed_niggun(repo, "Lecha Dodi", dry_run=True, today=TODAY)
    assert not (repo / "data" / "niggun-028-lecha-dodi").exists()
    assert (repo / "tags.json").read_text() == before


@pytest.mark.parametrize("kwargs, match", [
    ({"variant_of": "099"}, "no niggun-099"),
    ({"variant_of": "abc"}, "must be a number"),
    ({"key": "H minor"}, "--key must look like"),
    ({"time_sig": "three"}, "--time must look like"),
    ({"tempo": 0}, "--tempo must be positive"),
    ({"tags": ["nope"]}, "Unknown tags"),
    ({"slug": "Bad Slug"}, "must be lowercase"),
])
def test_bad_input_raises(repo: Path, kwargs: dict, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        sn.seed_niggun(repo, "Lecha Dodi", today=TODAY, **kwargs)


def test_stale_tags_entry_raises(repo: Path) -> None:
    (repo / "tags.json").write_text(sn.dump_tags({"niggun-028-lecha-dodi": []}))
    with pytest.raises(ValueError, match="tags.json already has"):
        sn.seed_niggun(repo, "Lecha Dodi", today=TODAY)
    assert not (repo / "data" / "niggun-028-lecha-dodi").exists()


def test_empty_slug_raises() -> None:
    with pytest.raises(ValueError, match="empty slug"):
        sn.slugify("!!!")


def test_leftover_placeholder_raises() -> None:
    with pytest.raises(ValueError, match="not filled"):
        sn.render_template("{{TITLE}} {{OOPS}}", {"TITLE": "x"})
