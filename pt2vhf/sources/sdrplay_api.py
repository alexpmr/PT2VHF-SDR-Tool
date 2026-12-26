"""Receptores SDRplay RSP falando direto com a API oficial 3.x (sdrplay_api).

A biblioteca e o serviço são instalados pelo usuário com o instalador da SDRplay;
nada da SDRplay é distribuído aqui. As estruturas seguem o documento público
"SDRplay API Specification" (v3.15) e só os campos usados são alterados: o resto
fica com o padrão que a própria API devolve em GetDeviceParams.

Só recepção. Um RSPduo é usado como um receptor simples, no sintonizador A.
"""
from __future__ import annotations

import ctypes as C
import logging
import os
import sys
import threading
import time
from dataclasses import dataclass, field

import numpy as np

from .base import IQSource, SourceError

log = logging.getLogger(__name__)

DRIVER = "sdrplay_api"
MODELS = {1: "RSP1", 2: "RSP2", 3: "RSPduo", 4: "RSPdx", 6: "RSP1B", 7: "RSPdx-R2", 255: "RSP1A"}
RSPDUO = 3
MAX_DEVICES = 16
CALL_TIMEOUT_S = 6.0  # o serviço travado não pode congelar a janela

# sdrplay_api_ErrT usados
OK, GAIN_ERROR, RF_ERROR, NOT_RESPONDING, BAD_VERSION = 0, 4, 5, 14, 24
# sdrplay_api_ReasonForUpdateT
UPD_PPM, UPD_GAIN, UPD_FREQ, UPD_AGC, UPD_OVERLOAD_ACK = 0x2, 0x8000, 0x20000, 0x1000000, 0x4000000
# sdrplay_api_EventT
EV_OVERLOAD, EV_REMOVED, EV_FAILURE = 1, 2, 4
TUNER_A, MODE_SINGLE, MODE_MASTER = 1, 1, 4
AGC_OFF, AGC_50HZ = 0, 2

u8, i32, u32, f64 = C.c_ubyte, C.c_int, C.c_uint, C.c_double


def _struct(name, *fields):
    return type(name, (C.Structure,), {"_fields_": list(fields)})


Device = _struct("Device", ("SerNo", C.c_char * 64), ("hwVer", u8), ("tuner", i32), ("rspDuoMode", i32),
                 ("valid", u8), ("rspDuoSampleFreq", f64), ("dev", C.c_void_p))
FsFreq = _struct("FsFreq", ("fsHz", f64), ("syncUpdate", u8), ("reCal", u8))
SyncUpdate = _struct("SyncUpdate", ("sampleNum", u32), ("period", u32))
ResetFlags = _struct("ResetFlags", ("gain", u8), ("rf", u8), ("fs", u8))
# Os parâmetros próprios de cada modelo vêm depois de samplesPerPkt e não são tocados.
DevParams = _struct("DevParams", ("ppm", f64), ("fsFreq", FsFreq), ("syncUpdate", SyncUpdate),
                    ("resetFlags", ResetFlags), ("mode", i32), ("samplesPerPkt", u32))
GainValues = _struct("GainValues", ("curr", C.c_float), ("max", C.c_float), ("min", C.c_float))
Gain = _struct("Gain", ("gRdB", i32), ("LNAstate", u8), ("syncUpdate", u8), ("minGr", i32),
               ("gainVals", GainValues))
RfFreq = _struct("RfFreq", ("rfHz", f64), ("syncUpdate", u8))
DcTuner = _struct("DcTuner", ("dcCal", u8), ("speedUp", u8), ("trackTime", i32), ("refreshRateTime", i32))
TunerParams = _struct("TunerParams", ("bwType", i32), ("ifType", i32), ("loMode", i32), ("gain", Gain),
                      ("rfFreq", RfFreq), ("dcOffsetTuner", DcTuner))
DcOffset = _struct("DcOffset", ("DCenable", u8), ("IQenable", u8))
Decimation = _struct("Decimation", ("enable", u8), ("decimationFactor", u8), ("wideBandSignal", u8))
Agc = _struct("Agc", ("enable", i32), ("setPoint_dBfs", i32), ("attack_ms", C.c_ushort),
              ("decay_ms", C.c_ushort), ("decay_delay_ms", C.c_ushort), ("decay_threshold_dB", C.c_ushort),
              ("syncUpdate", i32))
