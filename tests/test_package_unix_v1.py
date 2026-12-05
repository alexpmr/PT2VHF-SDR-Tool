"""Native Linux/macOS packaging contracts and isolated archive smoke tests."""
from __future__ import annotations

import hashlib
import importlib.util
import platform
import sys
import tarfile
from pathlib import Path

import pytest

# The repository packaging/ directory is not the third-party 'packaging'
# Python package. Load our script explicitly to avoid a name collision.
SCRIPT = Path(__file__).resolve().parents[1] / "packaging" / "package_unix.py"
SPEC = importlib.util.spec_from_file_location("pt2vhf_package_unix", SCRIPT)
assert SPEC and SPEC.loader
pkg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pkg)


def test_unix_architectures_and_version():
    assert pkg.arch_names("x86_64") == ("x86_64", "amd64")
    assert pkg.arch_names("aarch64") == ("arm64", "arm64")
    assert pkg.arch_names("arm64") == ("arm64", "arm64")
    with pytest.raises(ValueError):
        pkg.arch_names("mips")
    from pt2vhf import __version__
    assert pkg.source_version() == __version__


def test_packaging_fails_closed_when_banner_is_absent(tmp_path):
    bundle = tmp_path / "fake-native"
    bundle.mkdir()
    with pytest.raises(FileNotFoundError, match="splash"):
        pkg.assert_banner(bundle)


def test_native_archive_and_sha256(tmp_path, monkeypatch):
    bundle = tmp_path / "PT2VHF-SDR-Tool"
    bundle.mkdir()
    (bundle / "pt2vhf-sdr").write_text("fixture", encoding="utf-8")
    release = tmp_path / "release"
    release.mkdir()
    tgz = pkg.compress_tgz(bundle, release / "PT2VHF-SDR-Tool.tgz")
    with tarfile.open(tgz, "r:gz") as tar:
        assert f"{bundle.name}/pt2vhf-sdr" in tar.getnames()
    monkeypatch.setattr(pkg, "RELEASE", release)
    sha_file = pkg.checksums([tgz])
    sha, filename = sha_file.read_text().strip().split("  ")
    assert filename == tgz.name
    assert sha == hashlib.sha256(tgz.read_bytes()).hexdigest()


@pytest.mark.skipif(sys.platform != "linux", reason="Needs Linux dpkg-deb")
def test_deb_and_tgz_contain_bundle_and_desktop_launcher(tmp_path, monkeypatch):
    if not pkg.shutil.which("dpkg-deb"):
        pytest.skip("dpkg-deb not installed")
    dist = tmp_path / "dist"
    bundle = dist / pkg.APP_ID
    bundle.mkdir(parents=True)
    exe = bundle / pkg.APP_ID
    exe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    exe.chmod(0o755)
    source = bundle / "pt2vhf" / "assets" / "branding"
    source.mkdir(parents=True)
    # Fake JPEG payload is intentionally NOT used for a distributable build:
    # this checks package layout, not the real PT2VHF splash image quality.
    (source / "welcome-banner.jpg").write_bytes(b"synthetic-test-artifact" * 1600)
    for folder, name in (("sonde_decoders", "fsk_demod"), ("sonde_decoders", "rs41mod"),
                         ("ais_catcher", "AIS-catcher"), ("rtl_433", "rtl_433")):
        tool = bundle / folder / name
        tool.parent.mkdir(exist_ok=True)
        tool.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        tool.chmod(0o755)
    monkeypatch.setattr(pkg, "DIST", dist)
    monkeypatch.setattr(pkg, "RELEASE", tmp_path / "release")
    artifacts = pkg.linux_packages("1.0.0", platform.machine())
    assert {x.suffix for x in artifacts} == {".deb", ".tgz"}
    assert all(x.stat().st_size > 300 for x in artifacts)
    assert pkg.checksums(artifacts).is_file()


def test_packaging_fails_closed_without_bundled_decoders(tmp_path):
    folder = tmp_path / "app" / "sonde_decoders"
    folder.mkdir(parents=True)
    for name in ("fsk_demod", "rs41mod"):
        (folder / name).write_text("#!/bin/sh\n", encoding="utf-8")
        (folder / name).chmod(0o755)
    with pytest.raises(FileNotFoundError, match="AIS-catcher"):
        pkg.assert_decoders(tmp_path / "app")
    ais = tmp_path / "app" / "ais_catcher" / "AIS-catcher"
    ais.parent.mkdir()
    ais.write_text("#!/bin/sh\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError):  # sem bit de execução
        pkg.assert_decoders(tmp_path / "app")
    ais.chmod(0o755)
    with pytest.raises(FileNotFoundError, match="rtl_433"):
        pkg.assert_decoders(tmp_path / "app")
    ism = tmp_path / "app" / "rtl_433" / "rtl_433"
    ism.parent.mkdir()
    ism.write_text("#!/bin/sh\n", encoding="utf-8")
    ism.chmod(0o755)
    assert len(pkg.assert_decoders(tmp_path / "app")) == 4


def test_unix_spec_bundles_support_assets_like_windows():
    spec = (Path(__file__).resolve().parents[1] / "packaging" / "pt2vhf_unix.spec").read_text(encoding="utf-8")
    assert "pt2vhf/assets/support/pix-mark.png" in spec
    assert 'collect_submodules("pt2vhf.support")' in spec
    assert '"rtl_433"' in spec and '"segno"' in spec
