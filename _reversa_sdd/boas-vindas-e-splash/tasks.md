# Boas-vindas (splash), Tarefas de Implementação

## Pré-requisitos
- [ ] Janela principal e `UpdateController.show_last_result` (`atualizacao-ota`)

## Tarefas

- [ ] T-01, `WelcomeOverlay` com cartão, banner clicável, link e versão
  - Origem no legado: `pt2vhf/ui/welcome.py:38-148`
  - Critério de pronto: `test_splash_is_sat_tool_overlay_with_full_banner`
  - Confiança: 🟢
- [ ] T-02, Contagem de 10 s, Esc, clique fora e acompanhamento do redimensionamento
  - Origem no legado: `pt2vhf/ui/welcome.py:47-62,145-184`
  - Critério de pronto: `test_splash_closes_on_click_outside_and_esc`, `test_splash_auto_closes_and_progress_shrinks`
  - Confiança: 🟢
- [ ] T-03, Agenda de 1,8 s e aviso de OTA em `on_close`
  - Origem no legado: `pt2vhf/ui/main_window.py:732-733,1687-1691`, `pt2vhf/ui/assist_panels.py:466-469`
  - Critério de pronto: `test_existing_startup_schedule_is_preserved`
  - Confiança: 🟢
- [ ] T-04, Banner 1200×675 e empacotamento
  - Origem no legado: `scripts/prepare_splash.py`, `pt2vhf.spec:34,45`, `pyproject.toml:31`
  - Critério de pronto: `test_real_banner_is_the_sat_tool_image`, `test_banner_packaging_and_version_ready_for_major_release`
  - Confiança: 🟢