ControlParams = _struct("ControlParams", ("dcOffset", DcOffset), ("decimation", Decimation), ("agc", Agc),
                        ("adsbMode", i32))
RxChannel = _struct("RxChannel", ("tuner", TunerParams), ("ctrl", ControlParams))
DeviceParams = _struct("DeviceParams", ("devParams", C.POINTER(DevParams)),
                       ("rxChannelA", C.POINTER(RxChannel)), ("rxChannelB", C.POINTER(RxChannel)))

StreamCb = C.CFUNCTYPE(None, C.c_void_p, C.c_void_p, C.c_void_p, u32, u32, C.c_void_p)
EventCb = C.CFUNCTYPE(None, i32, i32, C.c_void_p, C.c_void_p)
Callbacks = _struct("Callbacks", ("StreamA", StreamCb), ("StreamB", StreamCb), ("Event", EventCb))

PROTOTYPES = {
    "Open": (), "Close": (), "LockDeviceApi": (), "UnlockDeviceApi": (),
    "ApiVersion": (C.POINTER(C.c_float),),
    "GetDevices": (C.POINTER(Device), C.POINTER(u32), u32),
    "SelectDevice": (C.POINTER(Device),), "ReleaseDevice": (C.POINTER(Device),),
    "GetDeviceParams": (C.c_void_p, C.POINTER(C.POINTER(DeviceParams))),
    "Init": (C.c_void_p, C.POINTER(Callbacks), C.c_void_p), "Uninit": (C.c_void_p,),
    "Update": (C.c_void_p, i32, u32, u32),
}


class SdrplayError(SourceError):
    """Falha com a causa separada em `state`: no_api, service, version, no_device, busy ou error."""

    def __init__(self, state: str, message: str):
        super().__init__(message)
        self.state = state


@dataclass
class Probe:
    """O que foi encontrado neste computador."""
    state: str  # ok, no_api, service, version, no_device ou error
    detail: str = ""
    version: str = ""
    devices: list = field(default_factory=list)  # [(número de série, modelo)]


def library_paths() -> list[str]:
    """Lugares em que o instalador oficial põe a biblioteca, conforme o manual da API."""
    if sys.platform == "win32":
        arch = "x64" if C.sizeof(C.c_void_p) == 8 else "x86"
        roots = []
        import winreg
        for key in (r"SOFTWARE\SDRplay\Service\API", r"SOFTWARE\WOW6432Node\SDRplay\Service\API"):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
                    roots.append(str(winreg.QueryValueEx(k, "Install_Dir")[0]))
            except OSError:
                pass
        roots.append(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "SDRplay", "API"))
        paths = [os.path.join(r, arch, "sdrplay_api.dll") for r in roots]
    else:
        names = (("libsdrplay_api.so", "libsdrplay_api.dylib", "libsdrplay_api.so.3")
                 if sys.platform == "darwin" else ("libsdrplay_api.so.3", "libsdrplay_api.so"))
        paths = [os.path.join(d, n) for d in ("/usr/local/lib", "/usr/lib") for n in names]
    return [p for p in dict.fromkeys(paths) if os.path.isfile(p)]


