# Graph Report - PT2VHF-SDR-Tool  (2026-12-02)

## Corpus Check
- 116 files · ~86,217 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 1, .bat 1, .iss 1)

## Summary
- 1871 nodes · 4225 edges · 116 communities (79 shown, 37 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 499 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `983011b6`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- MemoryChannel
- numpy
- IQSource
- test_scanner_presets.py
- test_v050_ui.py
- main_window.py
- MainWindow
- test_v080_integrations.py
- RS41Receiver
- steps
- SpectrumWaterfall
- test_v070_features.py
- .__init__
- panels.py
- Backlog — PT2VHF SDR Tool
- test_v090_sonde_sat_igate.py
- .tune
- Engine
- RtlSdrSource
- steps
- ReceiverPanel
- rtlsdr_source.py
- rtl_driver.py
- ReceiveOnlyIGate
- afsk.py
- test_decoders.py
- NeedleMeter
- RigCtlPanel
- Decimator
- Receiver
- test_v012_ai_audio.py
- LCDDisplay
- Recursos
- SOSFilter
- filters.py
- model_installed
- ._build_ui
- engine.py
- ScannerPanel
- ._draw_digit
- verify-site.yml
- .process
- test_rtlsdr_robust.py
- import_packs
- updater.py
- ._rx
- test_ota_site_release_redirect.py
- SimulatorSource
- Changelog
- re
- ._tick
- ExtrasPanel
- .running
- UpdateController
- os
- PT2VHF SDR Tool
- CLAUDE.md — PT2VHF SDR Tool
- .__init__
- .attach_band_keys
- receiver.py
- LiveCaptionWorker
- test_access_denied_with_blog_falls_back_to_standard
- TimeShiftBuffer
- BandKeys
- SatellitePanel
- ax25.py
- ._build_mode
- test_open_failure_after_handle_releases_dongle_and_stub_returns_ok
- install_kind
- select_update
- FakeRtl
- apply
- LiveCaptionsPanel
- PT2VHF SDR Tool v0.9.0 — Entrega de validação
- PT2VHF SDR Tool v0.11.0 — Notas de versão
- PT2VHF SDR Tool v0.13.1 — release candidate de manutenção
- PT2VHF SDR Tool 0.13.3 — candidata de manutenção OTA e waterfall
- conftest.py
- AX25Frame
- install_local_model
- ThemeTile
- PT2VHF SDR Tool v0.10.0 — notas e checklist de homologação
- PT2VHF SDR Tool v0.12.0 — IA neural e transcrição local
- PT2VHF SDR Tool v0.13.2 — candidata de manutenção
- PT2VHF SDR Tool 0.6.0 — notas da versão
- PT2VHF SDR Tool v0.7.0 — Notas de versão
- PT2VHF SDR Tool v0.8.0 — Notas de versão
- translate
- OccupancyPanel
- [0.13.3] — candidata, não publicada
- [0.2.0] — 2026-11-07
- [0.4.0] — 2026-11-07
- [0.5.0] — 2026-11-07
- PT2VHF SDR Tool v0.13.0 — Notas de versão
- flag_icon
- [0.11.0] — 2026-11-08
- [0.12.0] — 2026-11-08
- [0.13.2] — candidata de manutenção, sem publicação confirmada
- [0.4.1] — 2026-11-07
- [0.6.0] — 2026-11-08
- [0.7.0] — 2026-11-08
- [0.9.0] — 2026-11-08
- Controle de build: PT2VHF SDR Tool v0.7.0
- usb_product
- .claude/CLAUDE.md
- BUILD_0.8.0.md
- pt2vhf-sdr-tool

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 195 edges
2. `Engine` - 54 edges
3. `MemoryChannel` - 45 edges
4. `Receiver` - 44 edges
5. `LCDDisplay` - 43 edges
6. `RtlSdrSource` - 36 edges
7. `MemoryBank` - 30 edges
8. `SpectrumWaterfall` - 30 edges
9. `IQSource` - 27 edges
10. `MemoryPanel` - 26 edges

## Surprising Connections (you probably didn't know these)
- `P0 — OTA redireciona ao navegador em clientes antigos (11/11/2026)` --references--> `is_official()`  [INFERRED]
  BACKLOG.md → pt2vhf/updater.py
- `P0 — restaurar OTA automático com instalação e notas da versão (09/11/2026)` --references--> `is_official()`  [INFERRED]
  BACKLOG.md → pt2vhf/updater.py
- `test_crc_known_value()` --calls--> `crc16_x25()`  [EXTRACTED]
  tests/test_decoders.py → pt2vhf/decoders/ax25.py
- `test_access_denied_with_blog_falls_back_to_standard()` --uses--> `RtlSdrSource`  [INFERRED]
  tests/test_rtlsdr_robust.py → pt2vhf/sources/rtlsdr_source.py
- `test_open_failure_after_handle_releases_dongle_and_stub_returns_ok()` --uses--> `RtlSdrSource`  [INFERRED]
  tests/test_rtlsdr_robust.py → pt2vhf/sources/rtlsdr_source.py

## Import Cycles
- None detected.

## Communities (116 total, 37 thin omitted)

### Community 0 - "MemoryChannel"
Cohesion: 0.06
Nodes (25): Band, band_for(), default_memories(), MemoryBank, MemoryChannel, RegionMemoryStore, _aviation(), _ch() (+17 more)

### Community 1 - "numpy"
Cohesion: 0.08
Nodes (38): adaptive_passband(), detect_mode(), estimate_ssb_offset(), fine_tune(), ModeGuess, occupied_band(), _peak_offset(), _psd() (+30 more)

### Community 2 - "IQSource"
Cohesion: 0.06
Nodes (9): IQSource, SourceError, u8_to_complex(), RtlTcpSource, SoapySource, WavIQSource, test_engine_with_fixed_center_file(), test_rtl_tcp_client_protocol() (+1 more)

### Community 3 - "test_scanner_presets.py"
Cohesion: 0.06
Nodes (18): ActivityRecorder, WavRecorder, detect_signals(), Detection, Hit, level_at(), ScannerConfig, ScanRange (+10 more)

### Community 4 - "test_v050_ui.py"
Cohesion: 0.07
Nodes (21): detect_lan_ipv4(), is_private_lan(), WebServer, _authorized(), do_GET(), _send(), _stream_audio(), _fake_rtl_tcp() (+13 more)

### Community 5 - "main_window.py"
Cohesion: 0.09
Nodes (4): apply_language(), AnalogPanel, show_welcome(), SettingsPanel

### Community 6 - "MainWindow"
Cohesion: 0.07
Nodes (4): MainWindow, test_caption_model_missing_opens_tools_not_scanner(), test_caption_pages_and_popup_text_only(), test_lcd_scale_persists_and_unknown_sdr_hides_unavailable_bands()

### Community 7 - "test_v080_integrations.py"
Cohesion: 0.10
Nodes (22): _ais_bits(), _ais_text(), AISDecoder, export_csv(), export_gpx(), export_kml(), export_map(), load_traffic() (+14 more)

### Community 8 - "RS41Receiver"
Cohesion: 0.07
Nodes (9): ChannelIQ, RS41Receiver, SourceTab, TrafficFeedsPanel, test_decoder_iq_diagnostics_and_bounded_capture(), test_sonde_feed_shares_history_and_labeled_map(), test_sonde_channel_rejects_out_of_band(), test_sonde_iq_streaming_has_no_boundary_phase_discontinuity() (+1 more)

### Community 9 - "steps"
Cohesion: 0.05
Nodes (42): default, description, type, image, run, GH_TOKEN, QT_QPA_PLATFORM, WDK_URL (+34 more)

### Community 10 - "SpectrumWaterfall"
Cohesion: 0.08
Nodes (5): P1 — duplo clique no waterfall: sintonizar e centralizar (11/11/2026), make_lut(), MHzAxis, SpectrumWaterfall, test_waterfall_center_keeps_zoom()

### Community 11 - "test_v070_features.py"
Cohesion: 0.10
Nodes (7): APRSMapHistory, OccupancyHistory, DecoderPanel, test_aprs_map_renders_tracks_and_escapes_untrusted_text(), test_occupancy_ignores_invalid_frequency(), test_occupancy_minutes_and_persistence(), test_weak_signal_dsp_preset()

### Community 12 - ".__init__"
Cohesion: 0.08
Nodes (5): AudioOutput, Config, backend_available(), set_preference(), test_first_install_defaults_to_rtl_sdr_advanced()

### Community 14 - "Backlog — PT2VHF SDR Tool"
Cohesion: 0.06
Nodes (30): Ajuste P1 — grade de bandas no espaço direito do LCD e escala responsiva (08/11/2026), Backlog — PT2VHF SDR Tool, Botão "Centralizar" no waterfall (registrado em 08/11/2026), Campos de configuração com a largura do conteúdo, não da página inteira (registrado em 07/11/2026), Concluídos, Configuração do display na aba Configurações → Display, com exemplos para escolher (registrado em 08/11/2026), Decodificador de radiossondas meteorológicas (RS41 e outras) com mapa e previsão de trajetória (registrado em 07/11/2026), Decodificadores: ADS-B, AIS, DMR, D-STAR, C4FM e SSTV da ISS (registrado em 08/11/2026) (+22 more)

### Community 15 - "test_v090_sonde_sat_igate.py"
Cohesion: 0.14
Nodes (15): distance_bearing(), locator_to_latlon(), maidenhead(), _gmst(), look_angle(), LookAngle, next_passes(), _observer() (+7 more)

### Community 17 - "Engine"
Cohesion: 0.12
Nodes (6): Engine, _do(), _do(), _do(), _do(), ExtraReceiver

### Community 18 - "RtlSdrSource"
Cohesion: 0.12
Nodes (4): is_blog_v4(), RtlSdrSource, do(), run()

### Community 19 - "steps"
Cohesion: 0.07
Nodes (27): GH_TOKEN, run_id, version, jobs, release, name, on, workflow_dispatch (+19 more)

### Community 20 - "ReceiverPanel"
Cohesion: 0.10
Nodes (7): soapy_devices(), AudioPanel, _compact(), fmt_step(), hslider(), ModePanel, ReceiverPanel

### Community 21 - "rtlsdr_source.py"
Cohesion: 0.12
Nodes (11): main(), selftest(), check(), say(), _bundled_blog_dir(), library_info(), list_devices(), load_library() (+3 more)

### Community 22 - "rtl_driver.py"
Cohesion: 0.14
Nodes (11): _bundle_root(), diagnose(), install_winusb(), needs_preparation(), parse_pnp_json(), prepare(), UsbInterface, wdi_arguments() (+3 more)

### Community 23 - "ReceiveOnlyIGate"
Cohesion: 0.14
Nodes (5): clean_call(), gate_line(), ReceiveOnlyIGate, IGatePanel, test_aprs_rf_rx_only_rejects_internet_retransmit_and_blocked_path()

### Community 24 - "afsk.py"
Cohesion: 0.13
Nodes (6): afsk_modulate(), AFSKDemodulator, _Slicer, hdlc_bits(), HDLCDeframer, nrzi_encode()

### Community 25 - "test_decoders.py"
Cohesion: 0.15
Nodes (7): CTCSSDetector, DTMFDecoder, goertzel_power(), test_crc_known_value(), test_ctcss(), test_dtmf(), _tones()

### Community 26 - "NeedleMeter"
Cohesion: 0.12
Nodes (3): NeedleMeter, DisplaySettings, test_analog_meters_and_style()

### Community 27 - "RigCtlPanel"
Cohesion: 0.15
Nodes (4): RigCtlClient, RigCtlError, RigCtlPanel, test_hamlib_tcp_get_and_set()

### Community 28 - "Decimator"
Cohesion: 0.14
Nodes (5): Decimator, FIRFilter, AudioHub, test_decimator_blockwise_phase(), test_fir_blockwise_equals_whole()

### Community 29 - "Receiver"
Cohesion: 0.22
Nodes (10): bandpass_complex_taps(), Receiver, _iq_fm_tone(), test_am_and_usb(), test_audio_chain_eq_nr_notch_agc(), test_complex_bandpass_selects_usb(), test_fm_demod_recovers_tone(), test_spectrum_peak_position() (+2 more)

### Community 30 - "test_v012_ai_audio.py"
Cohesion: 0.18
Nodes (6): NeuralAudioWorker, FakeRNNoise, test_digital_and_wfm_are_not_filtered(), test_neural_input_queue_drops_stale_audio_without_rf_block(), denoise_chunk(), test_neural_stream_mixing_and_frame_buffering()

### Community 32 - "Recursos"
Cohesion: 0.10
Nodes (20): Assistente de sintonia, voltar no tempo e receptores extras, Decodificadores, Demodulação e áudio, Display de rádio (LCD), Fontes de sinal, Memórias e varredura, Memórias prontas e favoritos, Novidades da 0.4 (+12 more)

### Community 33 - "SOSFilter"
Cohesion: 0.18
Nodes (5): Equalizer, Notch, peaking_sos(), ToneFilters, SOSFilter

### Community 34 - "filters.py"
Cohesion: 0.15
Nodes (4): AMDemod, DCBlocker, deemphasis(), IIRFilter

### Community 35 - "model_installed"
Cohesion: 0.19
Nodes (7): local_model_path(), model_installed(), backend_available(), find_callsigns(), Transcriber, test_whisper_model_is_explicitly_cached(), test_callsigns_and_transcriber_queue()

### Community 36 - "._build_ui"
Cohesion: 0.12
Nodes (4): AssistBox, TimeShiftBox, FavoritesBar, _scroll()

### Community 37 - "engine.py"
Cohesion: 0.18
Nodes (4): _engine(), test_capture_if_for_assistant(), test_extra_receivers_mix_audio(), test_replay_past_audio()

### Community 39 - "._draw_digit"
Cohesion: 0.14
Nodes (3): Falha P1 — S-meter / intensidade de sinal fixa em sete barras vermelhas (08/11/2026), _segment_polys(), test_smeter_no_sample_has_zero_segments_and_levels_increase()

### Community 40 - "verify-site.yml"
Cohesion: 0.12
Nodes (16): version, jobs, verify, name, on, workflow_dispatch, permissions, contents (+8 more)

### Community 41 - ".process"
Cohesion: 0.16
Nodes (3): soft_limiter(), NoiseBlanker, power_db()

### Community 42 - "test_rtlsdr_robust.py"
Cohesion: 0.18
Nodes (11): tuning_range(), _blog_src(), _src(), test_close_never_blocks_the_caller(), test_out_of_range_and_rejected_frequency(), test_recovery_reuses_single_control_thread(), test_stall_is_detected_and_recovered(), test_tuning_range_v4() (+3 more)

### Community 44 - "import_packs"
Cohesion: 0.17
Nodes (3): import_packs(), PresetDialog, test_scanner_and_favorites_gui()

### Community 45 - "updater.py"
Cohesion: 0.20
Nodes (10): run(), check(), download(), is_newer(), _NoRedirect, parse_version(), UpdateError, UpdateInfo (+2 more)

### Community 47 - "test_ota_site_release_redirect.py"
Cohesion: 0.16
Nodes (8): P0 — OTA redireciona ao navegador em clientes antigos (11/11/2026), P0 — restaurar OTA automático com instalação e notas da versão (09/11/2026), is_official(), _PackageRedirect, test_canonical_site_download_url(), test_expected_redirect_chain_and_manifest_hash_policy(), test_reject_untrusted_redirects(), test_site_manifest_contract_selects_installer_for_ota()

### Community 49 - "Changelog"
Cohesion: 0.14
Nodes (14): [0.10.0] — 2026-11-08, [0.13.0] — 2026-11-09, [0.1.0] — 2026-11-07, [0.3.0] — 2026-11-07, [0.8.0] — 2026-11-08, Adicionado, Adicionado, Changelog (+6 more)

### Community 50 - "re"
Cohesion: 0.19
Nodes (8): APRSPacket, _b91(), parse(), _parse_compressed(), _parse_mic_e(), _parse_uncompressed(), _parse_weather(), test_aprs_formats()

### Community 55 - "os"
Cohesion: 0.24
Nodes (3): main(), get(), main()

### Community 56 - "PT2VHF SDR Tool"
Cohesion: 0.17
Nodes (10): A partir do código, Arquitetura, Atalhos, Changelog, Driver do RTL-SDR, Executável, Instalação (Windows), Próximos passos (roteiro) (+2 more)

### Community 57 - "CLAUDE.md — PT2VHF SDR Tool"
Cohesion: 0.17
Nodes (11): Build Windows e CI/CD, CLAUDE.md — PT2VHF SDR Tool, Continuidade operacional — revisão 09/11/2026, Estados de funcionalidade e critérios de aceite, Execução e testes — comandos efetivos, Fechamento de cada tarefa, Fluxo de trabalho e escopo, graphify (+3 more)

### Community 58 - ".__init__"
Cohesion: 0.18
Nodes (3): NoiseReduction, AGC, NCO

### Community 60 - "receiver.py"
Cohesion: 0.22
Nodes (4): Squelch, compute_spectrum(), ModeInfo, _window()

### Community 61 - "LiveCaptionWorker"
Cohesion: 0.22
Nodes (5): _do(), LiveCaptionWorker, test_live_caption_uses_injected_model_without_download(), test_live_caption_worker_with_fake_model(), callback()

### Community 65 - "BandKeys"
Cohesion: 0.29
Nodes (3): BandKeys, test_lcd_theme_band_selection_and_unavailable_bands(), test_band_keys_unsupported_tooltip()

### Community 67 - "ax25.py"
Cohesion: 0.31
Nodes (6): build_frame(), crc16_x25(), _decode_addr(), _encode_addr(), parse_frame(), test_ax25_roundtrip()

### Community 69 - "test_open_failure_after_handle_releases_dongle_and_stub_returns_ok"
Cohesion: 0.20
Nodes (3): _DllWithStubs, test_open_failure_after_handle_releases_dongle_and_stub_returns_ok(), __init__()

### Community 70 - "install_kind"
Cohesion: 0.20
Nodes (3): install_kind(), read_update_result(), test_updater_select_and_kind()

### Community 71 - "select_update"
Cohesion: 0.33
Nodes (6): select_update(), manifest(), test_controller_no_browser_on_missing_package(), test_site_package_is_selected_with_sha_and_explicit_kind(), test_source_mode_cannot_silently_open_site(), test_unavailable_package_reports_actual_reason()

### Community 73 - "apply"
Cohesion: 0.32
Nodes (4): find_binary(), apply(), helper_script(), update_script_args()

### Community 75 - "PT2VHF SDR Tool v0.9.0 — Entrega de validação"
Cohesion: 0.29
Nodes (6): Novo na v0.9.0, Não homologado, Pré-requisitos para testar uma radiossonda, PT2VHF SDR Tool v0.9.0 — Entrega de validação, Robustez do IQ, Situação do problema de radiossonda

### Community 76 - "PT2VHF SDR Tool v0.11.0 — Notas de versão"
Cohesion: 0.33
Nodes (5): Construção Windows, Critérios de homologação, Limitações, Mudanças, PT2VHF SDR Tool v0.11.0 — Notas de versão

### Community 77 - "PT2VHF SDR Tool v0.13.1 — release candidate de manutenção"
Cohesion: 0.33
Nodes (5): Critérios de publicação (obrigatórios), Escopo, Exclusões e limites, Origem, PT2VHF SDR Tool v0.13.1 — release candidate de manutenção

### Community 78 - "PT2VHF SDR Tool 0.13.3 — candidata de manutenção OTA e waterfall"
Cohesion: 0.33
Nodes (5): Correção da interface Waterfall, Correções e segurança, Critérios de QA antes de publicar, Incidente de migração da v0.13.0, PT2VHF SDR Tool 0.13.3 — candidata de manutenção OTA e waterfall

### Community 83 - "PT2VHF SDR Tool v0.10.0 — notas e checklist de homologação"
Cohesion: 0.40
Nodes (4): Critérios de distribuição, Limitações técnicas importantes, Mudanças implementadas, PT2VHF SDR Tool v0.10.0 — notas e checklist de homologação

### Community 84 - "PT2VHF SDR Tool v0.12.0 — IA neural e transcrição local"
Cohesion: 0.40
Nodes (4): Implementado, Limitações, PT2VHF SDR Tool v0.12.0 — IA neural e transcrição local, Testes obrigatórios

### Community 85 - "PT2VHF SDR Tool v0.13.2 — candidata de manutenção"
Cohesion: 0.40
Nodes (4): Correções implementadas nesta candidata, Limites e pré-requisitos de publicação, Origem, PT2VHF SDR Tool v0.13.2 — candidata de manutenção

### Community 86 - "PT2VHF SDR Tool 0.6.0 — notas da versão"
Cohesion: 0.40
Nodes (4): Implementado nesta versão, Pendências que NÃO integram esta versão, PT2VHF SDR Tool 0.6.0 — notas da versão, Publicação

### Community 87 - "PT2VHF SDR Tool v0.7.0 — Notas de versão"
Cohesion: 0.40
Nodes (4): Entrega e publicação, Funcionalidades entregues no código, Limitações, PT2VHF SDR Tool v0.7.0 — Notas de versão

### Community 88 - "PT2VHF SDR Tool v0.8.0 — Notas de versão"
Cohesion: 0.40
Nodes (4): Implementado, Limitações e backlog pendente, PT2VHF SDR Tool v0.8.0 — Notas de versão, Uso

### Community 89 - "translate"
Cohesion: 0.50
Nodes (3): translate(), test_catalog_languages_and_fallback(), test_ui_language_changes_without_mutating_internal_values()

### Community 91 - "[0.13.3] — candidata, não publicada"
Cohesion: 0.50
Nodes (4): [0.13.3] — candidata, não publicada, Manutenção OTA, Status, Waterfall

### Community 92 - "[0.2.0] — 2026-11-07"
Cohesion: 0.50
Nodes (4): [0.2.0] — 2026-11-07, Adicionado, Alterado, Corrigido

### Community 93 - "[0.4.0] — 2026-11-07"
Cohesion: 0.50
Nodes (4): [0.4.0] — 2026-11-07, Adicionado, Alterado, Corrigido

### Community 94 - "[0.5.0] — 2026-11-07"
Cohesion: 0.50
Nodes (4): [0.5.0] — 2026-11-07, Adicionado, Alterado, Corrigido

### Community 95 - "PT2VHF SDR Tool v0.13.0 — Notas de versão"
Cohesion: 0.50
Nodes (3): Mudanças implementadas, PT2VHF SDR Tool v0.13.0 — Notas de versão, Testes e limites

### Community 97 - "[0.11.0] — 2026-11-08"
Cohesion: 0.67
Nodes (3): [0.11.0] — 2026-11-08, Homologação e pendências, Implementado no código

### Community 98 - "[0.12.0] — 2026-11-08"
Cohesion: 0.67
Nodes (3): [0.12.0] — 2026-11-08, Homologação / limites, Implementado no código

### Community 99 - "[0.13.2] — candidata de manutenção, sem publicação confirmada"
Cohesion: 0.67
Nodes (3): [0.13.2] — candidata de manutenção, sem publicação confirmada, Implementado no código (branch release/stable-v0.13.2), Testes e distribuição

### Community 100 - "[0.4.1] — 2026-11-07"
Cohesion: 0.67
Nodes (3): [0.4.1] — 2026-11-07, Adicionado, Corrigido

### Community 101 - "[0.6.0] — 2026-11-08"
Cohesion: 0.67
Nodes (3): [0.6.0] — 2026-11-08, Adicionado, Observação

### Community 102 - "[0.7.0] — 2026-11-08"
Cohesion: 0.67
Nodes (3): [0.7.0] — 2026-11-08, Implementado, Permanece pendente

### Community 103 - "[0.9.0] — 2026-11-08"
Cohesion: 0.67
Nodes (3): [0.9.0] — 2026-11-08, Implementado em código, Limites e não implementados

## Knowledge Gaps
- **1 isolated node(s):** `pt2vhf-sdr-tool`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 665 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **37 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `MemoryChannel`, `numpy`, `IQSource`, `test_scanner_presets.py`, `test_v050_ui.py`, `main_window.py`, `RS41Receiver`, `SpectrumWaterfall`, `test_v070_features.py`, `.__init__`, `test_v090_sonde_sat_igate.py`, `.tune`, `Engine`, `RtlSdrSource`, `ReceiverPanel`, `rtlsdr_source.py`, `rtl_driver.py`, `NeedleMeter`, `RigCtlPanel`, `LCDDisplay`, `model_installed`, `._build_ui`, `ScannerPanel`, `._record_audio`, `import_packs`, `._rx`, `SimulatorSource`, `._tick`, `ExtrasPanel`, `.running`, `UpdateController`, `.attach_band_keys`, `LiveCaptionWorker`, `._start_sonde`, `BandKeys`, `SatellitePanel`, `install_kind`, `LiveCaptionsPanel`, `install_local_model`, `translate`, `OccupancyPanel`?**
  _High betweenness centrality (0.210) - this node is a cross-community bridge._
- **Are the 45 inferred relationships involving `MainWindow` (e.g. with `ActivityRecorder` and `AudioOutput`) actually correct?**
  _`MainWindow` has 45 INFERRED edges - model-reasoned connections that need verification._
- **What connects `pt2vhf-sdr-tool` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `MemoryChannel` be split into smaller, more focused modules?**
  _Cohesion score 0.061754385964912284 - nodes in this community are weakly interconnected._
- **Why does `Engine` connect `Engine` to `MemoryChannel`, `IQSource`, `test_scanner_presets.py`, `main_window.py`, `MainWindow`, `.__init__`, `.tune`, `rtlsdr_source.py`, `afsk.py`, `test_decoders.py`, `Receiver`, `test_v012_ai_audio.py`, `engine.py`, `._record_audio`, `re`, `.running`, `._start_sonde`, `test_access_denied_with_blog_falls_back_to_standard`, `TimeShiftBuffer`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `Engine` (e.g. with `ActivityRecorder` and `AudioOutput`) actually correct?**
  _`Engine` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.0814111261872456 - nodes in this community are weakly interconnected._