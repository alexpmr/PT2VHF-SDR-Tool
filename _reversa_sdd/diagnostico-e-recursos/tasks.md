# Diagnóstico de falhas e monitor de recursos, Tarefas de Implementação

## Pré-requisitos
- [ ] `config_dir` (`idiomas-e-configuracoes` T-01)

## Tarefas

- [ ] T-01, `enable()` com rotação, `faulthandler` e excepthooks encadeados
  - Origem no legado: `pt2vhf/crash_diagnostics.py:20-89`
  - Critério de pronto: `test_local_crash_log_contains_lifecycle_and_exception`, `test_crash_log_rotation_and_no_startup_failure`, `test_failed_native_handler_does_not_leave_stale_handle`
  - Confiança: 🟢
- [ ] T-02, Marcadores de ciclo de vida
  - Origem no legado: `pt2vhf/crash_diagnostics.py:92-116`, `pt2vhf/app.py:49,63`
  - Critério de pronto: `test_qt_lifecycle_markers_do_not_claim_clean_native_exit`, `test_window_close_phases_distinguish_ota_without_claiming_clean_exit`
  - Confiança: 🟢
- [ ] T-03, Chamar `mark_window_close` no `closeEvent` e `mark_update_exit` na saída por OTA
  - Origem no legado: ausente na v1.0.9 (funções sem chamador); Decisão do mantenedor (28/11/2026): manter e ligar
  - Critério de pronto: fechar com e sem OTA deixa as quatro fases no log
  - Confiança: 🟢 decisão; código ainda não alterado
- [ ] T-04, `ProcessResourceSampler` e `process_rss_bytes`
  - Origem no legado: `pt2vhf/resource_monitor.py:15-89`
  - Critério de pronto: `test_cpu_usage_percent_is_normalized_to_logical_cores`, `test_nonpositive_interval_and_unavailable_rss_do_not_invent_data`
  - Confiança: 🟢
- [ ] T-05, `ResourceMeter` no cabeçalho
  - Origem no legado: `pt2vhf/ui/resource_meter.py:10-79`, `pt2vhf/ui/main_window.py:377-381`
  - Critério de pronto: `test_meter_is_in_top_header_not_in_status_bar` e os dois testes de exibição
  - Confiança: 🟢
- [ ] T-06, Sonda de encerramento nativo no CI Windows
  - Origem no legado: `scripts/probe_qt_native_exit.py`, `.github/workflows/qa-v1-platforms.yml:57-60`
  - Critério de pronto: 40 subprocessos com saída 0
  - Confiança: 🟢 código; 🔴 não homologa o fechamento com SDR real
