# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onedir for Linux and macOS; no Windows DLLs / .exe assets.

Commands:
  pyinstaller --noconfirm packaging/pt2vhf_unix.spec
  python packaging/package_unix.py --platform linux
  python packaging/package_unix.py --platform macos

The splash JPEG is mandatory, as it is in the Windows release spec.
"""
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files, collect_dynamic_libs, collect_submodules,
)

ROOT = Path.cwd().resolve()
APP = "pt2vhf-sdr"
BANNER = ROOT / "pt2vhf/assets/branding/welcome-banner.jpg"
if not BANNER.is_file():
    raise FileNotFoundError(
        "Missing original PT2VHF splash banner; add the user-supplied image "
        "via scripts/prepare_splash.py before building Linux/macOS packages."
    )

binaries = []
# Apoie o projeto (PT2VHF Support): marca Pix e verificação Ed25519, como no Windows.
datas = [(str(BANNER), "pt2vhf/assets/branding"),
         (str(ROOT / "pt2vhf/assets/support/pix-mark.png"), "pt2vhf/assets/support")]
hiddenimports = ["pyqtgraph", "rtlsdr", "sounddevice", "serial", "serial.tools.list_ports"]
hiddenimports += collect_submodules("pt2vhf.support") + ["segno"]
for pkg in (
    "pyqtgraph", "pyrtlsdrlib", "_sounddevice_data", "pyrnnoise",
    "faster_whisper", "ctranslate2", "tokenizers", "onnxruntime", "av",
    "huggingface_hub", "audiolab", "audiolab.av",
):
    try:
        binaries += collect_dynamic_libs(pkg)
        datas += collect_data_files(pkg)
        hiddenimports += collect_submodules(pkg)
    except (ImportError, ModuleNotFoundError, OSError, ValueError):
        pass

# RNNoise's optional audiolab backend requires Jinja2 templates when present.
try:
    from importlib.util import find_spec
    av_spec = find_spec("audiolab.av")
    if av_spec and av_spec.origin:
        templates = Path(av_spec.origin).parent / "templates"
        if templates.is_dir():
            datas.append((str(templates), "audiolab/av/templates"))
except (ImportError, ModuleNotFoundError, ValueError):
    pass

# Decodificadores externos embarcados (mesmo modelo do Windows), compilados
# nativamente no CI desta plataforma:
#   sonde_decoders/  fsk_demod (LGPL-2.1) + rs41mod (GPL-3.0)  <- build_sonde_decoders.sh native
#   ais_catcher/     AIS-catcher (GPL-3.0)                     <- prepare_ais_catcher.sh native
#   rtl_433/         rtl_433 (GPL-2.0-or-later)                <- prepare_rtl433.sh native
# Executáveis entram como "binaries" para o PyInstaller coletar e relocar as
# bibliotecas dinâmicas de que dependem; licenças e fonte entram como dados.
DECODER_EXECUTABLES = {"fsk_demod", "rs41mod", "AIS-catcher", "rtl_433"}
for bundle in ("sonde_decoders", "ais_catcher", "rtl_433"):
    bundle_dir = ROOT / "packaging" / bundle
    if not bundle_dir.is_dir():
        if os.environ.get("PT2VHF_ALLOW_MISSING_DECODERS") == "1":
            continue
        raise FileNotFoundError(
            f"packaging/{bundle} ausente. Rode build_sonde_decoders.sh native / "
            "prepare_ais_catcher.sh native / prepare_rtl433.sh native antes do PyInstaller.")
    for path in bundle_dir.rglob("*"):
        if not path.is_file():
            continue
        dest = str(path.parent.relative_to(ROOT / "packaging"))
        if path.name in DECODER_EXECUTABLES:
            binaries.append((str(path), dest))
        else:
            datas.append((str(path), dest))

# Driver RTL-SDR Blog (HF pelo conversor interno do V4/V4L), como no Windows:
#   rtlsdr_blog/  librtlsdr.so.0 | librtlsdr.0.dylib (GPL-2.0-or-later)  <- prepare_rtlsdr_blog.sh
blog_dir = ROOT / "packaging" / "rtlsdr_blog"
if not blog_dir.is_dir() and os.environ.get("PT2VHF_ALLOW_MISSING_DECODERS") != "1":
    raise FileNotFoundError("packaging/rtlsdr_blog ausente. Rode packaging/prepare_rtlsdr_blog.sh antes do PyInstaller.")
if blog_dir.is_dir():
    for path in blog_dir.rglob("*"):
        if path.is_file():
            dest = str(path.parent.relative_to(ROOT / "packaging"))
            is_lib = path.name in ("librtlsdr.so.0", "librtlsdr.0.dylib")
            (binaries if is_lib else datas).append((str(path), dest))

EXCLUDES = [
    "tkinter", "pytest", "IPython",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick", "PySide6.Qt3DCore", "PySide6.Qt3DRender",
    "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtQuick3D",
    "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtCharts",
    "PySide6.QtDataVisualization", "PySide6.QtMultimedia",
    "PySide6.QtBluetooth", "PySide6.QtNetwork", "PySide6.QtSql",
    "PySide6.QtDesigner", "PySide6.QtLocation", "PySide6.QtPositioning",
    "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtTest",
    "PySide6.QtVirtualKeyboard", "PySide6.QtSpatialAudio", "PySide6.QtGraphs",
]

a = Analysis(
    [str(ROOT / "run_pt2vhf.py")], pathex=[str(ROOT)],
    binaries=binaries, datas=datas, hiddenimports=hiddenimports,
    excludes=EXCLUDES,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name=APP, console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name=APP)

if sys.platform == "darwin":
    from pt2vhf import __version__
    icon_path = ROOT / "packaging/pt2vhf.icns"
    app = BUNDLE(
        coll,
        name="PT2VHF SDR Tool.app",
        icon=str(icon_path) if icon_path.is_file() else None,
        bundle_identifier="com.pt2vhf.sdrtool",
        info_plist={
            "CFBundleName": "PT2VHF SDR Tool",
            "CFBundleDisplayName": "PT2VHF SDR Tool",
            "CFBundleShortVersionString": __version__,
            "CFBundleVersion": __version__,
            "NSHighResolutionCapable": True,
            "NSMicrophoneUsageDescription": (
                "PT2VHF SDR Tool receives and processes audio from connected radio devices."
            ),
        },
    )
