"""Processamento de áudio: equalizador, redução de ruído, notch, filtros de tom."""
from __future__ import annotations

import numpy as np
from scipy import signal

from .filters import SOSFilter

EQ_BANDS_HZ = [100, 200, 400, 800, 1600, 3200, 6400, 12000]

EQ_PRESETS = {
    "Plano": [0, 0, 0, 0, 0, 0, 0, 0],
    "Voz (SSB/FM)": [-12, -6, 0, 3, 4, 3, -3, -12],
    "Voz clara": [-6, -3, 0, 2, 4, 5, 2, -6],
    "Graves": [6, 4, 2, 0, 0, 0, 0, 0],
    "Música (WFM)": [4, 2, 0, -1, 0, 1, 3, 4],
    "Telefonia": [-20, -10, 0, 0, 2, 0, -10, -20],
}


def peaking_sos(fs: float, f0: float, gain_db: float, q: float = 1.1) -> np.ndarray:
    """Biquad 'peaking EQ' (RBJ cookbook) como uma seção SOS."""
    a = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / fs
    alpha = np.sin(w0) / (2 * q)
    b = np.array([1 + alpha * a, -2 * np.cos(w0), 1 - alpha * a])
    aa = np.array([1 + alpha / a, -2 * np.cos(w0), 1 - alpha / a])
    return np.concatenate((b / aa[0], aa / aa[0]))[None, :]


class Equalizer:
    def __init__(self, sample_rate: float):
        self.sample_rate = sample_rate
        self.enabled = False
        self.gains = [0.0] * len(EQ_BANDS_HZ)
        self._filter: SOSFilter | None = None
        self._rebuild()

    def set_gains(self, gains):
        self.gains = [float(g) for g in gains]
        self._rebuild()

    def _rebuild(self):
        secs = [peaking_sos(self.sample_rate, f, g)
                for f, g in zip(EQ_BANDS_HZ, self.gains)
                if abs(g) > 0.05 and f < self.sample_rate / 2.2]
        self._filter = SOSFilter(np.vstack(secs)) if secs else None

    def process(self, x: np.ndarray) -> np.ndarray:
        if not self.enabled or self._filter is None:
            return x
        return self._filter.process(x)


class Notch:
    """Filtro notch manual (remove portadora/heteródino)."""

    def __init__(self, sample_rate: float):
        self.sample_rate = sample_rate
        self.enabled = False
        self.freq = 1000.0
        self.q = 15.0
        self._f = None
        self._build()

    def set_freq(self, f: float):
        self.freq = float(f)
        self._build()

    def _build(self):
        f = min(max(self.freq, 20.0), self.sample_rate / 2.2)
        b, a = signal.iirnotch(f, self.q, self.sample_rate)
        self._f = SOSFilter(signal.tf2sos(b, a))

    def process(self, x):
        return self._f.process(x) if self.enabled else x


class ToneFilters:
    """Passa-altas (remove sub-tom CTCSS < 300 Hz) e passa-baixas de áudio."""

    def __init__(self, sample_rate: float):
        self.sample_rate = sample_rate
        self.highpass_enabled = False
        self.lowpass_hz = 0.0
        self._hp = SOSFilter(signal.butter(6, 300, "highpass", fs=sample_rate, output="sos"))
        self._lp = None

    def set_lowpass(self, hz: float):
        self.lowpass_hz = float(hz)
        if hz and hz < self.sample_rate / 2.1:
            self._lp = SOSFilter(signal.butter(6, hz, "lowpass", fs=self.sample_rate, output="sos"))
        else:
            self._lp = None

    def process(self, x):
        if self.highpass_enabled:
            x = self._hp.process(x)
        if self._lp is not None:
            x = self._lp.process(x)
        return x


class NoiseReduction:
    """Redução de ruído por subtração espectral (STFT com overlap-add).

    O piso de ruído de cada bin vem do mínimo do periodograma suavizado
    (minimum statistics simplificado), com correção do viés: o mínimo de uma
    estimativa ruidosa fica bem abaixo da média do ruído, e sem a correção o
    ganho espectral ficava em ~1 e o controle NR não mudava nada no som.

    ``strength`` (0,5 a 4) controla a sobre-subtração e a atenuação máxima
    (de ~-8 dB a ~-20 dB por bin). Latência = 1 quadro (~10 ms a 48 kHz).
    Um tom que fica parado por vários segundos é tratado como piso (como um
    heteródino); fala e música, que começam e param, passam.
    """

    SMOOTH = 0.8           # suavização temporal do periodograma
    RISE_DB_PER_S = 4.0    # quanto o piso pode subir por segundo
    BIAS = 2.6             # mínimo do periodograma suavizado -> média do ruído

    def __init__(self, sample_rate: float, frame: int = 512):
        self.sample_rate = sample_rate
        self.enabled = False
        self.strength = 1.5  # sobre-subtração
        self.frame = frame
        self.hop = frame // 2
        self.win = np.sqrt(signal.windows.hann(frame, sym=False)).astype(np.float32)
        frames_per_s = sample_rate / self.hop
        self._rise = 10 ** (self.RISE_DB_PER_S / 10 / frames_per_s)
        self._reset()

    def _reset(self):
        self._in = np.zeros(0, np.float32)
        self._ola = np.zeros(self.frame, np.float32)
        self._smooth = None
        self._min = None
        self._gain_prev = None

    @property
    def floor_gain(self) -> float:
        """Ganho mínimo por bin: mais forte = mais atenuação do ruído."""
        s = min(max(float(self.strength), 0.3), 5.0)
        return float(10 ** (-(5.0 + 3.5 * s) / 20))

    def process(self, x: np.ndarray) -> np.ndarray:
        if not self.enabled:
            if self._smooth is not None or len(self._in):
                self._reset()
            return x
        buf = np.concatenate((self._in, x.astype(np.float32)))
        out = []
        pos = 0
        floor = self.floor_gain
        over = max(float(self.strength), 0.1)
        while pos + self.frame <= len(buf):
            fr = buf[pos:pos + self.frame] * self.win
            spec = np.fft.rfft(fr)
            mag2 = (spec.real ** 2 + spec.imag ** 2).astype(np.float64)
            if self._smooth is None:
                self._smooth = mag2.copy()
                self._min = mag2.copy()
                self._gain_prev = np.ones_like(mag2)
            self._smooth = self.SMOOTH * self._smooth + (1 - self.SMOOTH) * mag2
            # mínimo seguido: cai na hora, sobe devagar (acompanha mudança de piso)
            self._min = np.minimum(self._min * self._rise + 1e-20, self._smooth)
            noise = self.BIAS * self._min
            # subtração espectral sobre a potência suavizada (menos 'ruído musical')
            ref = 0.5 * self._smooth + 0.5 * mag2
            g = 1.0 - over * noise / (ref + 1e-20)
            g = np.sqrt(np.clip(g, floor * floor, 1.0))
            g = 0.5 * g + 0.5 * self._gain_prev
            self._gain_prev = g
            y = np.fft.irfft(spec * g, self.frame).astype(np.float32) * self.win
            self._ola += y
            out.append(self._ola[:self.hop].copy())
            self._ola = np.concatenate((self._ola[self.hop:], np.zeros(self.hop, np.float32)))
            pos += self.hop
        self._in = buf[pos:]
        if not out:
            return np.zeros(0, np.float32)
        return np.concatenate(out)


def soft_limiter(x: np.ndarray, threshold: float = 0.9) -> np.ndarray:
    """Limitador suave (tanh) para evitar clipping na placa de som."""
    return (np.tanh(x / threshold) * threshold).astype(np.float32)
