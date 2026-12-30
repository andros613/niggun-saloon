"""Run: uv run --with pytest --with pyluach --with pydantic --with numpy --with pillow --with scipy pytest tools/tests"""

import datetime as dt
import json
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "recorder"))
import record_server as rs

NOW = dt.datetime(2026, 12, 29, 9, 30, 0)


def _entry(dir_name: str, title: str, arrangement_type: str | None = None) -> dict:
    nid = dir_name.split("-")[1]
    return {"id": nid, "dir": dir_name, "title": title, "subtitle": "", "arrangement_type": arrangement_type}


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    entries = [
        _entry("niggun-011-nyet-nyet-nikavo", "Nyet Nyet Nikavo"),
        _entry("niggun-004a-acheinu-piano-01", "Acheinu (Piano 01)", "piano"),
        _entry("niggun-023a-dayenu-choral-01", "Dayenu Choral", "choral"),
        _entry("niggun-026a-shir-hamalot-psalm-126-melody-2", "Shir HaMalot - Melody 2"),
    ]
    root.mkdir()
    (root / "catalog.json").write_text(json.dumps({"nigguns": entries}))
    d = root / "data" / "niggun-011-nyet-nyet-nikavo"
    d.mkdir(parents=True)
    (d / "niggun_011_nyet_nyet_nikavo.mp3").write_bytes(b"ID3fake")
    return root


@pytest.fixture(scope="session")
def webm_audio(tmp_path_factory) -> bytes:
    if shutil.which("ffmpeg") is None:
        pytest.fail("ffmpeg is required for these tests")
    out = tmp_path_factory.mktemp("audio") / "tone.webm"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-ac", "1", "-c:a", "libopus", str(out)],
        check=True,
    )
    return out.read_bytes()


@pytest.fixture
def melodies(repo: Path) -> dict:
    return {m.dir: m for m in rs.load_melodies(repo / "catalog.json")}


def _meta(**kw) -> str:
    base = {"kind": "niggun", "niggun_dir": "niggun-011-nyet-nyet-nikavo", "style": "syllables",
            "section": "start", "notes": "", "mime_type": "audio/webm"}
    base.update(kw)
    return json.dumps({k: v for k, v in base.items() if v is not None})


# 1. melody list
def test_load_melodies_drops_piano_and_choral(melodies):
    assert set(melodies) == {"niggun-011-nyet-nyet-nikavo", "niggun-026a-shir-hamalot-psalm-126-melody-2"}


# 2. valid niggun take
def test_save_niggun_take(tmp_path, melodies, webm_audio):
    out = tmp_path / "rec"
    meta = rs.parse_meta(_meta(), set(melodies))
    rec = rs.save_take(out, meta, webm_audio, NOW, melodies)
    assert rec["take_id"] == "20261229-093000_011_nyet-nyet-nikavo"
    assert (out / f"{rec['take_id']}.webm").exists()
    wav = out / f"{rec['take_id']}.wav"
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate,channels", "-of", "json", str(wav)],
        capture_output=True, text=True, check=True)
    stream = json.loads(probe.stdout)["streams"][0]
    assert (stream["sample_rate"], stream["channels"]) == ("16000", 1)
    assert 0.8 < rec["duration_s"] < 1.3
    lines = (out / "manifest.jsonl").read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["niggun_dir"] == "niggun-011-nyet-nyet-nikavo"
    assert rs.count_takes(out) == {"niggun-011-nyet-nyet-nikavo": 1}


# 3. valid distractor take
def test_save_distractor_take(tmp_path, melodies, webm_audio):
    out = tmp_path / "rec"
    meta = rs.parse_meta(_meta(kind="distractor", niggun_dir=None, distractor_label="Happy Birthday!"),
                         set(melodies))
    rec = rs.save_take(out, meta, webm_audio, NOW, melodies)
    assert rec["take_id"] == "20261229-093000_distractor_happy-birthday"
    assert rs.count_takes(out) == {"distractor": 1}


# 4. metadata errors
@pytest.mark.parametrize("kw, match", [
    ({"niggun_dir": "niggun-999-nope"}, "unknown niggun_dir"),
    ({"niggun_dir": "niggun-004a-acheinu-piano-01"}, "unknown niggun_dir"),
    ({"kind": "distractor", "niggun_dir": None}, "distractor_label is required"),
    ({"distractor_label": "x"}, "distractor_label is only for distractors"),
    ({"kind": "niggun", "niggun_dir": None}, "niggun_dir is required"),
    ({"style": "yodeling"}, "style"),
    ({"mime_type": "audio/wav"}, "mime_type"),
    ({"notes": "x" * 501}, "notes"),
])
def test_parse_meta_errors(melodies, kw, match):
    with pytest.raises(ValueError, match=match):
        rs.parse_meta(_meta(**kw), set(melodies))


def test_parse_meta_rejects_bad_json(melodies):
    with pytest.raises(ValueError, match="not valid JSON"):
        rs.parse_meta("{nope", set(melodies))


# 5. ffmpeg failure leaves nothing behind
def test_save_take_garbage_audio(tmp_path, melodies):
    out = tmp_path / "rec"
    meta = rs.parse_meta(_meta(), set(melodies))
    with pytest.raises(RuntimeError, match="ffmpeg"):
        rs.save_take(out, meta, b"not audio at all", NOW, melodies)
    assert list(out.glob("*")) == []


def test_save_take_empty_audio(tmp_path, melodies):
    meta = rs.parse_meta(_meta(), set(melodies))
    with pytest.raises(ValueError, match="empty"):
        rs.save_take(tmp_path / "rec", meta, b"", NOW, melodies)


# 6. HTTP round trip
@pytest.fixture
def server(repo, tmp_path):
    srv = rs.make_server(out_dir=tmp_path / "rec", repo_root=repo, port=0)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path / "rec"
    srv.shutdown()
    srv.server_close()


def _post(url: str, body: bytes, meta: str):
    req = urllib.request.Request(url + "/api/takes", data=body, method="POST",
                                 headers={"X-Take-Meta": meta, "Content-Type": "audio/webm"})
    return urllib.request.urlopen(req)


def test_http_round_trip(server, webm_audio):
    url, out = server
    with _post(url, webm_audio, _meta()) as r:
        assert r.status == 201
        assert json.load(r)["take_id"].endswith("_011_nyet-nyet-nikavo")
    with urllib.request.urlopen(url + "/api/melodies") as r:
        mel = {m["dir"]: m for m in json.load(r)}
    assert mel["niggun-011-nyet-nyet-nikavo"]["takes"] == 1
    assert mel["niggun-011-nyet-nyet-nikavo"]["has_ref"] is True
    with urllib.request.urlopen(url + "/") as r:
        assert b"<html" in r.read().lower()


def test_http_bad_meta_is_400_with_reason(server, webm_audio):
    url, _ = server
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(url, webm_audio, _meta(style="yodeling"))
    assert e.value.code == 400 and b"style" in e.value.read()


def test_http_empty_body_is_400(server):
    url, _ = server
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(url, b"", _meta())
    assert e.value.code == 400


def test_http_ref_unknown_dir_is_404(server):
    url, _ = server
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/ref/..%2F..%2Fetc")
    assert e.value.code == 404
    with urllib.request.urlopen(url + "/ref/niggun-011-nyet-nyet-nikavo") as r:
        assert r.read() == b"ID3fake"
