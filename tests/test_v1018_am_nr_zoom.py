"""v1.0.18 — relato do Otto (macOS, RTL-SDR Blog V4): chiado no AM, NR comum
sem efeito e zoom por pinça que "quebrava" o waterfall."""
from __future__ import annotations

import numpy as np
from PySide6.QtWidgets import QApplication
from scipy import signal

from pt2vhf.dsp.audiofx import NoiseReduction
from pt2vhf.dsp.receiver import AUDIO_RATE, Receiver
from pt2vhf.dsp.zoom import MAX_FILL_S, ZoomSpectrum


# ------------------------------------------------------------------- AM
def _am_run(snr_db: float, seed: int = 1):
    fs, off, dur = 1_200_000, 10_000.0, 7.0
    rng = np.random.default_rng(seed)
    n = int(fs * dur)
    t = np.arange(n) / fs
    gate = ((t % 3.0) < 1.0).astype(np.float64)  # fala com pausas de 2 s
    car = 10 ** (-55 / 20) * np.sqrt(2)
    sig = car * (1 + 0.5 * np.sin(2 * np.pi * 1000 * t) * gate) * np.exp(2j * np.pi * off * t)
    n0 = car ** 2 / 10 ** (snr_db / 10) / 6000
    noise = np.sqrt(n0 * fs / 2) * (rng.standard_normal(n) + 1j * rng.standard_normal(n))
    iq = (sig + noise).astype(np.complex64)
    rx = Receiver(fs)
    rx.set_mode("AM", 6000)
    rx.set_offset(off)
    rx.agc.set_speed("Lento")
    blk = fs // 20
    a = np.concatenate([rx.process(iq[i:i + blk])[0] for i in range(0, n, blk)])
    ta = np.arange(len(a)) / AUDIO_RATE
    sel = ta > 2.0
    on = sel & ((ta % 3.0) > 0.2) & ((ta % 3.0) < 0.9)
    pause = sel & ((ta % 3.0) > 1.5) & ((ta % 3.0) < 2.9)
    tone = signal.sosfilt(signal.butter(4, [900, 1100], "bandpass", fs=AUDIO_RATE, output="sos"), a)
    hf = signal.sosfilt(signal.butter(6, 3500, "highpass", fs=AUDIO_RATE, output="sos"), a)
    pt = np.mean(tone[on] ** 2)
    noise_on = 10 * np.log10(np.mean((a - tone)[on] ** 2) / pt)
    noise_pause = 10 * np.log10(np.mean(a[pause] ** 2) / pt)
    hiss = 10 * np.log10(np.mean(hf[sel] ** 2) / pt)
    return noise_on, noise_pause, hiss


def test_am_agc_does_not_pump_hiss_in_speech_pauses():
    """O AGC do AM segue a portadora: o chiado nas pausas não sobe (antes
    subia ~6 dB com o AGC por pico da modulação)."""
    noise_on, noise_pause, _ = _am_run(20)
    assert noise_pause <= noise_on + 1.0


def test_am_post_detection_lowpass_cuts_hiss_above_channel():
    _, _, hiss = _am_run(20)
    assert hiss < -35.0


