#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pydantic>=2"]
# ///
"""
Local recording page for the sing-to-search test set.

Serves a page on 127.0.0.1 where you record yourself singing each arranged niggun (or a distractor that
should not match). Each take is saved as the original browser audio + a 16 kHz mono WAV, and one line is
appended to manifest.jsonl.

Usage:
    uv run tools/recorder/record_server.py [--out ~/data/niggun-saloon/recordings] [--port 8765]
"""

import argparse
import datetime as dt
import json
import logging
import re
import subprocess
import time
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, model_validator

logger = logging.getLogger("record_server")

REPO_ROOT = Path(__file__).resolve().parents[2]
PAGE = Path(__file__).resolve().parent / "index.html"
DEFAULT_OUT = Path.home() / "data" / "niggun-saloon" / "recordings"
MAX_BYTES = 20 * 1024 * 1024
EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a"}


@dataclass(frozen=True)
class Melody:
    dir: str
    id: str
    title: str
    subtitle: str


class TakeMeta(BaseModel):
    kind: Literal["niggun", "distractor"]
    niggun_dir: str | None = None
    distractor_label: str | None = Field(default=None, min_length=1, max_length=80)
    style: Literal["words", "syllables", "humming", "whistling"]
    section: Literal["start", "middle", "end", "whole"]
    notes: str = Field(default="", max_length=500)
    mime_type: Literal["audio/webm", "audio/ogg", "audio/mp4"]

    @model_validator(mode="after")
    def _kind_fields(self) -> "TakeMeta":
        if self.kind == "niggun":
            if not self.niggun_dir:
                raise ValueError("niggun_dir is required for a niggun take")
            if self.distractor_label:
                raise ValueError("distractor_label is only for distractors")
        else:
            if not self.distractor_label:
                raise ValueError("distractor_label is required for a distractor take")
            if self.niggun_dir:
                raise ValueError("niggun_dir must be empty for a distractor take")
        return self


def load_melodies(catalog_path: Path) -> list[Melody]:
    """Catalog entries with a melody of their own (piano/choral arrangements share a melody: skipped)."""
    catalog = json.loads(catalog_path.read_text())
    if "nigguns" not in catalog:
        raise ValueError(f"{catalog_path} has no 'nigguns' list")
    return [
        Melody(dir=n["dir"], id=n["id"], title=n["title"], subtitle=n.get("subtitle") or "")
        for n in catalog["nigguns"]
        if n.get("arrangement_type") is None
    ]


def parse_meta(raw: str, known_dirs: set[str]) -> TakeMeta:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"X-Take-Meta is not valid JSON: {e}") from e
    try:
        meta = TakeMeta.model_validate(data)
    except ValidationError as e:
        msgs = "; ".join(f"{'.'.join(map(str, err['loc'])) or 'meta'}: {err['msg']}" for err in e.errors())
        raise ValueError(f"invalid take metadata: {msgs}") from e
    if meta.niggun_dir is not None and meta.niggun_dir not in known_dirs:
        raise ValueError(f"unknown niggun_dir {meta.niggun_dir!r} (not a melody in catalog.json)")
    return meta


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40].strip("-") or "untitled"


def _take_id(meta: TakeMeta, now: dt.datetime, melodies: dict[str, Melody]) -> str:
    stamp = now.strftime("%Y%m%d-%H%M%S")
    if meta.kind == "niggun":
        m = melodies[meta.niggun_dir]
        return f"{stamp}_{m.id}_{_slug(m.title)}"
    return f"{stamp}_distractor_{_slug(meta.distractor_label)}"


