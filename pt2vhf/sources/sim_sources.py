"""Fontes sem hardware: simulador de banda (para demonstração/testes) e arquivo WAV IQ."""
from __future__ import annotations

import queue
import re
import threading
import time

import numpy as np

from ..decoders.afsk import afsk_modulate
from ..decoders.ax25 import AX25Frame
from ..iq_session import SessionError, SessionReader
from .base import IQSource, SourceError

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.",
    "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.",
    "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-",
    "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--", "Z": "--..", "0": "-----",
    "1": ".----", "2": "..---", "3": "...--", "4": "....-", "5": ".....", "6": "-....",
    "7": "--...", "8": "---..", "9": "----.", "/": "-..-.",
}


def morse_keying(text: str, wpm: float = 18) -> np.ndarray:
    """Sequência on/off com uma unidade (dit) por elemento."""
    units: list[int] = []
    for word in text.upper().split():
        for ch in word:
            for sym in MORSE.get(ch, ""):
                units += [1] * (1 if sym == "." else 3) + [0]
            units += [0, 0]
        units += [0] * 4
    return np.array(units + [0] * 20, np.float32)


class SimulatorSource(IQSource):
    """Gera uma banda sintética com sinais realistas (frequências absolutas).

    - 145.570 MHz NFM: pacotes APRS (AFSK1200) a cada 6 s
    - 145.430 MHz NFM: tons de voz com CTCSS 88.5 Hz e sequência DTMF
    - 145.800 MHz CW: baliza "CQ DE PT2VHF"
    - 145.650 MHz AM: tom de 1 kHz
    - 145.250 MHz USB: dois tons (700 + 1900 Hz)
    - 98.100 MHz WFM: emissora com acordes musicais
    """

    name = "Simulador"
    supports_gain = True
    gains_db = [0.0, 10.0, 20.0, 30.0, 40.0]

    def __init__(self, sample_rate: int = 1_200_000, center_freq: float = 145.5e6,
                 realtime: bool = True, noise_db: float = -60.0):
        super().__init__(sample_rate, center_freq)
        self.realtime = realtime
        self.noise_db = noise_db
        self._n = 0  # índice absoluto de amostras
        self._phases: dict[str, float] = {}
        self._rng = np.random.default_rng(1234)
        self.gain_db = 30.0
        self._aprs_frames = [
            AX25Frame("PY2SIM-9", "APRS", ["WIDE1-1", "WIDE2-1"],
                      b"!2332.55S/04638.07W>090/036/A=002500 PT2VHF SDR Tool - teste"),
            AX25Frame("PY2SIM-7", "RSS25U", ["WIDE1-1"], b"`JB#oXv>/Mic-E simulado"),
            AX25Frame("PY2WX", "APRS", ["WIDE2-1"],
                      b"!2330.00S/04640.00W_220/004g010t077r000p000h65b10150Estacao WX"),
            AX25Frame("PY2TLM", "APRS", [], b"T#123,199,000,255,073,123,01101001Telemetria"),
            AX25Frame("PY2ABC", "APRS", ["WIDE2-2"], b":PY2XYZ   :Ola, QSL? 73{01"),
        ]
        self._aprs_audio = [afsk_modulate(f, 48_000, 0.8) for f in self._aprs_frames]
        self._cw = morse_keying("CQ CQ DE PT2VHF PT2VHF K")
        dtmf = "1479#"
        self._dtmf_seq = dtmf

    def set_gain(self, db):
        self.gain_db = 30.0 if db is None else float(db)

    # ------------------------------------------------------------- geração
    def _fm(self, key, t, off, mod_hz_dev):
        """Sinal FM: mod_hz_dev é o desvio instantâneo em Hz (array)."""
        fs = self.sample_rate
        inc = 2 * np.pi * (off + mod_hz_dev) / fs
        ph = self._phases.get(key, 0.0) + np.cumsum(inc)
        self._phases[key] = float(ph[-1] % (2 * np.pi))
        return np.exp(1j * ph)

    def _carrier(self, key, off, n):
        fs = self.sample_rate
        w = 2 * np.pi * off / fs
        p0 = self._phases.get(key, 0.0)
        ph = p0 + w * np.arange(n)
        self._phases[key] = float((p0 + w * n) % (2 * np.pi))
        return np.exp(1j * ph)

    def generate(self, n: int) -> np.ndarray:
        fs = self.sample_rate
        t = (self._n + np.arange(n)) / fs
        self._n += n
        g = 10 ** ((self.gain_db - 30) / 20)
        nl = 10 ** (self.noise_db / 20) / np.sqrt(2)
        x = (self._rng.normal(0, nl, n) + 1j * self._rng.normal(0, nl, n)).astype(np.complex64)
        half = fs / 2 * 0.98

        def inside(f):
            return abs(f - self.center_freq) < half

        def off(f):
            return f - self.center_freq

        # APRS 145.570: um pacote a cada 6 s, alternando tipos
        f = 145.570e6
        if inside(f):
            period = 6.0
            slot = (t // period).astype(int)
            tin = t - slot * period
            k = int(slot[0]) % len(self._aprs_audio)
            aud = self._aprs_audio[k]
            idx = (tin * 48_000).astype(int)
            active = idx < len(aud)
            m = np.where(active, aud[np.minimum(idx, len(aud) - 1)], 0.0)
            sig = self._fm("aprs", t, off(f), 3000 * m)
            x += (0.05 * g * sig * active).astype(np.complex64)

        # Voz simulada 145.430 + CTCSS 88.5 + DTMF
        f = 145.430e6
        if inside(f):
            period = 10.0
            tin = t % period
            on = tin < 7.0
            melody = np.array([440, 523.25, 659.25, 587.33, 493.88, 392.0])
            fr = melody[(tin * 2).astype(int) % len(melody)]
            voice = 0.6 * np.sin(2 * np.pi * fr * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
            # DTMF entre 4 e 6.5 s
            lows = {"1": 697, "4": 770, "7": 852, "9": 852, "#": 941}
            highs = {"1": 1209, "4": 1209, "7": 1209, "9": 1477, "#": 1477}
            dt_idx = ((tin - 4.0) / 0.5).astype(int)
            dt_on = (tin >= 4.0) & (tin < 6.5) & (((tin - 4.0) % 0.5) < 0.3)
            fl = np.array([lows[c] for c in self._dtmf_seq])[np.clip(dt_idx, 0, 4)]
            fh = np.array([highs[c] for c in self._dtmf_seq])[np.clip(dt_idx, 0, 4)]
            dtmf = 0.4 * (np.sin(2 * np.pi * fl * t) + np.sin(2 * np.pi * fh * t))
            audio = np.where(dt_on, dtmf, np.where((tin >= 4.0) & (tin < 6.5), 0, voice))
            ctcss = 0.15 * np.sin(2 * np.pi * 88.5 * t)
            sig = self._fm("voice", t, off(f), 3000 * audio + 5000 * ctcss)
            x += (0.08 * g * sig * on).astype(np.complex64)

        # CW 145.800
        f = 145.800e6
        if inside(f):
            unit = 1.2 / 18
            idx = (t / unit).astype(int) % len(self._cw)
            key = self._cw[idx]
            x += (0.03 * g * key * self._carrier("cw", off(f), n)).astype(np.complex64)

        # AM 145.650
        f = 145.650e6
        if inside(f):
            env = 1 + 0.7 * np.sin(2 * np.pi * 1000 * t)
            x += (0.03 * g * env * self._carrier("am", off(f), n)).astype(np.complex64)

        # USB 145.250: dois tons
        f = 145.250e6
        if inside(f):
            a = self._carrier("usb1", off(f) + 700, n) + self._carrier("usb2", off(f) + 1900, n)
            x += (0.02 * g * a).astype(np.complex64)

        # WFM 98.1 MHz
        f = 98.1e6
        if inside(f):
            chord = sum(np.sin(2 * np.pi * h * t) for h in (261.6, 329.6, 392.0))
            mus = 0.3 * chord * (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t))
            sig = self._fm("wfm", t, off(f), 50_000 * mus)
            x += (0.2 * g * sig).astype(np.complex64)
        return x

    def _run(self):
        t0 = time.monotonic()
        produced = 0
        while self._running:
            blk = self.generate(self.block_size)
            produced += len(blk)
            self._push(blk)
            if self.realtime:
                ahead = produced / self.sample_rate - (time.monotonic() - t0)
                if ahead > 0:
                    time.sleep(ahead)


class WavIQSource(IQSource):
    """Reproduz gravações IQ (WAV, RF64 ou sessão PT2VHF) como se fossem ao vivo.

    `pos`/`total` são em amostras. A frequência central acompanha a que valia na gravação, bloco a
    bloco, e `take_jump()` avisa a thread de DSP que o sinal deixou de ser contínuo.
    """

    name = "Arquivo IQ"
    tunable = False
    is_playback = True

    def __init__(self, path: str, center_freq: float | None = None, loop: bool = True):
        try:
            self.reader = SessionReader(path)
        except (ValueError, OSError) as e:
            raise SourceError(f"Arquivo inválido: {e}") from e
        except SessionError as e:
            raise SourceError(str(e)) from e
        if self.reader.samples == 0:
            self.reader.close()
            raise SourceError("A gravação IQ está vazia.")
        self._center = center_freq
        if center_freq is None and not self.reader.segments:
            m = re.search(r"(\d{6,11})\s*Hz", path, re.IGNORECASE)
            self._center = float(m.group(1)) if m else 100e6
        super().__init__(self.reader.sample_rate, self._center_at(0))
        self.loop = loop
        self.path = path
        self.total = self.reader.samples
        self.pos = 0                  # posição do que está sendo ouvido
        self.block_time: float | None = self.reader.time_at(0)
        self.paused = False
        self._next = 0                # próxima amostra a ler do arquivo
        self._gen = 0                 # muda a cada salto: blocos antigos da fila são descartados
        self._jump = False
        self._jump_read = False
        self._cv = threading.Condition()

    def _center_at(self, pos: int) -> float:
        if self._center is not None or not self.reader.segments:
            return self._center if self._center is not None else 100e6
        return self.reader.segments[self.reader.segment_index(pos)][2]

    def check_freq(self, hz):
        half = self.sample_rate / 2
        if self.center_freq - half <= hz <= self.center_freq + half:
            return ""
        return "Arquivo IQ: frequência fora da largura gravada; fonte não sintonizável."

    # ---- controles (qualquer thread)
    def seek(self, pos: int):
        with self._cv:
            self._next = self.pos = max(0, min(int(pos), self.total - 1))
            self.block_time = self.reader.time_at(self.pos)
            self._gen += 1
            self._jump = True
            self._cv.notify_all()

    def set_paused(self, on: bool):
        with self._cv:
            if not on and self._next >= self.total:
                self._next = self.pos = 0
                self._gen += 1
                self._jump = True
            self.paused = bool(on)
            self._cv.notify_all()

    def take_jump(self) -> bool:
        """True uma vez depois de cada salto (chamado pela thread de DSP, após `read`)."""
        jump, self._jump_read = self._jump_read, False
        return jump

    # ---- leitura
    def _read_block(self):
        """Próximo bloco, sem atravessar uma mudança de centro ou de horário."""
        if self._next >= self.total:
            if not self.loop:
                return None
            self._next, self._jump = 0, True
        n = self.block_size
        segs = self.reader.segments
        if segs:
            i = self.reader.segment_index(self._next)
            if i + 1 < len(segs):
                n = min(n, segs[i + 1][0] - self._next)
        blk = self.reader.read(self._next, n)
        if len(blk) == 0:             # arquivo truncado
            self._next = self.total
            return None
        self._next += len(blk)
        return blk

    def _run(self):
        t0, produced, gen = time.monotonic(), 0, self._gen
        while self._running:
            with self._cv:
                if self.paused:
                    self._cv.wait(0.2)
                    t0, produced = time.monotonic(), 0
                    continue
                if gen != self._gen:
                    gen, t0, produced = self._gen, time.monotonic(), 0
                try:
                    blk = self._read_block()
                except (OSError, ValueError):   # unidade removida, por exemplo
                    break
                if blk is None:
                    self.paused = True          # chegou ao fim: espera um salto ou "reproduzir"
                    continue
                item = (gen, self._next - len(blk), self._jump, blk)
                self._jump = False
            while self._running and gen == self._gen:
                try:
                    self._q.put(item, timeout=0.2)
                    break
                except queue.Full:
                    continue
            produced += len(blk)
            ahead = produced / self.sample_rate - (time.monotonic() - t0)
            if ahead > 0:
                with self._cv:
                    if gen == self._gen and not self.paused:
                        self._cv.wait(ahead)
            elif ahead < -1.0:                  # o computador não acompanhou: não tenta recuperar
                t0, produced = time.monotonic(), 0
        self._running = False

    def read(self, timeout: float = 0.5):
        try:
            gen, pos, jump, blk = self._q.get(timeout=timeout)
        except queue.Empty:
            return None
        with self._cv:
            if gen != self._gen:
                return None
            self.pos = pos + len(blk)
            self.center_freq = self._center_at(pos)
            self.block_time = self.reader.time_at(pos)
            self._jump_read = self._jump_read or jump
        return blk

    def close(self):
        with self._cv:
            self._running = False
            self._cv.notify_all()
        super().close()
        self.reader.close()
