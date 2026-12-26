"""Publicação no site: partes de Windows, manifesto e recusas, com pacotes sintéticos pequenos."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from pt2vhf import updater

_spec = importlib.util.spec_from_file_location(
    "publish_sdr_to_site", Path(__file__).resolve().parents[1] / "scripts" / "publish_sdr_to_site.py")
pub = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pub)


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(pub, "MIN_SIZE", 100)
    monkeypatch.setattr(pub, "CHUNK", 400)
    release, site = tmp_path / "release", tmp_path / "site"
    release.mkdir()
    (site / pub.FOLDER).mkdir(parents=True)
    (site / pub.FOLDER / "PT2VHF-SDR-Tool-v1.0.18-Win11-x64-Setup.exe.part00").write_bytes(b"old")
    (site / "updates.json").write_text(json.dumps({"schema": 1, "updated": "2026-01-01", "products": {
        "sat": {"version": "1.10.2"}, "sdr": {"version": "1.9.9"}}}), encoding="utf-8")
    for name, *_r, magic, _p in pub.EDITIONS:
        (release / name.format(v="1.10.0")).write_bytes(magic + name.encode() * 20)
    return release, site


def test_published_manifest_is_accepted_by_the_app(dirs):
    release, site = dirs
    pub.publish("1.10.0", release, site, "notas")
    data = json.loads((site / "updates.json").read_text(encoding="utf-8"))
    sdr = data["products"]["sdr"]
    assert sdr["version"] == "1.10.0" and data["products"]["sat"] == {"version": "1.10.2"}
    assert [f["counterKey"] for f in sdr["files"]] == [
        "win-setup-x64", "win-portable-x64", "linux-deb-x64", "linux-tar-x64", "mac-dmg-arm64"]
    folder = site / pub.FOLDER
    for f in sdr["files"]:
        original = (release / f["name"]).read_bytes()
        assert f["sha256"] == hashlib.sha256(original).hexdigest() and f["size"] == len(original)
        windows = f["platform"] == "windows-x64"
        assert ("delivery" in f) is not windows          # o atualizador recusa o redirecionamento ao GitHub
        assert (folder / (f["name"] + ".parts.json")).exists() is windows
        if windows:
            meta = json.loads((folder / (f["name"] + ".parts.json")).read_text())
            assert b"".join((folder / p["name"]).read_bytes() for p in meta["parts"]) == original
    assert not list(folder.glob("*v1.0.18*"))
    answer = {"schema": 1, "source": updater.ORIGIN, "product": "sdr", "status": "available", **sdr}
    for kind in ("installer", "portable"):
        assert updater.select_update(answer, kind, "1.9.9").file is not None


@pytest.mark.parametrize("breakage", ["regression", "missing", "format", "version"])
def test_refusals_leave_the_site_untouched(dirs, breakage):
    release, site = dirs
    setup = release / "PT2VHF-SDR-Tool-v1.10.0-Win11-x64-Setup.exe"
    version = "1.10.0"
    if breakage == "regression":
        data = json.loads((site / "updates.json").read_text())
        data["products"]["sdr"]["version"] = "1.11.0"
        (site / "updates.json").write_text(json.dumps(data))
    elif breakage == "missing":
        setup.unlink()
    elif breakage == "format":
        setup.write_bytes(b"<html>" * 100)
    else:
        version = "1.10"
    before = {p: p.read_bytes() for p in site.rglob("*") if p.is_file()}
    with pytest.raises(SystemExit):
        pub.publish(version, release, site, "notas")
    assert {p: p.read_bytes() for p in site.rglob("*") if p.is_file()} == before