def save_take(out_dir: Path, meta: TakeMeta, audio: bytes, now: dt.datetime,
              melodies: dict[str, Melody]) -> dict:
    """Write original + 16 kHz mono WAV, append to manifest. Leaves nothing behind on failure."""
    if not audio:
        raise ValueError("audio body is empty")
    out_dir.mkdir(parents=True, exist_ok=True)
    take_id = _take_id(meta, now, melodies)
    orig = out_dir / f"{take_id}.{EXT[meta.mime_type]}"
    wav = out_dir / f"{take_id}.wav"
    if orig.exists() or wav.exists():
        raise ValueError(f"take {take_id} already exists")
    try:
        orig.write_bytes(audio)
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-i", str(orig), "-ac", "1", "-ar", "16000", str(wav)],
            capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg could not convert the take: {proc.stderr.strip()[:300]}")
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
            capture_output=True, text=True, check=True)
        duration = round(float(probe.stdout.strip()), 2)
    except BaseException:
        orig.unlink(missing_ok=True)
        wav.unlink(missing_ok=True)
        raise
    record = {
        "take_id": take_id,
        **meta.model_dump(),
        "duration_s": duration,
        "created_at": now.isoformat(timespec="seconds"),
        "files": {"original": orig.name, "wav": wav.name},
    }
    with (out_dir / "manifest.jsonl").open("a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    logger.info("saved %s (%.1f s)", take_id, duration)
    return record


def count_takes(out_dir: Path) -> dict[str, int]:
    manifest = out_dir / "manifest.jsonl"
    counts: dict[str, int] = {}
    if not manifest.exists():
        return counts
    for line in manifest.read_text().splitlines():
        if line.strip():
            rec = json.loads(line)
            key = rec["niggun_dir"] if rec["kind"] == "niggun" else "distractor"
            counts[key] = counts.get(key, 0) + 1
    return counts


def _ref_mp3(repo_root: Path, dir_name: str) -> Path | None:
    files = sorted((repo_root / "data" / dir_name).glob("niggun_*.mp3"))
    return files[0] if files else None


def make_server(out_dir: Path, repo_root: Path = REPO_ROOT, port: int = 8765) -> ThreadingHTTPServer:
    melodies = {m.dir: m for m in load_melodies(repo_root / "catalog.json")}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            logger.debug(fmt, *args)

        def _send(self, status: int, body: bytes, ctype: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, obj) -> None:
            self._send(status, json.dumps(obj, ensure_ascii=False).encode(), "application/json")

        def do_GET(self):
            if self.path == "/":
                self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/melodies":
                counts = count_takes(out_dir)
                self._json(200, [
                    {"dir": m.dir, "id": m.id, "title": m.title, "subtitle": m.subtitle,
                     "has_ref": _ref_mp3(repo_root, m.dir) is not None, "takes": counts.get(m.dir, 0)}
                    for m in melodies.values()
                ] + [{"dir": "distractor", "takes": counts.get("distractor", 0)}])
            elif self.path.startswith("/ref/"):
                name = self.path[len("/ref/"):]
                mp3 = _ref_mp3(repo_root, name) if name in melodies else None
                if mp3 is None:
                    self._json(404, {"error": f"no reference audio for {name!r}"})
                else:
                    self._send(200, mp3.read_bytes(), "audio/mpeg")
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/api/takes":
                self._json(404, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BYTES:
                self._json(413, {"error": f"take is {length} bytes; limit is {MAX_BYTES}"})
                return
            audio = self.rfile.read(length) if length else b""
            try:
                meta = parse_meta(self.headers.get("X-Take-Meta") or "", set(melodies))
                rec = save_take(out_dir, meta, audio, dt.datetime.now(), melodies)
            except ValueError as e:
                self._json(400, {"error": str(e)})
                return
            except RuntimeError as e:
                logger.error("take failed: %s", e)
                self._json(500, {"error": str(e)})
                return
            self._json(201, rec)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"where takes are saved (default {DEFAULT_OUT})")
    p.add_argument("--port", type=int, default=8765)
    return p.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args()
    out = args.out.expanduser().resolve()
    if REPO_ROOT in out.parents or out == REPO_ROOT:
        raise ValueError(f"--out {out} is inside the repo; recordings of your voice must stay out of git")
    start = time.monotonic()
    srv = make_server(out, REPO_ROOT, args.port)
    logger.info("recording page: http://127.0.0.1:%d  (saving to %s)  Ctrl+C to stop", args.port, out)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        mins, secs = divmod(int(time.monotonic() - start), 60)
        logger.info("stopped after %dm %02ds; takes so far: %s", mins, secs, count_takes(out))


if __name__ == "__main__":
    main()
