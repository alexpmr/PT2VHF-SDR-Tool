"""v1.0.11: CAT bidirecional (rigctld e serial nativo) e fontes de áudio do computador/rádio."""
from __future__ import annotations

import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

import numpy as np
import pytest

from pt2vhf import cat
from pt2vhf.cat import (CatError, CatSync, IcomBackend, KenwoodBackend, RigctldBackend,
                        YaesuBackend, _bcd_le, _from_bcd_le)
from pt2vhf.decoders.afsk import afsk_modulate
from pt2vhf.decoders.ax25 import AX25Frame
from pt2vhf.dsp.receiver import AUDIO_RATE, Receiver
from pt2vhf.engine import Engine
from pt2vhf.sources.audio_source import SoundCardSource, StreamResampler


# ------------------------------------------------------------------ rádios falsos
class FakeTextRadio:
    """Kenwood/Yaesu: responde FA; e MD; como um rádio real."""

    def __init__(self, digits=11, yaesu=False, hz=14_074_000, mode="2"):
        self.digits, self.yaesu = digits, yaesu
        self.hz, self.mode = hz, mode
        self.sent: list[str] = []
        self.out = b""
        self.closed = False

    def write(self, data: bytes):
        for cmd in data.decode().split(";"):
            if not cmd:
                continue
            self.sent.append(cmd + ";")
            if cmd == "FA":
                self.out += f"FA{self.hz:0{self.digits}d};".encode()
            elif cmd.startswith("FA"):
                self.hz = int(cmd[2:])
            elif cmd in ("MD", "MD0"):
                self.out += (f"MD0{self.mode};" if self.yaesu else f"MD{self.mode};").encode()
            elif cmd.startswith("MD"):
                self.mode = cmd[-1]

    def read(self, n):
        chunk, self.out = self.out[:n], self.out[n:]
        return chunk

    def close(self):
        self.closed = True


class FakeIcom:
    """CI-V com eco no barramento (como no USB do IC-7300) e frame transceive espúrio."""

    def __init__(self, addr=0x94, hz=145_500_000, mode=0x05):
        self.addr, self.hz, self.mode = addr, hz, mode
        self.frames: list[bytes] = []
        self.out = b""

    def write(self, data: bytes):
        self.frames.append(data)
        self.out += data  # eco
        body = data[2:-1]
        to, frm, cmd, payload = body[0], body[1], body[2], body[3:]
        assert to == self.addr and frm == 0xE0
        # broadcast de outro rádio no barramento: deve ser ignorado
        self.out += bytes((0xFE, 0xFE, 0x00, self.addr, 0x00)) + _bcd_le(1_000_000) + b"\xFD"
        hdr = bytes((0xFE, 0xFE, 0xE0, self.addr))
        if cmd == 0x03:
            self.out += hdr + b"\x03" + _bcd_le(self.hz) + b"\xFD"
        elif cmd == 0x04:
            self.out += hdr + bytes((0x04, self.mode, 0x01)) + b"\xFD"
        elif cmd == 0x05:
            self.hz = _from_bcd_le(payload)
            self.out += hdr + b"\xFB\xFD"
        elif cmd == 0x06:
            self.mode = payload[0]
            self.out += hdr + b"\xFB\xFD"
        else:
            self.out += hdr + b"\xFA\xFD"

    def read(self, n):
        chunk, self.out = self.out[:n], self.out[n:]
        return chunk

    def close(self):
        pass


# ------------------------------------------------------------------ protocolos
def test_kenwood_read_and_write_11_digits():
    radio = FakeTextRadio()
    b = KenwoodBackend(radio)
    assert b.read() == (14_074_000.0, "USB")
    b.set_freq(7_100_000)
    assert b.set_mode("LSB") is True
    assert radio.sent[-2:] == ["FA00007100000;", "MD1;"]
    assert b.set_mode("WFM") is False  # sem equivalente: não envia nada
    assert b.read() == (7_100_000.0, "LSB")