class _Api:
    """Uma sessão da API por processo: Open/Close são contados entre busca e recepção."""

    def __init__(self):
        self.lib = None
        self.version = ""
        self.users = 0
        self.lock = threading.RLock()
        self.streaming: Probe | None = None  # resposta da busca enquanto um RSP está em uso aqui

    def _load(self):
        if self.lib is not None:
            return
        paths = library_paths()
        if not paths:
            raise SdrplayError("no_api", "A API da SDRplay não está instalada neste computador.")
        problem = ""
        for path in paths:
            try:
                lib = C.CDLL(path)
                for name, args in PROTOTYPES.items():
                    fn = getattr(lib, "sdrplay_api_" + name)
                    fn.argtypes, fn.restype = args, i32
                lib.sdrplay_api_GetErrorString.argtypes = (i32,)
                lib.sdrplay_api_GetErrorString.restype = C.c_char_p
            except (OSError, AttributeError) as e:
                problem = f"{path}: {e}"
                continue
            self.lib = lib
            return
        raise SdrplayError("error", f"A biblioteca da SDRplay não abriu: {problem}")

    def text(self, err: int) -> str:
        raw = self.lib.sdrplay_api_GetErrorString(err) if self.lib else None
        return raw.decode("utf-8", "replace") if raw else str(err)

    def call(self, name: str, *args):
        err = getattr(self.lib, "sdrplay_api_" + name)(*args)
        if err == OK:
            return
        if err == NOT_RESPONDING:
            raise SdrplayError("service", "O serviço da SDRplay não está respondendo.")
        if err == BAD_VERSION:
            raise SdrplayError("version", "A biblioteca e o serviço da SDRplay são de versões diferentes.")
        raise SdrplayError("error", f"API SDRplay ({name}): {self.text(err)}")

    def acquire(self):
        with self.lock:
            self._load()
            if not self.users:
                try:
                    self.call("Open")
                except SdrplayError as e:  # Open falha quando o serviço está parado
                    raise SdrplayError("service", "O serviço da SDRplay não está respondendo.") from e
                try:
                    ver = C.c_float()
                    self.call("ApiVersion", C.byref(ver))
                    self.version = f"{ver.value:.2f}"
                    if not 3.0 <= ver.value < 4.0:
                        raise SdrplayError("version", f"A API da SDRplay instalada é a {self.version}; "
                                                      "é preciso a versão 3.")
                except SdrplayError:
                    self.lib.sdrplay_api_Close()
                    raise
            self.users += 1

    def release(self):
        with self.lock:
            self.users -= 1
            if not self.users:
                self.lib.sdrplay_api_Close()

    def devices(self) -> list:
        found, n = (Device * MAX_DEVICES)(), u32(0)
        self.call("GetDevices", found, C.byref(n), MAX_DEVICES)
        return list(found[:min(n.value, MAX_DEVICES)])


_api = _Api()
_worker: threading.Thread | None = None


def _guarded(fn, late=None):
    """Executa fn fora da thread da janela e desiste se o serviço da SDRplay travar."""
    global _worker
    stuck = SdrplayError("service", "O serviço da SDRplay não está respondendo.")
    if _worker is not None and _worker.is_alive():
        raise stuck
    out: dict = {}
    gate = threading.Lock()

    def run():
        try:
            value = fn()
        except BaseException as e:  # noqa: BLE001 - reerguida em quem chamou
            out["error"] = e
            return
        with gate:
            out["value"] = value
            abandoned = out.get("abandoned")
        if abandoned and late is not None:
            late(value)

    worker = threading.Thread(target=run, daemon=True, name="sdrplay-api")
    worker.start()
    worker.join(CALL_TIMEOUT_S)
    with gate:
        if worker.is_alive() and "value" not in out:
            out["abandoned"] = True
            _worker = worker
            raise stuck
    if "error" in out:
        raise out["error"]
    return out["value"]


def _serial(device) -> str:
    return device.SerNo.decode("ascii", "replace").strip()


def _model(device) -> str:
    return MODELS.get(device.hwVer, "RSP")


def probe() -> Probe:
    """Procura os RSP pela API. Nunca lança exceção nem altera driver."""
    if _api.streaming is not None:
        return _api.streaming

    def search():
        _api.acquire()
        try:
            _api.call("LockDeviceApi")
            try:
                return [(_serial(d), _model(d)) for d in _api.devices()], _api.version
            finally:
                _api.lib.sdrplay_api_UnlockDeviceApi()
        finally:
            _api.release()

    try:
        devices, version = _guarded(search)
    except SdrplayError as e:
        return Probe(e.state, str(e))
    except Exception as e:  # noqa: BLE001 - diagnóstico: qualquer falha vira texto
        return Probe("error", str(e))
    return Probe("ok" if devices else "no_device", version=version, devices=devices)


def plan_rate(rate: int) -> tuple[float, int]:
    """(taxa do conversor, decimação): o conversor do RSP trabalha a partir de 2 MS/s."""
    for factor in (1, 2, 4, 8, 16, 32):
        if rate * factor >= 2_000_000:
            return float(rate * factor), factor
    raise SourceError(f"SDRplay: {rate} S/s está abaixo do mínimo.")


def plan_bandwidth(rate: int) -> int:
    """Maior filtro de FI (kHz) que cabe na taxa entregue."""
    return max((bw for bw in (200, 300, 600, 1536, 5000, 6000, 7000, 8000) if bw * 1000 <= rate), default=200)


