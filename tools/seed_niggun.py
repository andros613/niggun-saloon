# /// script
# requires-python = ">=3.11"
# dependencies = ["pyluach>=2.2"]
# ///
"""
Seed a new niggun directory from the template.

Usage:
    uv run tools/seed_niggun.py "Lecha Dodi" --key "d minor" --time 3/4 --tempo 72 --tags shabbat,kabbalat_shabbat
    uv run tools/seed_niggun.py "Yedid Nefesh Piano" --variant-of 027
    uv run tools/seed_niggun.py "Lecha Dodi" --dry-run

Creates data/niggun-NNN[x]-<slug>/ with:
    niggun_NNN[x]_<slug>.ly   (from tools/templates/niggun_template.ly)
    run.sh                    (calls tools/render.sh)
    words_he.txt, words_en.txt, words_as_ashk.txt  (empty, to fill in)
and adds the directory to tags.json.

The next number is max(existing) + 1. With --variant-of NNN, it is NNN plus the
next free letter (a, b, c, ...).
"""

import argparse
import datetime as dt
import json
import logging
import re
import time
from dataclasses import dataclass
from pathlib import Path

from pyluach import dates

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = Path(__file__).resolve().parent / "templates" / "niggun_template.ly"
DIR_RE = re.compile(r"^niggun-(\d+)([a-z]?)-(.+)$")
KEY_RE = re.compile(
    r"^([a-g](?:is|es)?)\s+(major|minor|dorian|phrygian|lydian|mixolydian|locrian)$"
)
TIME_RE = re.compile(r"^\d+/\d+$")
WORD_FILES = ("words_he.txt", "words_en.txt", "words_as_ashk.txt")
RUN_SH = """#!/usr/bin/env bash
set -euo pipefail
exec "$(dirname "$0")/../../tools/render.sh" {stem} "$@"
"""


@dataclass
class Seed:
    nid: str  # e.g. "028" or "027a"
    slug: str  # e.g. "lecha-dodi"
    dir_name: str  # e.g. "niggun-028-lecha-dodi"
    stem: str  # e.g. "niggun_028_lecha_dodi"


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if not slug:
        raise ValueError(f"Title {title!r} produces an empty slug; pass --slug")
    return slug


def existing_ids(data_dir: Path) -> list[tuple[int, str]]:
    """(number, letter) for every niggun-NNN[x]-slug directory."""
    ids = []
    for p in data_dir.iterdir():
        m = DIR_RE.match(p.name)
        if p.is_dir() and m:
            ids.append((int(m.group(1)), m.group(2)))
    return ids


def next_id(data_dir: Path, variant_of: str | None) -> str:
    ids = existing_ids(data_dir)
    if not ids:
        raise ValueError(f"No niggun-NNN-* directories found in {data_dir}")
    if variant_of is None:
        return f"{max(n for n, _ in ids) + 1:03d}"
    if not variant_of.isdigit():
        raise ValueError(f"--variant-of must be a number like 027, got {variant_of!r}")
    base = int(variant_of)
    letters = [letter for n, letter in ids if n == base]
    if not letters:
        raise ValueError(f"--variant-of {variant_of}: no niggun-{base:03d}-* directory exists")
    used = {letter for letter in letters if letter}
    for c in "abcdefghijklmnopqrstuvwxyz":
        if c not in used:
            return f"{base:03d}{c}"
    raise ValueError(f"Niggun {base:03d} already has 26 variants")


def plan_seed(data_dir: Path, title: str, slug: str | None, variant_of: str | None) -> Seed:
    slug = slug or slugify(title)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"Slug {slug!r} must be lowercase letters/digits joined by hyphens")
    nid = next_id(data_dir, variant_of)
    dir_name = f"niggun-{nid}-{slug}"
    stem = f"niggun_{nid}_{slug.replace('-', '_')}"
    return Seed(nid=nid, slug=slug, dir_name=dir_name, stem=stem)


def date_strings(today: dt.date) -> tuple[str, str]:
    """('November 2026', 'Kislev 5787')."""
    hd = dates.HebrewDate.from_pydate(today)
    return today.strftime("%B %Y"), f"{hd.month_name()} {hd.year}"


def render_template(template: str, values: dict[str, str]) -> str:
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", v)
    leftover = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if leftover:
        raise ValueError(f"Template placeholders not filled: {sorted(set(leftover))}")
    return out


def load_valid_tags(repo_root: Path) -> set[str]:
    defs = json.loads((repo_root / "tag_defs.json").read_text(encoding="utf-8"))
    return {entry["slug"] for entry in defs}