def test_yaesu_9_digits_and_mode_table():
    radio = FakeTextRadio(digits=9, yaesu=True, hz=145_500_000, mode="4")
    b = YaesuBackend(radio)
    assert b.read() == (145_500_000.0, "NFM")
    b.set_freq(433_500_000)
    b.set_mode("USB")
    assert radio.sent[-2:] == ["FA433500000;", "MD02;"]
    with pytest.raises(CatError):
        b.set_freq(1_296_000_000)  # 10 dígitos não cabem no FA de 9


def test_text_backend_rejects_error_and_ignores_auto_information():
    radio = FakeTextRadio()
    b = KenwoodBackend(radio)
    radio.out = b"IF00014074000;"  # auto-informação antiga no buffer
    assert b.read()[0] == 14_074_000.0
    radio.write = lambda data: setattr(radio, "out", b"?;")
    with pytest.raises(CatError):
        b.read()


def test_icom_civ_with_echo_and_broadcast():
    radio = FakeIcom()
    b = IcomBackend(radio, 0x94)
    assert b.read() == (145_500_000.0, "NFM")
    b.set_freq(7_074_000)
    assert b.set_mode("USB")
    assert radio.hz == 7_074_000 and radio.mode == 0x01
    assert b.read() == (7_074_000.0, "USB")
    for frame in radio.frames:
        assert frame[:2] == b"\xFE\xFE" and frame[-1:] == b"\xFD"
        assert frame[4] in (0x03, 0x04, 0x05, 0x06)


def test_bcd_roundtrip():
    for hz in (0, 1, 7_074_000, 145_570_000, 1_296_123_456, 9_999_999_999):
        assert _from_bcd_le(_bcd_le(hz)) == hz
    with pytest.raises(CatError):
        _bcd_le(10_000_000_000)


def test_no_transmit_commands_anywhere():
    """Regressão de segurança: nenhum caminho de PTT/transmissão no CAT."""
    src = Path(cat.__file__).read_text(encoding="utf-8")
    code = "\n".join(re.sub(r"#.*", "", line) for line in src.splitlines())
    assert not re.search(r'["\'](TX|TX1|TX0|RX|KY)[;"\']', code)
    assert "0x1C" not in code.split('"""', 2)[2]
    assert KenwoodBackend.ALLOWED == ("FA", "MD")
    assert set(IcomBackend.ALLOWED) == {0x03, 0x04, 0x05, 0x06}
    with pytest.raises(CatError):
        KenwoodBackend(FakeTextRadio())._send("TX;")
    with pytest.raises(CatError):
        IcomBackend(FakeIcom())._frame(0x1C, b"\x00\x01")
    rig = Path(cat.__file__).with_name("rigctl.py").read_text(encoding="utf-8")
    assert '"T ' not in rig and "'T " not in rig


def test_serial_opens_with_rts_and_dtr_low(monkeypatch):
    serial = pytest.importorskip("serial")
    calls = []

    class FakeSerial:
        def __init__(self):
            self.__dict__["log"] = calls

        def __setattr__(self, name, value):
            calls.append((name, value))
            self.__dict__[name] = value

        def open(self):
            calls.append(("open", None))

    monkeypatch.setattr(serial, "Serial", FakeSerial)
    cat.open_serial("COM7", 19200)
    names = [c[0] for c in calls]
    assert names.index("rts") < names.index("open") and names.index("dtr") < names.index("open")
    assert ("rts", False) in calls and ("dtr", False) in calls
    assert ("rtscts", False) in calls and ("dsrdtr", False) in calls
    with pytest.raises(CatError):
        cat.open_serial("", 9600)