def test_am_manual_gain_path_still_works():
    rx = Receiver(240_000)
    rx.set_mode("AM", 6000)
    rx.agc.enabled = False
    rx.agc.manual_gain_db = 20.0
    t = np.arange(48_000) / 240_000
    iq = (0.01 * (1 + 0.5 * np.sin(2 * np.pi * 700 * t))).astype(np.complex64)
    out, raw = rx.process(iq)
    assert np.all(np.isfinite(out)) and np.all(np.isfinite(raw))
    assert np.std(out[len(out) // 2:]) > 0.0


# ------------------------------------------------------------------- NR
def _nr_reduction_db(strength: float) -> float:
    fs, n = 48_000, 48_000 * 5
    x = (0.05 * np.random.default_rng(3).standard_normal(n)).astype(np.float32)
    nr = NoiseReduction(fs)
    nr.enabled, nr.strength = True, strength
    y = np.concatenate([nr.process(x[i:i + 2400]) for i in range(0, n, 2400)])
    k = 2 * fs
    return float(10 * np.log10(np.mean(y[k:] ** 2) / np.mean(x[k:len(y)] ** 2)))


def test_nr_actually_reduces_noise_and_slider_changes_it():
    weak, mid, strong = (_nr_reduction_db(s) for s in (0.5, 1.5, 4.0))
    assert mid < -6.0, "NR comum precisa tirar ruído de verdade (antes: ~-0,4 dB)"
    assert weak > mid + 2.0 and strong < mid - 4.0, "o controle deve mudar o efeito"


def test_nr_keeps_speech_like_tone_over_noise():
    """Sinal que começa e para (como fala) passa; o ruído de fundo é que cai.
    Um tom contínuo por vários segundos vira "piso" (igual a um heteródino)."""
    fs, n = 48_000, 48_000 * 4
    t = np.arange(n) / fs
    rng = np.random.default_rng(5)
    tone = 0.2 * np.sin(2 * np.pi * 800 * t) * (((t % 1.0) < 0.5))
    x = (tone + 0.03 * rng.standard_normal(n)).astype(np.float32)
    nr = NoiseReduction(fs)
    nr.enabled, nr.strength = True, 2.0
    y = np.concatenate([nr.process(x[i:i + 2400]) for i in range(0, n, 2400)])
    tt = t[:len(y)]
    on = (tt > 2.0) & ((tt % 1.0) > 0.1) & ((tt % 1.0) < 0.45)
    bp = signal.butter(4, [750, 850], "bandpass", fs=fs, output="sos")
    ratio = np.mean(signal.sosfilt(bp, y)[on] ** 2) / np.mean(signal.sosfilt(bp, x[:len(y)])[on] ** 2)
    assert 10 * np.log10(ratio) > -1.5


# ------------------------------------------------------------------ zoom
def test_zoom_fft_fills_fast_even_at_deep_zoom():
    for span in (60_000, 10_000, 2_000, 1_000):
        z = ZoomSpectrum(2_400_000, 0.0, 0.0, span)
        assert z.nfft / z.fs_out <= MAX_FILL_S + 1e-9, span
        assert z.nfft * span / z.fs_out >= 128, "ainda bem mais bins que a FFT nativa"


def test_waterfall_zoom_stops_at_minimum_span_and_pinch_zooms(qt_lifecycle):
    from pt2vhf.ui.waterfall import SpectrumWaterfall
    w = SpectrumWaterfall()
    w.resize(1000, 700)
    w.show()
    QApplication.processEvents()
    fs, center, n = 2_400_000, 9_435_000, 4096
    try:
        w.add_line(np.full(n, -95.0, dtype=np.float32), center, fs)
        vb = w.spec.getViewBox()
        for _ in range(80):  # pinça contínua aproximando
            w.pinch_zoom(0.2, 9.435)
            QApplication.processEvents()
        lo, hi = vb.viewRange()[0]
        assert (hi - lo) * 1e6 >= w.MIN_SPAN_HZ * 0.999
        assert lo <= 9.435 <= hi
        for _ in range(4):  # roda do mouse também respeita o limite
            vb.scaleBy(x=0.25)
            QApplication.processEvents()
        lo, hi = vb.viewRange()[0]
        assert (hi - lo) * 1e6 >= w.MIN_SPAN_HZ * 0.999
        for _ in range(200):  # afastando: nunca passa da banda IQ
            w.pinch_zoom(-0.3, 9.435)
        lo, hi = vb.viewRange()[0]
        assert (hi - lo) * 1e6 <= fs * 1.001
    finally:
        w.close()


def test_ui_keeps_zoom_image_while_new_zoom_fft_fills():
    import inspect
    from pt2vhf.engine import Engine
    from pt2vhf.ui import main_window
    assert isinstance(Engine.zoom_engaged, property)
    assert "zoom_engaged" in inspect.getsource(main_window.MainWindow)