GAIN_TOP_DB = 50.0


def plan_gain(db: float, hw_ver: int) -> tuple[int, int]:
    """Posição do controle (0 a 50) para (redução de FI em dB, estado do LNA).

    Os estados 0 a 3 existem em todos os modelos e faixas. No RSP1 o estado 2
    reduz menos que o 1 abaixo de 420 MHz, então ele fica de fora.
    """
    share = min(max(float(db) / GAIN_TOP_DB, 0.0), 1.0)
    states = (3, 1, 0) if hw_ver == 1 else (3, 2, 1, 0)
    return round(59 - 39 * share), states[min(int(share * len(states)), len(states) - 1)]


class SdrplaySource(IQSource):
    """RSP pela API oficial, em FI zero. As amostras chegam numa thread da própria API."""

    name = "SDRplay"
    supports_gain = True
    supports_ppm = True
    gains_db = [float(g) for g in range(0, int(GAIN_TOP_DB) + 1)]
    STALL_S = 3.0

    def __init__(self, sample_rate: int, center_freq: float, serial: str = "", gain=None, ppm: int = 0):
        super().__init__(sample_rate, center_freq)
        problem = self.check_freq(center_freq)
        if problem:
            raise SourceError(problem)
        self._adc, self._factor = plan_rate(self.sample_rate)
        self._cmd = threading.Lock()
        self._device = None
        self._open = False
        self._messages: list[str] = []
        self._last_block = 0.0
        self._stalled = False
        self._fill = 0
        self._i = np.empty(self.block_size, np.int16)
        self._q_ch = np.empty(self.block_size, np.int16)
        # As referências precisam viver enquanto a API puder chamar.
        self._callbacks = Callbacks(StreamCb(self._on_samples), StreamCb(lambda *_: None), EventCb(self._on_event))
        _guarded(lambda: self._connect(serial.strip(), gain, ppm), late=lambda _v: self._disconnect())
        self.tuner = _model(self._device)
        _api.streaming = Probe("ok", version=_api.version, devices=[(_serial(self._device), self.tuner)])

    # ------------------------------------------------------------ abrir e fechar
    def _connect(self, serial, gain, ppm):
        _api.acquire()
        try:
            _api.call("LockDeviceApi")
            try:
                devices = _api.devices()
                device = next((d for d in devices if not serial or _serial(d) == serial), None)
                if device is None and devices:
                    device = devices[0]  # o receptor salvo foi trocado por outro
                if device is None:
                    raise SdrplayError("no_device", "Nenhum RSP livre foi encontrado. Conecte o receptor e feche "
                                                    "outros programas que o estejam usando.")
                if device.hwVer == RSPDUO:
                    if not device.rspDuoMode & MODE_SINGLE and not device.rspDuoMode & MODE_MASTER:
                        raise SdrplayError("busy", "O RSPduo já está em uso por outro programa.")
                    device.tuner, device.rspDuoMode = TUNER_A, MODE_SINGLE
                _api.call("SelectDevice", C.byref(device))
            finally:
                _api.lib.sdrplay_api_UnlockDeviceApi()
            self._device = device
            params = C.POINTER(DeviceParams)()
            _api.call("GetDeviceParams", device.dev, C.byref(params))
            if not params or not params.contents.devParams or not params.contents.rxChannelA:
                raise SdrplayError("error", "A API da SDRplay não entregou os parâmetros do receptor.")
            self._dev, self._ch = params.contents.devParams.contents, params.contents.rxChannelA.contents
            self._dev.fsFreq.fsHz = self._adc
            self._dev.ppm = float(ppm)
            tuner, ctrl = self._ch.tuner, self._ch.ctrl
            tuner.bwType, tuner.ifType = plan_bandwidth(self.sample_rate), 0
            tuner.rfFreq.rfHz = self.center_freq
            ctrl.decimation.enable = int(self._factor > 1)
            ctrl.decimation.decimationFactor = self._factor
            ctrl.decimation.wideBandSignal = 1  # filtro melhor contra dobras do que a média simples
            self._write_gain(gain)
            _api.call("Init", device.dev, C.byref(self._callbacks), None)
            self._open = True
        except BaseException:
            self._disconnect()
            raise

    def _disconnect(self):
        device, self._device = self._device, None
        try:
            if device is not None:
                if self._open:
                    self._open = False
                    _api.lib.sdrplay_api_Uninit(device.dev)
                _api.lib.sdrplay_api_ReleaseDevice(C.byref(device))
        finally:
            _api.release()

    def start(self):
        self._last_block = time.monotonic()
        self._running = True

    def stop(self):
        self._running = False

    def close(self):
        self.stop()
        if self._device is None:
            return
        _api.streaming = None

        def shut():
            with self._cmd:
                self._disconnect()
        _guarded(shut)

    # ------------------------------------------------------------ amostras (thread da API)
    def _on_samples(self, xi, xq, _params, count, reset, _ctx):
        if not self._running:
            return
        if reset:
            self._fill = 0
        done = 0
        while done < count:
            n = min(count - done, self.block_size - self._fill)
            C.memmove(self._i.ctypes.data + 2 * self._fill, xi + 2 * done, 2 * n)
            C.memmove(self._q_ch.ctypes.data + 2 * self._fill, xq + 2 * done, 2 * n)
            self._fill += n
            done += n
            if self._fill == self.block_size:
                block = np.empty(self.block_size, np.complex64)
                block.real, block.imag = self._i, self._q_ch
                block /= 32768.0
                self._fill = 0
                self._last_block = time.monotonic()
                self._push(block)

    def _on_event(self, event, tuner, _params, _ctx):
        if event == EV_OVERLOAD:  # a API espera esta confirmação
            device = self._device
            if device is not None and self._open:
                _api.lib.sdrplay_api_Update(device.dev, tuner, UPD_OVERLOAD_ACK, 0)
        elif event in (EV_REMOVED, EV_FAILURE):
            self._messages.append("O RSP foi desconectado ou parou de responder. Reconecte e clique em Ligar.")
            self._running = False

    def read(self, timeout: float = 0.5):
        block = super().read(timeout)
        if block is not None:
            self._stalled = False
        elif self._running and not self._stalled and time.monotonic() - self._last_block > self.STALL_S:
            self._stalled = True
            self._messages.append("O RSP está conectado, mas não chegam amostras. Reconecte o receptor ou reinicie "
                                  "o serviço da SDRplay.")
        return block

    def pop_messages(self) -> list[str]:
        out, self._messages = self._messages, []
        return out

    # ------------------------------------------------------------ controles
    def _update(self, reason: int) -> int:
        err = OK
        for _try in range(5):  # a API recusa um ajuste enquanto o anterior ainda está em curso
            if self._device is None:
                return OK
            err = _api.lib.sdrplay_api_Update(self._device.dev, TUNER_A, reason, 0)
            if err not in (GAIN_ERROR, RF_ERROR):
                break
            time.sleep(0.02)
        if err != OK:
            log.warning("SDRplay: ajuste %#x recusado: %s", reason, _api.text(err))
        return err

    def check_freq(self, hz):
        return "" if 1e3 <= hz <= 2e9 else f"SDRplay: {hz / 1e6:g} MHz fora da faixa de 0,001 a 2000 MHz."

    def set_center_freq(self, hz):
        problem = self.check_freq(hz)
        if problem:
            raise SourceError(problem)
        with self._cmd:
            if self._device is None:
                return
            before, self._ch.tuner.rfFreq.rfHz = self._ch.tuner.rfFreq.rfHz, float(hz)
            err = self._update(UPD_FREQ)
            if err != OK:
                self._ch.tuner.rfFreq.rfHz = before
                raise SourceError(f"SDRplay: a sintonia em {hz / 1e6:g} MHz foi recusada ({_api.text(err)}).")
            super().set_center_freq(hz)

    def _write_gain(self, db):
        gain, agc = self._ch.tuner.gain, self._ch.ctrl.agc
        if db is None:
            agc.enable, agc.setPoint_dBfs = AGC_50HZ, -30
            gain.gRdB, gain.LNAstate = 40, 1
        else:
            agc.enable = AGC_OFF
            gain.gRdB, gain.LNAstate = plan_gain(db, self._device.hwVer)

    def set_gain(self, db):
        with self._cmd:
            if self._device is not None:
                self._write_gain(db)
                self._update(UPD_AGC | UPD_GAIN)

    def set_ppm(self, ppm):
        with self._cmd:
            if self._device is not None:
                self._dev.ppm = float(ppm)
                self._update(UPD_PPM)