# ------------------------------------------------------------------ sincronização
class FakeBackend:
    def __init__(self, hz=145_500_000.0, mode="NFM"):
        self.hz, self.mode = hz, mode
        self.writes: list = []

    def read(self):
        return self.hz, self.mode

    def set_freq(self, hz):
        self.writes.append(("F", hz))
        self.hz = hz

    def set_mode(self, mode):
        if mode == "WFM":
            return False
        self.writes.append(("M", mode))
        self.mode = mode
        return True

    def close(self):
        pass


def _events(sync):
    out = []
    while not sync.events.empty():
        out.append(sync.events.get_nowait())
    return out


def _tunes(sync):
    return [e for e in _events(sync) if e[0] == "tune"]


def test_bidirectional_sync_radio_and_sdr():
    radio = FakeBackend()
    s = CatSync(lambda: radio, "both")
    s.update_sdr(145_570_000, "NFM")
    s.step(now=0.0)  # primeiro contato: o rádio manda
    assert _tunes(s) == [("tune", 145_500_000.0, "NFM")]
    s.update_sdr(145_500_000, "NFM")  # a UI aplicou
    s.step(now=0.5)
    assert radio.writes == [] and _tunes(s) == []
    # girou o dial do rádio
    radio.hz = 145_550_000.0
    s.step(now=1.0)
    assert _tunes(s) == [("tune", 145_550_000.0, "NFM")]
    # antes de a UI confirmar, o SDR ainda mostra o valor antigo: não pode voltar ao rádio
    s.step(now=1.2)
    assert radio.writes == []
    s.update_sdr(145_550_000, "NFM")
    s.step(now=1.4)
    # sintonizou no SDR (e mudou o modo)
    s.update_sdr(145_800_000, "USB")
    s.step(now=2.0)
    assert radio.writes == [("F", 145_800_000), ("M", "USB")]
    assert _tunes(s) == []
    # o eco do próprio comando na leitura seguinte não volta ao SDR
    s.step(now=2.5)
    assert _tunes(s) == [] and len(radio.writes) == 2


def test_radio_wins_when_both_change_and_pending_timeout():
    radio = FakeBackend()
    s = CatSync(lambda: radio, "both", pending_timeout=1.0)
    s.update_sdr(145_500_000, "NFM")
    s.step(now=0.0)
    _events(s)
    radio.hz = 146_000_000.0
    s.update_sdr(144_000_000, "NFM")
    s.step(now=1.0)
    assert _tunes(s) == [("tune", 146_000_000.0, "NFM")] and radio.writes == []
    # SDR recusou a sintonia (fora da faixa): após o prazo, aceita o estado do SDR sem enviar
    s.step(now=1.5)
    s.step(now=2.5)
    assert radio.writes == []


def test_one_way_directions():
    radio = FakeBackend()
    s = CatSync(lambda: radio, "radio_to_sdr")
    s.update_sdr(145_570_000, "NFM")
    s.step(now=0)
    s.update_sdr(146_000_000, "NFM")
    s.step(now=5)
    assert radio.writes == []  # nunca escreve no rádio
    radio2 = FakeBackend()
    s2 = CatSync(lambda: radio2, "sdr_to_radio", sync_mode=False)
    s2.update_sdr(145_570_000, "USB")
    s2.step(now=0)
    assert radio2.writes == [("F", 145_570_000)]  # sem modo
    radio2.hz = 7_000_000.0
    s2.step(now=1)
    assert _tunes(s2) == []  # nunca sintoniza o SDR


def test_unsupported_mode_does_not_loop():
    radio = FakeBackend(mode="NFM")
    s = CatSync(lambda: radio, "both")
    s.update_sdr(98_100_000, "WFM")
    s.step(now=0)
    _events(s)
    s.update_sdr(radio.hz, "NFM")
    s.step(now=1)
    s.update_sdr(98_100_000, "WFM")
    s.step(now=2)
    writes = list(radio.writes)
    for t in (3, 4, 5):
        s.step(now=t)
    assert radio.writes == writes and _tunes(s) == []


