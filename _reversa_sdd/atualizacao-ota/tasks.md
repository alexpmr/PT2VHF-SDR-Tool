# Atualização OTA, Tarefas de Implementação

## Pré-requisitos
- [ ] Contrato `update.php` publicado pelo site (fora deste repositório)
- [ ] `MainWindow.operation_busy` e `quit_for_update`

## Tarefas

- [ ] T-01, `install_kind`
  - Origem no legado: `pt2vhf/updater.py:66-78`
  - Critério de pronto: três tipos detectados em teste
  - Confiança: 🟢
- [ ] T-02, `is_official` e `select_update` com motivos
  - Origem no legado: `pt2vhf/updater.py:81-164`
  - Critério de pronto: tabela de `contracts.md` coberta
  - Confiança: 🟢
- [ ] T-03, `check` sem redirecionamento e limite de 2 MB
  - Origem no legado: `pt2vhf/updater.py:167-185`
  - Critério de pronto: redirecionamento vira `UpdateError`
  - Confiança: 🟢
- [ ] T-04, `download` verificado e `_PackageRedirect`
  - Origem no legado: `pt2vhf/updater.py:107-133,188-226`
  - Critério de pronto: `test_ota_site_release_redirect.py` passa; hash errado apaga o arquivo
  - Confiança: 🟢
- [ ] T-05, `apply` e auxiliar PowerShell
  - Origem no legado: `pt2vhf/updater.py:229-350`, `scripts/apply-update.ps1`
  - Critério de pronto: Setup e Portable instalam e reabrem
  - Confiança: 🔴 (não homologado)
- [ ] T-06, `UpdateController`: automático, adiamento, soneca, falha
  - Origem no legado: `pt2vhf/ui/assist_panels.py:196-450`
  - Critério de pronto: 60 s, 6 h e 24 h respeitados; sem navegador
  - Confiança: 🟢
- [ ] T-07, Resultado da atualização anterior
  - Origem no legado: `pt2vhf/updater.py:352-270`, `pt2vhf/ui/assist_panels.py:452-464`
  - Critério de pronto: mensagem e arquivo apagado
  - Confiança: 🟢
- [ ] T-08, `check_updates` controla a verificação automática
  - Origem no legado: `pt2vhf/config.py:86`, `pt2vhf/ui/main_window.py:734-736`, `pt2vhf/ui/assist_panels.py:291`; Decisão do mantenedor (28/11/2026)
  - Critério de pronto: com `check_updates` falso não há verificação automática; a busca manual continua; `auto_update` entra em DEFAULTS
  - Confiança: 🟢 decisão; código ainda não alterado
- [ ] T-10, Handshake READY e diagnóstico `-ProbeOnly`
  - Origem no legado: `pt2vhf/updater.py:245-349`, `scripts/apply-update.ps1`, `pt2vhf/ui/assist_panels.py:366-450`
  - Critério de pronto: `test_ota_helper_handshake_v1.py` e `test_ota_launch_diagnostics_v103.py` passam
  - Confiança: 🟢
- [ ] T-11, Linux/macOS sem autoaplicação
  - Origem no legado: `pt2vhf/updater.py:66-79`
  - Critério de pronto: `test_ota_manual_unix_v1.py` passa
  - Confiança: 🟢
- [ ] T-09, Homologar no Windows real (instalador e portátil)
  - Origem no legado: BACKLOG P0
  - Critério de pronto: atualização de vN para vN+1 pelo site, com log
  - Confiança: 🔴
