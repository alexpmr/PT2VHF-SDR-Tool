"""RTL-SDR Blog V4L: 15 m e 10 m liberados mesmo quando o modelo só é legível com o dongle aberto.

Relato (09/12/2026, PT2AW, V4L no Windows): 12 m e 11 m apareciam, 15 m/10 m davam "fora do alcance".
No Windows o WinUSB é exclusivo: ``rtlsdr_get_device_usb_strings(índice)`` reabre o dispositivo e falha
depois que o receptor está ligado, o produto ficava vazio e o V4L era tratado como R820T comum
(24–1766 MHz). O nome listado pela librtlsdr é genérico ("Generic RTL2832U OEM"), então as teclas de
banda também não reconheciam o V4L antes de ligar. Testes sem hardware; homologação com RF real pendente.
"""
from __future__ import annotations

import ctypes
from types import SimpleNamespace

import pytest

from pt2vhf.memory import BAND_PLAN
from pt2vhf.sources import rtlsdr_source as rs

V4L = "RTLSDRBlog Blog V4L"
BANDS = {b.name: b for b in BAND_PLAN}


class _Lib:
    """librtlsdr falsa: só o handle aberto devolve as strings USB (comportamento do WinUSB)."""

    def rtlsdr_get_usb_strings(self, _handle, m, p, _s):
        ctypes.memmove(m, b"RTLSDRBlog\0", 11)
        ctypes.memmove(p, b"Blog V4L\0", 9)
        return 0

    def rtlsdr_get_device_usb_strings(self, *_a):
        return -1  # LIBUSB_ERROR_ACCESS: o dongle já está aberto


class _Rtl:
    dev_p = object()

    def __init__(self, _idx):
        self.sample_rate = 0
        self.center_freq = 0
        self.gain = "auto"
        self.freq_correction = 0

    def get_gains(self):
        return [0, 100]

    def get_tuner_type(self):
        return 5  # R820T, como no V4L

    def set_bias_tee(self, _on):
        pass

    def set_direct_sampling(self, _m):
        pass

    def read_samples(self, n):
        import numpy as np
        return np.zeros(n, np.complex64)

    def cancel_read_async(self):
        pass

    def close(self):
        pass


@pytest.fixture
def blog_lib(monkeypatch):
    monkeypatch.setattr(rs, "load_library", lambda kind=None: _Lib())
    monkeypatch.setattr(rs, "library_info", lambda: {"blog": True, "name": "rtlsdr.dll"})
    monkeypatch.setattr(rs, "_PRODUCTS", {})


def test_product_read_from_open_handle_when_index_lookup_fails(blog_lib):
    assert rs.usb_product(0) == ""  # leitura pelo índice falha com o dongle aberto
    s = rs.RtlSdrSource(2_400_000, 100e6, sdr_factory=_Rtl)
    try:
        assert s.product == V4L
        assert s.hf_upconverter
        for name in ("15 m", "12 m", "11 m (PX)", "10 m", "20 m"):
            band = BANDS[name]
            mid = (band.start + band.end) / 2
            assert s.check_freq(mid + s.sample_rate / 8) == "", name
        assert rs.known_product(0) == V4L
    finally:
        s.close()


def test_product_listed_before_open_is_kept(monkeypatch):
    """Sem a função do handle (DLL antiga), vale a leitura feita ao listar, antes de abrir o dongle."""
    monkeypatch.setattr(rs, "library_info", lambda: {"blog": True, "name": "rtlsdr.dll"})
    monkeypatch.setattr(rs, "_PRODUCTS", {})
    monkeypatch.setattr(rs, "usb_product_of_open", lambda _sdr: "")
    opened = {"now": False}
    monkeypatch.setattr(rs, "usb_product", lambda _i: "" if opened["now"] else V4L)

    class Lib:
        def rtlsdr_get_device_count(self):
            return 1

        def rtlsdr_get_device_name(self, _i):
            return b"Generic RTL2832U OEM"
    monkeypatch.setattr(rs, "load_library", lambda kind=None: Lib())
    assert rs.list_devices() == ["0: Generic RTL2832U OEM"]

    def factory(i):
        opened["now"] = True
        return _Rtl(i)
    s = rs.RtlSdrSource(2_400_000, 100e6, sdr_factory=factory)
    try:
        assert s.product == V4L
        assert s.check_freq(21.3e6) == ""
    finally:
        s.close()


def test_generic_r820t_still_refuses_hf_without_direct_sampling(monkeypatch):
    """Dongle comum (sem V4/V4L) continua honesto: 15 m exige amostragem direta ou upconverter."""
    monkeypatch.setattr(rs, "library_info", lambda: {"blog": True, "name": "rtlsdr.dll"})
    monkeypatch.setattr(rs, "_PRODUCTS", {})
    monkeypatch.setattr(rs, "usb_product_of_open", lambda _sdr: "Realtek RTL2838UHIDIR")
    monkeypatch.setattr(rs, "usb_product", lambda _i: "")
    s = rs.RtlSdrSource(2_400_000, 100e6, sdr_factory=_Rtl)
    try:
        assert s.check_freq(21.3e6) != ""
        assert s.check_freq(100e6) == ""
    finally:
        s.close()


def test_band_keys_show_15m_and_10m_for_v4l_before_connecting(monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.ui.main_window import MainWindow

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(rs, "_PRODUCTS", {})
    w = MainWindow()
    try:
        w.cfg["direct_sampling"] = 0
        w.cfg["hf_direct_sampling_mode"] = 0
        w.cfg["device_name"] = "0: Generic RTL2832U OEM"
        w.cfg["device_product"] = ""
        w._refresh_band_keys()
        assert w.band_bar.buttons["15 m"].isHidden()  # R820T comum: sem HF abaixo de 24 MHz
        rs.remember_product(0, V4L)                 # lido ao listar/ligar o dongle
        w._refresh_band_keys()
        for name in ("15 m", "12 m", "11 m (PX)", "10 m"):
            assert not w.band_bar.buttons[name].isHidden(), name
        # Na próxima abertura do programa vale o modelo salvo da última conexão.
        rs._PRODUCTS.clear()
        w.cfg["device_product"] = V4L
        w._refresh_band_keys()
        assert not w.band_bar.buttons["15 m"].isHidden()
    finally:
        w.close()


def test_band_click_tunes_15m_and_10m_without_popup(monkeypatch, tmp_path, qt_lifecycle, blog_lib):
    from pt2vhf.ui import main_window as mw

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    shown = []
    monkeypatch.setattr(mw.QMessageBox, "show", lambda self: shown.append(self.text()))
    w = mw.MainWindow()
    src = rs.RtlSdrSource(2_400_000, 100e6, sdr_factory=_Rtl)
    try:
        w.engine.source = src
        w.cfg["hf_direct_sampling_mode"] = 2  # preferência antiga (Ramo Q) não pode atrapalhar o V4L
        for name in ("15 m", "10 m"):
            band = BANDS[name]
            assert w._band_unsupported(band) == "", name
            assert w._freq_supported((band.start + band.end) / 2), name
        assert shown == []
        assert src.direct_sampling == 0
    finally:
        w.engine.source = None
        src.close()
        w.close()