def test_manual_actions_and_thread_reconnects():
    radio = FakeBackend()
    attempts = []

    def factory():
        attempts.append(1)
        if len(attempts) == 1:
            raise CatError("porta ocupada")
        return radio

    s = CatSync(factory, "both", interval=0.1)
    s.update_sdr(7_100_000, "LSB")
    s.start()
    try:
        deadline = time.monotonic() + 6
        kinds = set()
        while time.monotonic() < deadline and "tune" not in kinds:
            time.sleep(0.05)
            kinds |= {e[0] for e in _events(s)}
        assert {"error", "status", "tune"} <= kinds
        s.update_sdr(radio.hz, radio.mode)
        s.update_sdr(7_200_000, "LSB")
        s.request("write")
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and ("F", 7_200_000) not in radio.writes:
            time.sleep(0.05)
        assert ("F", 7_200_000) in radio.writes
    finally:
        s.stop()
    assert not s.running


def _free_port():
    with socket.socket() as sk:
        sk.bind(("127.0.0.1", 0))
        return sk.getsockname()[1]


@pytest.mark.skipif(shutil.which("rigctld") is None, reason="Hamlib rigctld não instalado")
def test_bidirectional_with_hamlib_dummy_rig():
    """Integração com o rádio simulado do Hamlib (rigctld -m 1)."""
    port = _free_port()
    proc = subprocess.Popen(["rigctld", "-m", "1", "-T", "127.0.0.1", "-t", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        backend = None
        for _ in range(50):
            try:
                backend = RigctldBackend("127.0.0.1", port, timeout=1.0)
                backend.read()
                break
            except (OSError, CatError):
                time.sleep(0.1)
        assert backend is not None
        s = CatSync(lambda: backend, "both")
        s.update_sdr(145_570_000, "NFM")
        s.step(now=0)
        first = _tunes(s)
        assert first and first[0][0] == "tune"
        s.update_sdr(first[0][1], first[0][2] or "NFM")
        s.step(now=0.5)
        # SDR → rádio
        s.update_sdr(145_570_000, "NFM")
        s.step(now=1.0)
        assert backend.read() == (145_570_000.0, "NFM")
        # rádio → SDR (outro cliente mexe no "dial")
        RigctldBackend("127.0.0.1", port).set_freq(7_074_000)
        RigctldBackend("127.0.0.1", port).set_mode("USB")
        s.step(now=1.5)
        assert _tunes(s) == [("tune", 7_074_000.0, "USB")]
    finally:
        proc.terminate()
        proc.wait(timeout=5)


# ------------------------------------------------------------------ fontes de áudio
class FakeStream:
    def __init__(self, callback):
        self.callback = callback
        self.started = self.closed = False

    def start(self):
        self.started = True

    def stop(self):
        self.started = False

    def close(self):
        self.closed = True


def _peak_hz(x, fs):
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return np.argmax(spec) * fs / len(x)


def test_resampler_is_continuous_across_blocks():
    rng = np.random.default_rng(1)
    x = rng.normal(size=9600) + 1j * rng.normal(size=9600)
    for up, down in ((5, 1), (5, 2), (5, 4)):
        whole = StreamResampler(up, down).process(x)
        r = StreamResampler(up, down)
        parts = np.concatenate([r.process(x[i:i + 777]) for i in range(0, len(x), 777)])
        assert len(parts) == len(whole) == len(x) * up // down
        assert np.allclose(parts, whole, atol=1e-5)


def test_audio_af_passthrough_tone_and_aprs_decoding():
    src = SoundCardSource(None, "af", 48_000, 145.57e6, stream_factory=FakeStream)
    assert src.sample_rate == 240_000 and src.audio_passthrough and src.follows_vfo
    eng = Engine(audio=None)
    eng.source = src
    eng.rx = Receiver(src.sample_rate)
    eng.rx.passthrough = True
    eng.rx.set_mode("USB")  # modo do rádio: não deve demodular de novo
    eng.vfo = 7.074e6
    eng._retune(eng.vfo, force=True)
    assert src.center_freq == 7.074e6 and eng.rx.offset_hz == 0.0
    got = []
    eng.audio_tap = lambda audio, raw: got.append(raw.copy())
    t = np.arange(48_000) / 48_000
    tone = (0.3 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    for i in range(0, len(tone), 2048):
        eng.process_block(src.convert(tone[i:i + 2048]))
    raw = np.concatenate(got)[AUDIO_RATE // 4:]
    assert abs(_peak_hz(raw, AUDIO_RATE) - 1000) < 5
    assert 0.2 < np.max(np.abs(raw)) < 0.4  # amplitude preservada
    # espectro do waterfall: tom aparece em +1 kHz (lado positivo, sinal analítico)
    spec = eng.spectrum
    bins = np.fft.fftshift(np.fft.fftfreq(len(spec), 1 / 240_000))
    assert abs(bins[np.argmax(spec)] - 1000) < 120
    # APRS do áudio do rádio
    frame = AX25Frame("PY2RAD-9", "APRS", ["WIDE1-1"], b"!2332.55S/04638.07W>Radio fisico")
    afsk = afsk_modulate(frame, 48_000, 0.5).astype(np.float32)
    pad = np.zeros(4800, np.float32)
    sig = np.concatenate([pad, afsk, pad])
    for i in range(0, len(sig), 2048):
        eng.process_block(src.convert(sig[i:i + 2048]))
    events = []
    while not eng.events.empty():
        events.append(eng.events.get_nowait())
    pkts = [e[1] for e in events if e[0] == "aprs"]
    assert any(p.source == "PY2RAD-9" for p in pkts)
    assert eng.add_extra(7.08e6) is None  # sem receptores extras em áudio demodulado


def test_audio_iq_stereo_96k_keeps_offset():
    src = SoundCardSource(None, "iq", 96_000, 7.1e6, stream_factory=FakeStream)
    assert not src.audio_passthrough and not src.tunable
    n = 96_000 // 4
    t = np.arange(n) / 96_000
    stereo = np.stack([np.cos(2 * np.pi * 10_000 * t), np.sin(2 * np.pi * 10_000 * t)], 1) * 0.5
    iq = np.concatenate([src.convert(stereo[i:i + 2048]) for i in range(0, n, 2048)])
    assert abs(len(iq) - n * 240_000 / 96_000) <= 5
    seg = iq[4096:4096 + 16384]
    spec = np.abs(np.fft.fftshift(np.fft.fft(seg * np.hanning(len(seg)))))
    freqs = np.fft.fftshift(np.fft.fftfreq(len(seg), 1 / 240_000))
    assert abs(freqs[np.argmax(spec)] - 10_000) < 50
    with pytest.raises(Exception):
        SoundCardSource(None, "iq", 44_100, stream_factory=FakeStream)


def test_audio_source_thread_pushes_blocks():
    src = SoundCardSource(None, "af", 48_000, 0.0, stream_factory=FakeStream)
    src.start()
    try:
        assert src._stream.callback is not None
        for _ in range(12):
            src._callback(np.zeros((2048, 1), np.float32) + 0.01, 2048, None, None)
        blk = src.read(timeout=2.0)
        assert blk is not None and blk.dtype == np.complex64 and len(blk) >= src.block_size
    finally:
        src.close()
    assert src._stream.closed


# ------------------------------------------------------------------ interface
def _wait(app, cond, timeout=6.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.02)
    return False


@pytest.mark.skipif(shutil.which("rigctld") is None, reason="Hamlib rigctld não instalado")
def test_main_window_radio_source_bidirectional(tmp_path, monkeypatch, qt_lifecycle):
    """Fonte "Rádio físico": áudio da placa (falsa) + CAT bidirecional com rigctld dummy."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    from PySide6 import QtWidgets
    from pt2vhf.sources import audio_source
    from pt2vhf.sources.audio_source import RADIO_SOURCE
    from pt2vhf.ui.main_window import MainWindow
    from pt2vhf.ui.panels import SOURCES

    assert RADIO_SOURCE in SOURCES and audio_source.AUDIO_SOURCE in SOURCES
    monkeypatch.setattr(audio_source.SoundCardSource, "_open_portaudio", lambda self, cb: FakeStream(cb))
    port = _free_port()
    proc = subprocess.Popen(["rigctld", "-m", "1", "-T", "127.0.0.1", "-t", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    app = QtWidgets.QApplication.instance()
    w = MainWindow()
    w.show()
    try:
        rig = RigctldBackend("127.0.0.1", port, timeout=1.0)
        assert _wait(app, lambda: _try_read(rig))
        rig.set_freq(7_074_000)
        rig.set_mode("USB")
        p = w.rigctl_panel
        p.backend.setCurrentIndex(p.backend.findData("rigctld"))
        p.host.setText("127.0.0.1")
        p.host.editingFinished.emit()
        p.port.setValue(port)
        assert not p.host.isHidden() and p.serial_port.isHidden()
        rp = w.rx_panel
        rp.source.setCurrentText(RADIO_SOURCE)
        assert not rp.audio_rate.isHidden() and rp.audio_kind.isHidden()
        w.start_source(rp.source_options())
        assert w.engine.running and w.engine.rx.passthrough
        assert p.auto.isChecked() and p.direction.currentData() == "both"
        # rádio → SDR
        assert _wait(app, lambda: abs(w.engine.vfo - 7_074_000) < 1 and w.mode == "USB"), w.engine.vfo
        src = w.engine.source
        for _ in range(12):  # a placa de som entrega blocos (silêncio) continuamente
            src._callback(np.zeros((2048, 1), np.float32), 2048, None, None)
        assert _wait(app, lambda: src.center_freq == 7_074_000)
        # SDR → rádio
        w.tune(7_100_000)
        assert _wait(app, lambda: rig.read()[0] == 7_100_000), (p.status.text(), w.engine.vfo, p.sync.synced, p.sync._pending, p.sync._sdr, p.sync.last_radio)
        # girou o dial de novo
        rig.set_freq(14_074_000)
        assert _wait(app, lambda: abs(w.engine.vfo - 14_074_000) < 1)
        w.stop_source()
        assert not p.auto.isChecked() and p.sync is None  # sincronização ligada pela fonte é desfeita
        assert w.cfg["cat_backend"] == "rigctld" and w.cfg["cat_port"] == port
    finally:
        w.close()
        proc.terminate()
        proc.wait(timeout=5)


def _try_read(rig):
    try:
        rig.read()
        return True
    except (OSError, CatError):
        rig.client.close()
        return False


def test_cat_panel_serial_fields_and_legacy_migration(tmp_path, qt_lifecycle):
    from pt2vhf.config import Config
    from pt2vhf.ui.rigctl_panel import RigCtlPanel
    path = tmp_path / "config.json"
    path.write_text('{"cat_auto_sync": true}', encoding="utf-8")
    cfg = Config(path)
    assert cfg["cat_sync_enabled"] and cfg["cat_direction"] == "radio_to_sdr"
    cfg["cat_sync_enabled"] = False
    p = RigCtlPanel(cfg, lambda: (145.5e6, "NFM"))
    p.show()
    try:
        p.backend.setCurrentIndex(p.backend.findData("icom"))
        assert p.serial_port.isVisible() and p.civ.isVisible() and not p.host.isVisible()
        p.civ_model.setCurrentIndex(p.civ_model.findText("IC-705 (A4h)"))
        assert p.civ.value() == 0xA4 and cfg["cat_civ_address"] == 0xA4
        p.backend.setCurrentIndex(p.backend.findData("yaesu"))
        assert not p.civ.isVisible() and cfg["cat_backend"] == "yaesu"
    finally:
        p.stop()
        p.close()
