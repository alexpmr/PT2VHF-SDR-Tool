"""Configurações persistentes do usuário (JSON em %APPDATA%\\PT2VHF-SDR-Tool)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def config_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "PT2VHF-SDR-Tool"


DEFAULTS = {
    "source": "RTL-SDR",
    "cat_host": "127.0.0.1",
    "cat_port": 4532,
    "cat_auto_sync": False,       # legado (v0.8–v1.0.10): seguir o rádio a cada 4 s
    "cat_backend": "rigctld",     # rigctld | kenwood | yaesu | icom
    "cat_serial_port": "",
    "cat_baud": 9600,
    "cat_civ_address": 0x94,      # IC-7300
    "cat_direction": "both",      # both | radio_to_sdr | sdr_to_radio
    "cat_sync_mode": True,
    "cat_sync_enabled": False,
    "audio_in_device": "",        # nome do dispositivo de entrada (fonte de áudio)
    "audio_in_kind": "af",        # af = áudio já demodulado | iq = IQ estéreo (I=E, Q=D)
    "audio_in_rate": 48_000,
    "audio_in_center_mhz": 7.1,   # LO do IQ estéreo (só para exibição/sintonia)
    "traffic_ads-b_path": "",
    "traffic_ads-b_auto": False,
    "traffic_ais_path": "",
    "traffic_ais_auto": False,
    "traffic_sonda_path": "",
    "traffic_sonda_auto": False,
    "device_index": 0,
    "rtl_tcp_host": "127.0.0.1",
    "rtl_tcp_port": 1234,
    "soapy_args": "",
    "sample_rate": 1_200_000,
    "center_freq": 145.5e6,
    "vfo_freq": 145.570e6,
    "vfo_b_freq": 145.430e6,
    "mode": "NFM",
    "bandwidth": 12000,
    "step": 12500,
    "gain": 30.0,  # None = AGC do sintonizador
    "ppm": 0,
    "bias_tee": False,
    "direct_sampling": 0,
    "external_converter_enabled": False,
    "external_converter_offset_mhz": 100.0,
    "volume": 0.5,
    "squelch": -150.0,
    "agc": True,
    "agc_speed": "Médio",
    "nb": False,
    "nr": False,
    "neural_audio": False,
    "neural_strength": 0.8,
    "live_caption_model": "tiny",
    "live_caption_language": "auto",
    "live_caption_enabled": False,
    "eq_enabled": False,
    "eq_gains": [0, 0, 0, 0, 0, 0, 0, 0],
    "wfm_deemph_us": 75,
    "fft_size": 4096,
    "wf_min_db": -110.0,
    "wf_max_db": -40.0,
    "wf_auto_levels": True,
    "wf_colormap": "Kiwi",
    "wf_speed": 20,
    "spectrum_avg": 0.5,
    "lcd_theme": "Âmbar",
    "lcd_scale_percent": 100,  # último tamanho manual do LCD (50–150%)
    "ui_level": "Avançado",
    "band_stacks": {},
    "bands_visible": ["160 m", "80 m", "60 m", "40 m", "30 m", "20 m", "17 m",
                      "15 m", "12 m", "10 m", "6 m", "2 m", "70 cm", "11 m (PX)",
                      "FM Broadcast", "Aviação (VHF)", "Marítimo VHF", "915 MHz"],
    "wf_keep_vfo_centered": False,
    "rx_ever_connected": False,
    "analog_enabled": False,
    "analog_style": "Valvulado",
    "audio_device": None,
    "s_meter_cal": 0.0,
    "my_locator": "GG66qk",
    "my_callsign": "PT2VHF",
    "decoders": {"aprs": True, "dtmf": True, "ctcss": True},
    "scan_dwell_ms": 150,
    "scan_resume_s": 3.0,
    "timeshift_s": 20,
    "iq_bits": 16,               # gravação IQ: 16 ou 8 bits por componente
    "iq_loop": True,             # Arquivo IQ: repetir ao chegar ao fim
    "check_updates": True,  # liga/desliga a busca automática de versão nova
    "version_check_minutes": 15,
    "auto_update": True,    # ao achar versão nova: instala sozinho (True) ou pergunta
    "reconnect_on_start": True,
    "rx_was_on": False,
    "device_name": "",
    "device_product": "",        # strings USB do RTL-SDR da última conexão (ex.: "RTLSDRBlog Blog V4L")
    "web_require_key": False,
    "presentation": False,
    "presentation_minimal": True,
    "recordings_dir": str(Path.home() / "PT2VHF-Gravacoes"),
}


class Config(dict):
    def __init__(self, path: Path | None = None):
        super().__init__(json.loads(json.dumps(DEFAULTS)))
        self.path = path or (config_dir() / "config.json")
        self.first_run = not self.path.exists()
        if self.path.exists():
            try:
                self.update(json.loads(self.path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
        # Add the new receive-only 915 MHz shortcut exactly once to existing
        # installations. Thereafter honor intentional user hide/show choices.
        if not self.get("bands_v1_migrated", False):
            shown = list(self.get("bands_visible", []))
            if "915 MHz" not in shown:
                shown.append("915 MHz")
            self["bands_visible"] = shown
            self["bands_v1_migrated"] = True
        # v1.0.11: o antigo "seguir o rádio a cada 4 s" vira sincronização rádio → SDR.
        if self.get("cat_auto_sync") and not self.get("cat_sync_migrated", False):
            self["cat_sync_enabled"] = True
            self["cat_direction"] = "radio_to_sdr"
        self["cat_sync_migrated"] = True

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