def dump_tags(tags: dict[str, list[str]]) -> str:
    """Same one-entry-per-line layout as the hand-curated tags.json."""
    lines = [
        f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in tags.items()
    ]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def seed_niggun(
    repo_root: Path,
    title: str,
    *,
    slug: str | None = None,
    variant_of: str | None = None,
    subtitle: str = "Jewish Folk Song",
    key: str = "c major",
    time_sig: str = "4/4",
    tempo: int = 80,
    tags: list[str] | None = None,
    today: dt.date | None = None,
    dry_run: bool = False,
) -> Seed:
    data_dir = repo_root / "data"
    tags = tags or []

    key_m = KEY_RE.match(key.strip().lower())
    if not key_m:
        raise ValueError(f"--key must look like 'e minor' or 'bes major' (LilyPond names), got {key!r}")
    if not TIME_RE.match(time_sig):
        raise ValueError(f"--time must look like 6/8, got {time_sig!r}")
    if tempo <= 0:
        raise ValueError(f"--tempo must be positive, got {tempo}")
    invalid = sorted(set(tags) - load_valid_tags(repo_root))
    if invalid:
        raise ValueError(f"Unknown tags {invalid}; add them to tag_defs.json first")
    if '"' in title or '"' in subtitle:
        raise ValueError("Title/subtitle must not contain double quotes (breaks the LilyPond header)")

    seed = plan_seed(data_dir, title, slug, variant_of)
    target = data_dir / seed.dir_name
    if target.exists():
        raise ValueError(f"{target} already exists")

    tags_path = repo_root / "tags.json"
    all_tags = json.loads(tags_path.read_text(encoding="utf-8"))
    if seed.dir_name in all_tags:
        raise ValueError(f"tags.json already has an entry for {seed.dir_name}")

    greg, heb = date_strings(today or dt.date.today())
    ly = render_template(
        TEMPLATE_PATH.read_text(encoding="utf-8"),
        {
            "ID": seed.nid,
            "TITLE": title,
            "SUBTITLE": subtitle,
            "DATE_GREGORIAN": greg,
            "DATE_HEBREW": heb,
            "KEY_TONIC": key_m.group(1),
            "KEY_MODE": key_m.group(2),
            "TIME": time_sig,
            "TEMPO": str(tempo),
        },
    )

    logger.info(f"Seeding {target.relative_to(repo_root)}  ({heb} / {greg})")
    if dry_run:
        logger.info("Dry run: nothing written")
        return seed

    target.mkdir()
    (target / f"{seed.stem}.ly").write_text(ly, encoding="utf-8")
    run_sh = target / "run.sh"
    run_sh.write_text(RUN_SH.format(stem=seed.stem), encoding="utf-8")
    run_sh.chmod(0o755)
    for name in WORD_FILES:
        (target / name).write_text("", encoding="utf-8")
    all_tags[seed.dir_name] = tags
    tags_path.write_text(dump_tags(all_tags), encoding="utf-8")

    for p in sorted(target.iterdir()):
        logger.info(f"  created {p.relative_to(repo_root)}")
    logger.info(f"  tags.json: {seed.dir_name} -> {tags}")
    return seed


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Seed a new niggun directory from the template.")
    p.add_argument("title", help='Display title, e.g. "Lecha Dodi"')
    p.add_argument("--slug", help="Directory slug (default: derived from title)")
    p.add_argument("--variant-of", help="Base number, e.g. 027 -> creates 027a/027b/...")
    p.add_argument("--subtitle", default="Jewish Folk Song")
    p.add_argument("--key", default="c major", help='LilyPond key, e.g. "e minor", "bes major"')
    p.add_argument("--time", dest="time_sig", default="4/4", help="Time signature, e.g. 6/8")
    p.add_argument("--tempo", type=int, default=80, help="Quarter-note BPM")
    p.add_argument("--tags", default="", help="Comma-separated tag slugs from tag_defs.json")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def main() -> None:
    start = time.time()
    args = parse_args()
    seed = seed_niggun(
        REPO_ROOT,
        args.title,
        slug=args.slug,
        variant_of=args.variant_of,
        subtitle=args.subtitle,
        key=args.key,
        time_sig=args.time_sig,
        tempo=args.tempo,
        tags=[t.strip() for t in args.tags.split(",") if t.strip()],
        dry_run=args.dry_run,
    )
    if not args.dry_run:
        logger.info(
            "\nNext:\n"
            f"  cd data/{seed.dir_name}\n"
            "  fill words_he.txt / words_en.txt / words_as_ashk.txt\n"
            "  uv run --with fire python ../../tools/as2th.py words_as_ashk.txt > words_th_en.txt\n"
            f"  write the melody in {seed.stem}.ly, then ./run.sh q (PDF only) or ./run.sh"
        )
    m, s = divmod(time.time() - start, 60)
    logger.info(f"Done in {int(m)}m {s:.1f}s")


if __name__ == "__main__":
    main()
