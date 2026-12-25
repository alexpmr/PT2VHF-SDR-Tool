"""v1.0.20: gravar um período inteiro e reproduzir como se fosse ao vivo (sinais sintéticos)."""
import sys
import time
import wave

import numpy as np
import pytest

from pt2vhf import iq_session
from pt2vhf.dsp.receiver import Receiver
from pt2vhf.engine import Engine
from pt2vhf.iq_session import SessionReader, SessionRecorder, SessionWriter, save_timeshift
from pt2vhf.sources.sim_sources import WavIQSource
from pt2vhf.timeshift import TimeShiftBuffer

FS = 240_000
T0 = 1_790_000_000.0


def tone(freq, n, fs=FS, amp=0.5, start=0):
    return (amp * np.exp(2j * np.pi * freq * (start + np.arange(n)) / fs)).astype(np.complex64)


def fm(offset, audio_hz, n, fs=FS, amp=0.3):
    t = np.arange(n) / fs
    return (amp * np.exp(1j * (2 * np.pi * offset * t + 2500 / audio_hz * np.sin(2 * np.pi * audio_hz * t)))
            ).astype(np.complex64)


def peak_hz(audio, fs=48_000):
    a = np.concatenate(audio)
    a = a[len(a) // 3:]
    sp = np.abs(np.fft.rfft(a * np.hanning(len(a))))
    return np.fft.rfftfreq(len(a), 1 / fs)[int(np.argmax(sp[5:])) + 5]


@pytest.mark.parametrize("bits", [8, 16])
def test_session_roundtrip_is_a_standard_wav(tmp_path, bits):
    p = tmp_path / "s.wav"
    w = SessionWriter(p, FS, bits, {"app": "teste"})
    w.add_segment(T0, 145e6)
    a, b = tone(1000, 5000), tone(-3000, 7000)
    w.write(a)
    w.add_segment(T0 + 60, 433e6)
    w.write(b)
    w.close()
    with wave.open(str(p), "rb") as std:     # abre em qualquer programa
        assert (std.getnchannels(), std.getsampwidth(), std.getframerate(), std.getnframes()) == (
            2, bits // 8, FS, 12_000)
    r = SessionReader(p)
    assert r.meta["app"] == "teste" and r.samples == 12_000
    assert r.segments == [(0, T0, 145e6), (5000, T0 + 60, 433e6)]
    assert r.time_at(4999) == pytest.approx(T0 + 4999 / FS) and r.time_at(5000) == T0 + 60
    assert np.allclose(r.read(5000, 100), b[:100], atol=0.01)
    r.close()


@pytest.mark.skipif(sys.platform == "win32", reason="NTFS alocaria 4,5 GB de verdade")
def test_recording_over_4_gb_becomes_rf64_and_seeks(tmp_path):
    p = tmp_path / "grande.wav"
    w = SessionWriter(p, 2_400_000, 16)
    w.add_segment(T0, 145e6)
    skip = 1_150_000_000                     # 4,6 GB em arquivo esparso
    w.samples = skip
    w.f.seek(iq_session.DATA_OFFSET + skip * w.frame)
    x = tone(5000, 4096, 2_400_000)
    w.add_segment(T0 + 900, 146e6)
    w.write(x)
    w.close()
    assert p.stat().st_size > 2 ** 32
    with open(p, "rb") as f:
        assert f.read(4) == b"RF64"
    src = WavIQSource(str(p))
    assert src.total == skip + 4096 and src.center_freq == 145e6
    src.seek(skip)
    assert np.allclose(src._read_block(), x, atol=1e-3)
    assert src.reader.time_at(skip) == T0 + 900
    src.close()


def test_file_is_usable_if_the_program_dies(tmp_path):
    p = tmp_path / "s.wav"
    w = SessionWriter(p, FS)
    w.add_segment(T0, 145e6)
    w.write(tone(1000, 5000))
    w.flush()
    r = SessionReader(p)                     # sem close()
    assert r.samples == 5000 and r.segments == [(0, T0, 145e6)]
    r.close()
    w.close()


def test_thousands_of_center_changes(tmp_path):
    p = tmp_path / "s.wav"
    w = SessionWriter(p, FS, 8)
    for i in range(5000):                    # varredura longa: não cabe no espaço reservado
        w.add_segment(T0 + i, 100e6 + i * 1e5)
        w.write(np.zeros(16, np.complex64))
    w.flush()
    w.close()
    r = SessionReader(p)
    assert len(r.segments) == 5000 and r.samples == 80_000
    assert r.segments[4999] == (4999 * 16, T0 + 4999, 100e6 + 4999 * 1e5)
    r.close()
    with wave.open(str(p), "rb") as std:
        assert std.getnframes() == 80_000


def test_slow_disk_never_blocks_dsp_and_loss_is_marked(tmp_path, monkeypatch):
    real = SessionWriter.write
    monkeypatch.setattr(SessionWriter, "write", lambda self, iq: (time.sleep(0.05), real(self, iq)))
    rec = SessionRecorder(tmp_path / "s.wav", FS, max_blocks=3)
    t = time.perf_counter()
    for i in range(20):
        rec.feed(tone(0, 1000), 145e6, T0 + i)
    assert time.perf_counter() - t < 0.04
    time.sleep(0.3)
    rec.feed(tone(0, 1000), 145e6, T0 + 100)
    rec.close()
    r = SessionReader(tmp_path / "s.wav")
    assert rec.lost_blocks > 0 and r.meta["lost_blocks"] == rec.lost_blocks
    assert r.segments[-1][1] == T0 + 100 and len(r.segments) == 2
    r.close()


def test_full_disk_stops_and_keeps_what_was_recorded(tmp_path, monkeypatch):
    why = []
    monkeypatch.setattr(iq_session, "FLUSH_SECONDS", 0.0)
    rec = SessionRecorder(tmp_path / "s.wav", FS, on_stop=why.append)
    monkeypatch.setattr(rec, "_free", lambda: 10)
    rec.feed(tone(0, 1000), 145e6, T0)
    rec._thread.join(5)
    rec.close()
    assert why == ["disco quase cheio"]
    r = SessionReader(tmp_path / "s.wav")
    assert r.samples == 1000
    r.close()


class _Live:
    """Fonte ao vivo mínima, com troca de centro."""
    name, tunable, sample_rate, dropped, block_size = "teste", True, FS, 0, 12_000

    def __init__(self):
        self.center_freq = 145.5e6

    def set_center_freq(self, hz):
        self.center_freq = hz


def test_record_change_center_and_replay_with_other_mode(tmp_path):
    """Aceite sintético: centro muda no meio; no replay ouvem-se dois sinais, em FM e em USB."""
    e = Engine(None)
    e.source, e.rx = _Live(), Receiver(FS)
    e.hold_center = True
    p = e.start_iq_recording(str(tmp_path))
    n = 12_000 * 20                          # 1 s em cada centro
    first = fm(40_000, 1000, n) + tone(-50_000 + 1500, n, amp=0.2)
    second = fm(-30_000, 700, n)
    for part, center in ((first, 145.5e6), (second, 146.2e6)):
        e.source.center_freq = center
        for i in range(0, n, 12_000):
            e.process_block(part[i:i + 12_000])
    e.stop_iq_recording()

    src = WavIQSource(str(p), loop=False)
    assert [s[2] for s in src.reader.segments] == [145.5e6, 146.2e6]
    e = Engine(None)
    e.source, e.rx = src, Receiver(FS)
    got = []
    e.audio_tap = lambda a, raw: got.append(raw)

    def listen(pos, vfo, mode):
        got.clear()
        src.seek(pos)
        e.tune(vfo)
        e.rx.set_mode(mode)
        for _ in range(14):
            blk = src._read_block()
            src.center_freq = src._center_at(src._next - 1)
            src._jump_read, src._jump = src._jump_read or src._jump, False
            e.process_block(blk)
        return peak_hz(got)

    assert listen(0, 145.54e6, "NFM") == pytest.approx(1000, abs=5)
    assert listen(0, 145.45e6, "USB") == pytest.approx(1500, abs=5)
    assert listen(n, 146.17e6, "NFM") == pytest.approx(700, abs=5)
    assert not e.status["out_of_band"]
    # fora da faixa que o SDR recebia naquele trecho: silêncio, não outro sinal
    listen(n, 145.54e6, "NFM")
    assert e.status["out_of_band"] and not np.any(np.concatenate(got))
    src.close()


def _session(tmp_path, seconds=3):
    p = tmp_path / "s.wav"
    w = SessionWriter(p, FS)
    w.add_segment(T0, 145e6)
    w.write(tone(1000, FS * seconds))
    w.close()
    return p


def test_playback_seek_pause_and_end(tmp_path):
    src = WavIQSource(str(_session(tmp_path)), loop=False)
    src.start()
    try:
        assert src.read(2) is not None
        src.seek(2 * FS)
        blk = None
        while blk is None:
            blk = src.read(1)
        assert src.take_jump() and not src.take_jump()
        assert src.pos == 2 * FS + len(blk) and src.block_time == T0 + 2
        src.set_paused(True)
        while src.read(0.3) is not None:
            pass
        held = src.pos
        time.sleep(0.3)
        assert src.read(0.1) is None and src.pos == held and src._running
        src.set_paused(False)
        t = time.monotonic()
        while not src.paused and time.monotonic() - t < 5:
            src.read(0.2)
        assert src.paused and src._running   # no fim espera, em vez de derrubar o receptor
        src.set_paused(False)                # reproduzir de novo: volta ao início
        while (blk := src.read(1)) is None:
            pass
        assert src.pos == len(blk) and src.take_jump()
    finally:
        src.close()


def test_playback_runs_in_real_time(tmp_path):
    src = WavIQSource(str(_session(tmp_path, 1)), loop=False)
    src.start()
    t, n = time.monotonic(), 0
    while n < FS:
        blk = src.read(1)
        n += len(blk)
    assert 0.7 < time.monotonic() - t < 1.6
    src.close()


def test_timeshift_saved_with_centers_and_times(tmp_path):
    ts = TimeShiftBuffer(FS, 2)
    a, b = tone(1000, FS), tone(2000, FS // 2)
    ts.append(tone(0, FS), 144e6)            # cai fora do buffer em parte
    ts.append(a, 145e6)
    ts.append(b, 146e6)
    seconds = save_timeshift(ts, tmp_path / "b.wav", now=T0)
    assert seconds == 2.0
    r = SessionReader(tmp_path / "b.wav")
    assert [(s, c) for s, _t, c in r.segments] == [(0, 144e6), (FS // 2, 145e6), (3 * FS // 2, 146e6)]
    assert r.time_at(r.samples - 1) == pytest.approx(T0, abs=1e-3)
    assert np.allclose(r.read(FS // 2, 200), a[:200], atol=0.02)
    r.close()


def test_playback_bar_and_recording_from_window(monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.ui.main_window import MainWindow
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "cfg"))
    p = _session(tmp_path, 60)
    w = MainWindow()
    try:
        w.cfg["recordings_dir"] = str(tmp_path / "rec")
        assert w.playback.isHidden()
        w.open_iq_recording(str(p))
        assert w.engine.running and not w.playback.isHidden() and w.engine.vfo == 145e6
        src = w.engine.source
        w.playback.play.click()
        assert src.paused and w.playback.play.text() == "▶"
        w.playback.slider.setValue(5000)
        w.playback._seek()
        assert src.pos == 30 * FS and "0:00:30 / 0:01:00" in w.playback.label.text()
        w.playback.fwd.click()
        assert src.pos == 40 * FS
        w.playback.play.click()
        w.audio_panel.iq_bits.setCurrentIndex(1)
        w.audio_panel.rec_iq.setChecked(True)
        t = time.monotonic()
        while w.engine.iq_recorder.samples == 0 and time.monotonic() - t < 5:
            time.sleep(0.05)
        w._rec_status()
        assert "cabem mais" in w.audio_panel.rec_status.text()
        w.audio_panel.rec_iq.setChecked(False)
        out = list((tmp_path / "rec").glob("*_IQ.wav"))
        assert len(out) == 1
        r = SessionReader(out[0])
        # regravar um trecho preserva o horário original dele
        assert r.bits == 8 and T0 + 39 < r.segments[0][1] < T0 + 61
        r.close()
        w.stop_source()
        assert w.playback.isHidden()
    finally:
        w.close()
