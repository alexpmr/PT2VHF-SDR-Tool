# Perguntas para Validação — PT2VHF SDR Tool

> Gerado pelo Revisor em 28/11/2026. `answer_mode = chat`: as perguntas são feitas na conversa e as respostas registradas aqui.
> Base: tag `v1.0.9` (re-extração de 28/11/2026).
> Perguntas por unit já existentes: [radiossonda-rs41/questions.md](radiossonda-rs41/questions.md), [atualizacao-ota/questions.md](atualizacao-ota/questions.md).

---

## Pergunta 1

**Contexto:** A extração foi feita na branch `claude/project-thread-hzahgn` (base `main`, `__version__ = "0.13.3"`). A versão publicada é a tag `v1.0.9` (SHA b64aebe), 156 commits à frente, com 58 arquivos alterados em `pt2vhf/`, `scripts/` e `tests/` (novos: `decoders/modes.py`, `decoders/acars.py`, `ais_rx.py`, `dsp/zoom.py`, `sources/mirics.py`, `sources/frequency_translation.py`, `crash_diagnostics.py`, `resource_monitor.py`, `ui/welcome.py`, `ui/acars_panel.py`). A `main` também tem o PR #31 (HF do V4/V4L) que esta branch não tem.
**Spec afetada:** todas, em especial `recepcao-sdr`, `espectro-e-waterfall`, `memorias-e-favoritos`, `trafego-adsb-ais`, `radiossonda-rs41`, `atualizacao-ota`.
**Pergunta:** As specs devem descrever a `main` (v0.13.3) ou a linha publicada v1.0.9?
**Impacto:** Se for a v1.0.9, as units acima precisam de re-extração; vários 🔴 de "backlog não implementado" (favoritos por uso, Auto contínuo, ADS-B/ACARS nativos) passam a 🟢 ou 🟡 e surgem units novas (ACARS, diagnóstico de falhas, monitor de recursos, boas-vindas).

**Resposta:** Re-extrair sobre a v1.0.9 (escolha do usuário em 28/11/2026). As units afetadas foram refeitas a partir da tag `v1.0.9` e foram criadas `acars`, `diagnostico-e-recursos` e `boas-vindas-e-splash`. ✅ Resolvida.

---

## Pergunta 2

**Contexto:** `pt2vhf/aprs_igate.py` e `pt2vhf/ui/igate_panel.py` sobraram após a remoção da UI na v0.10.0 e continuam sem uso na v1.0.9 (nenhum import fora de `igate_panel.py`).
**Spec afetada:** [`igate-aprs/requirements.md`](igate-aprs/requirements.md) RF-03
**Pergunta:** O código órfão do iGate deve ser removido ou mantido como reserva documentada?
**Impacto:** Remover elimina uma capacidade de envio desligada; manter exige um teste que garanta que ela continua fora da UI.

**Resposta:** Remover. Decisão do mantenedor (28/11/2026): apagar `pt2vhf/aprs_igate.py`, `pt2vhf/ui/igate_panel.py` e os testes que só cobrem o iGate. ✅ Resolvida (código ainda não alterado).

---

## Pergunta 3

**Contexto:** `SatellitePanel` é criado (`ui/main_window.py:300`) e ligado a `tune`, mas não entra em nenhuma aba; `TrafficFeedsPanel` não é usado. Confirmado igual na v1.0.9 (`ui/main_window.py:300,675`).
**Spec afetada:** [`satelites/requirements.md`](satelites/requirements.md) RF-06, [`trafego-adsb-ais/design.md`](trafego-adsb-ais/design.md)
**Pergunta:** Esses painéis devem voltar à interface ou ser removidos?
**Impacto:** Define se RF-06 de satélites fica Could ou sai da spec.

**Resposta:** Remover. Decisão do mantenedor (28/11/2026): apagar `SatellitePanel` (e a criação em `ui/main_window.py:300,675`) e `TrafficFeedsPanel`. A biblioteca orbital (`satellites.py`) fica, porque nada na resposta pede para apagá-la. ✅ Resolvida (código ainda não alterado).

---

## Pergunta 4

**Contexto:** `check_updates` está em `DEFAULTS` (`config.py:86`) e não é lido, também na v1.0.9; a verificação automática é controlada por `auto_update` (`ui/assist_panels.py:291`).
**Spec afetada:** [`atualizacao-ota/requirements.md`](atualizacao-ota/requirements.md), [`idiomas-e-configuracoes/requirements.md`](idiomas-e-configuracoes/requirements.md)
**Pergunta:** `check_updates` deve ser removido ou passar a desligar a verificação?
**Impacto:** Muda T-08 de atualizacao-ota e a lista de chaves de DEFAULTS.

**Resposta:** Manter a verificação. Leitura escolhida: a verificação automática continua ligada por padrão e `check_updates` passa a ser a chave que a liga ou desliga (os disparos de 12 s e do timer em `ui/main_window.py:734-736` só rodam se `check_updates` for verdadeiro). `auto_update` continua decidindo entre instalar sozinho ou perguntar (`ui/assist_panels.py:291`). A busca manual funciona sempre. Motivo: hoje a verificação roda sem nenhuma chave que a controle e `auto_update` já tem outro papel, então apagar `check_updates` deixaria o operador sem como desligar só a verificação. ✅ Resolvida (código ainda não alterado).

---

## Pergunta 5

**Contexto:** `decoders/tones.py` detecta CTCSS e DTMF, não DCS.
**Spec afetada:** [`tons-dtmf-ctcss/design.md`](tons-dtmf-ctcss/design.md)
**Pergunta:** DCS é desejado, ou fica explicitamente fora do escopo?
**Impacto:** Se fora de escopo, a lacuna vira 🟢 "não suportado por decisão".

**Resposta:** DCS fica dentro do escopo. Decisão do mantenedor (28/11/2026). Passa a ser requisito novo de `tons-dtmf-ctcss`, ainda não implementado. ✅ Resolvida.

---

## Pergunta 6

**Contexto:** Na v1.0.9, `crash_diagnostics.mark_window_close` e `mark_update_exit` existem e têm teste, mas nada no app os chama; o log de falhas não distingue fechamento por OTA de queda.
**Spec afetada:** [`diagnostico-e-recursos/requirements.md`](diagnostico-e-recursos/requirements.md), T-03
**Pergunta:** Esses marcadores devem ser ligados no `closeEvent` e na saída por OTA?
**Impacto:** Ligar ajuda a investigar o fechamento com falha no Windows (#8) e o P0 do OTA.

**Resposta:** Manter os marcadores e ligá-los: `mark_window_close` nas fases do `closeEvent` e `mark_update_exit` na saída por OTA. Decisão do mantenedor (28/11/2026). ✅ Resolvida (código ainda não alterado).
