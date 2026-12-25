"""RSP1-like receiver discovery with SDRplay API and Mirics alternatives.

The official SDRplay API 3.x is used directly (sdrplay_api.py) and is installed
by the user. The optional SoapySDR modules (SoapySDRPlay3, SoapyMiri/libmirisdr)
remain as alternatives; none of them is bundled. Actual compatibility is established by successful driver enumeration,
never inferred from USB appearance or a label containing RSP1.
"""
from __future__ import annotations

from . import sdrplay_api

MIRICS_DRIVERS = frozenset(("miri", "soapymiri", "mirisdr"))
SDRPLAY_DRIVERS = frozenset((sdrplay_api.DRIVER, "sdrplay", "sdrplay3"))
SOURCE_NAME = "SDRplay / MSi-SDR (RSP)"
MISSING_DRIVER = (
    "Nenhum receptor RSP foi encontrado.\n\n"
    "SDRplay (RSP1, RSP1A, RSP1B, RSP2, RSPduo, RSPdx): instale a API 3.x em sdrplay.com, conecte o receptor "
    "e feche outros programas de SDR.\n"
    "Compatíveis MSi-SDR (Mirics): use o SoapySDR com o módulo SoapyMiri.\n\n"
    "O botão Diagnóstico RSP mostra o que falta neste computador."
)


def _props(device) -> dict[str, str]:
    try:
        return {str(k).strip().lower(): str(v).strip().lower()
                for k, v in dict(device).items()}
    except (TypeError, ValueError):
        return {}


def device_backend(device) -> str:
    """Identify the Soapy backend from the driver key, never from product labels."""
    driver = _props(device).get("driver", "")
    if driver in SDRPLAY_DRIVERS:
        return "SDRplay API"
    if driver in MIRICS_DRIVERS:
        return "Mirics"
    return ""


def is_mirics_device(device) -> bool:
    return device_backend(device) == "Mirics"


def is_sdrplay_device(device) -> bool:
    return device_backend(device) == "SDRplay API"


def is_rsp_device(device) -> bool:
    return bool(device_backend(device))


def soapy_available() -> bool:
    try:
        import SoapySDR  # noqa: F401
    except Exception:  # noqa: BLE001 - módulo ausente ou biblioteca quebrada dão no mesmo
        return False
    return True


def _enumerate(enumerate_fn, native_found=False):
    if enumerate_fn is None:
        if not soapy_available():
            return []
        import SoapySDR
        if native_found:  # não abrir a mesma API SDRplay também pelo SoapySDRPlay3
            def enumerate_fn():
                return [d for drv in sorted(MIRICS_DRIVERS) for d in SoapySDR.Device.enumerate(f"driver={drv}")]
        else:
            enumerate_fn = SoapySDR.Device.enumerate
    try:
        return list(enumerate_fn())
    except Exception:
        # Soapy plugins may be unavailable or a device may be disconnected.
        return []


def enumerate_mirics(enumerate_fn=None) -> list[str]:
    """Backward-compatible Mirics-only descriptors for existing clients."""
    return [
        ",".join(f"{k}={v}" for k, v in dict(dev).items())
        for dev in _enumerate(enumerate_fn)
        if is_mirics_device(dev)
    ]


def enumerate_rsp_devices(enumerate_fn=None, probe=None) -> list[tuple[str, str]]:
    """Return (display_label, driver_args) for detected RSP backends.

    SDRplay receivers found by the official API come first. If a SoapySDR
    driver detects the same physical device, both entries are deliberately
    offered. Selection of a driver remains explicit and no driver
    changes/installs are ever made by device discovery.
    """
    if probe is None:
        probe = sdrplay_api.probe()
    devices = [(f"SDRplay API — {model} {serial}".rstrip(), f"driver={sdrplay_api.DRIVER},serial={serial}")
               for serial, model in probe.devices]
    for dev in _enumerate(enumerate_fn, bool(devices)):
        backend = device_backend(dev)
        if not backend:
            continue
        props = dict(dev)
        descriptor = ",".join(f"{k}={v}" for k, v in props.items())
        desc = str(props.get("label") or props.get("serial") or props.get("hardware") or "RSP")
        devices.append((f"{backend} — {desc}", descriptor))
    return devices


_SDRPLAY_STATE = {
    "no_api": ("API da SDRplay: não instalada.",
               "Instale a API 3.x da SDRplay (sdrplay.com, Downloads), reinicie o computador e tente de novo."),
    "service": ("API da SDRplay: instalada, mas o serviço não responde.",
                "Reinicie o serviço SDRplay API Service (services.msc no Windows) ou o computador."),
    "version": ("API da SDRplay: versão incompatível.",
                "Reinstale a API 3.x mais recente da SDRplay e reinicie o computador."),
    "error": ("API da SDRplay: falhou ao abrir.", "Reinstale a API 3.x da SDRplay e reinicie o computador."),
    "no_device": ("Nenhum receptor SDRplay conectado, ou outro programa está usando o receptor.",
                  "Confira o cabo USB e feche o SDRuno, o SDRconnect e outros programas de SDR."),
}


def diagnose_rsp(probe=None, soapy_devices=None, has_soapy=None) -> str:
    """Texto do Diagnóstico RSP: cada causa separada, com o que fazer. Não altera drivers."""
    probe = sdrplay_api.probe() if probe is None else probe
    has_soapy = soapy_available() if has_soapy is None else has_soapy
    lines = []
    if probe.version:
        lines.append(f"API da SDRplay: versão {probe.version}, funcionando.")
    if probe.devices:
        lines += [f"Receptor encontrado: {model} {serial}".rstrip() for serial, model in probe.devices]
    else:
        what, todo = _SDRPLAY_STATE.get(probe.state, _SDRPLAY_STATE["error"])
        lines += [what, todo]
        if probe.detail and probe.state in ("error", "version"):
            lines.append(probe.detail)
    lines.append("")
    if not has_soapy:
        lines.append("SoapySDR: não instalado. Só faz falta para receptores compatíveis MSi-SDR (Mirics).")
    else:
        soapy_devices = _enumerate(None, bool(probe.devices)) if soapy_devices is None else soapy_devices
        found = [dict(d) for d in soapy_devices if device_backend(d)]
        if found:
            lines += [f"SoapySDR encontrou: {device_backend(d)} — {d.get('label') or d.get('serial') or 'RSP'}"
                      for d in found]
        else:
            lines.append("SoapySDR: instalado, sem receptor RSP. Para MSi-SDR (Mirics), instale o módulo SoapyMiri.")
    lines += ["", "Não substitua um driver USB que já funciona com outro software."]
    return "\n".join(lines)
