"""1.0.17: driver RTL-SDR Blog também no Linux e no macOS (HF do V4/V4L; relato do Otto, macOS)."""
from __future__ import annotations

import re
from pathlib import Path

from pt2vhf.sources import rtlsdr_source as rs
from tests.test_rtlsdr_robust import FakeRtl

ROOT = Path(__file__).resolve().parents[1]


def test_blog_library_name_per_platform():
    assert rs.blog_library_name("win32") == "rtlsdr.dll"
    assert rs.blog_library_name("darwin") == "librtlsdr.0.dylib"
    assert rs.blog_library_name("linux") == "librtlsdr.so.0"


def test_bundled_blog_dir_finds_platform_library(tmp_path, monkeypatch):
    d = tmp_path / "rtlsdr_blog"
    d.mkdir()
    monkeypatch.setattr(rs.sys, "_MEIPASS", str(tmp_path), raising=False)
    # isola das outras raízes (a pasta packaging/ do repositório pode ter a biblioteca compilada no CI)
    monkeypatch.setattr(rs.sys, "executable", str(tmp_path / "bin" / "python"))
    monkeypatch.setattr(rs, "__file__", str(tmp_path / "x" / "y" / "z.py"))
    for plat in ("linux", "darwin"):
        monkeypatch.setattr(rs.sys, "platform", plat)
        assert rs._bundled_blog_dir() is None          # só a DLL do Windows não serve aqui
        (d / "rtlsdr.dll").write_bytes(b"x")
        assert rs._bundled_blog_dir() is None
        (d / rs.blog_library_name(plat)).write_bytes(b"x")
        assert rs._bundled_blog_dir() == d


def test_auto_tries_blog_first_on_macos_and_linux(monkeypatch):
    tried = []

    def fake_class(kind):
        tried.append(kind)
        return FakeRtl
    monkeypatch.setattr(rs, "_rtlsdr_class", fake_class)
    monkeypatch.setattr(rs, "_bundled_blog_dir", lambda: Path("."))
    monkeypatch.setitem(rs._LIB_INFO, "blog_failed", False)
    rs.set_preference("auto")
    for plat in ("darwin", "linux"):
        tried.clear()
        monkeypatch.setattr(rs.sys, "platform", plat)
        s = rs.RtlSdrSource(1_200_000, 145.5e6, sdr_factory=None)
        assert tried == ["blog"] and s.library == "RTL-SDR Blog"
        s.close()


def test_v4_without_bundled_driver_explains_instead_of_pointing_to_settings(monkeypatch):
    monkeypatch.setattr(rs, "usb_product", lambda _i: "RTLSDRBlog Blog V4")
    monkeypatch.setattr(rs, "library_info", lambda: {"blog": False, "name": "librtlsdr.0.dylib"})
    monkeypatch.setattr(rs, "_bundled_blog_dir", lambda: None)
    s = rs.RtlSdrSource(1_200_000, 145.5e6, sdr_factory=lambda i: FakeRtl(i))
    msgs = " ".join(s.pop_messages())
    assert "não está incluído nesta instalação" in msgs
    assert "não está incluído" in s.check_freq(7.1e6)
    s.close()


def test_unix_packaging_builds_and_bundles_blog_driver():
    script = (ROOT / "packaging/prepare_rtlsdr_blog.sh").read_text(encoding="utf-8")
    assert re.search(r'COMMIT="[0-9a-f]{40}"', script) and re.search(r'LIBUSB_SHA256="[0-9a-f]{64}"', script)
    assert "librtlsdr.so.0" in script and "librtlsdr.0.dylib" in script
    spec = (ROOT / "packaging/pt2vhf_unix.spec").read_text(encoding="utf-8")
    assert "rtlsdr_blog" in spec and "prepare_rtlsdr_blog.sh" in spec
    wf = (ROOT / ".github/workflows/unix-packages.yml").read_text(encoding="utf-8")
    assert wf.count("prepare_rtlsdr_blog.sh") >= 2   # Linux e macOS


def test_translations_for_missing_driver_messages():
    from pt2vhf.i18n import translate
    s = ("{}: HF (abaixo de 24 MHz) só funciona com o driver RTL-SDR Blog, que não está incluído nesta "
         "instalação; use o pacote oficial de www.pt2vhf.com.")
    assert "not included" in translate(s.format("Blog V4"), "en")
