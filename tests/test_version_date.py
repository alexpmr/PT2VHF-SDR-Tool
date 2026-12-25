"""Data da versão entre parênteses, em fonte menor, onde a versão aparece."""
from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtWidgets import QApplication, QLabel

from pt2vhf import __date__, __version__, version_date

ROOT = Path(__file__).resolve().parent.parent


def test_date_matches_changelog():
    top = re.search(r"^## \[([\d.]+)\] — (\d{4}-\d{2}-\d{2})", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert top.groups() == (__version__, __date__)
    year, month, day = __date__.split("-")
    assert version_date() == f"{day}/{month}/{year}"


def test_header_and_about_show_date(monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.ui import main_window as mw
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(mw, "support_directory", lambda: tmp_path / "support")
    window = mw.MainWindow()
    try:
        for lang in ("pt", "en"):
            window.cfg["language"] = lang
            assert f"({version_date()})" in window.findChild(QLabel, "headline").text()
            about = window._about_box()
            assert f"{__version__} <small>({version_date()})</small>" in about.text()
            about.deleteLater()
    finally:
        window.close()
        window.deleteLater()
        QApplication.processEvents()
