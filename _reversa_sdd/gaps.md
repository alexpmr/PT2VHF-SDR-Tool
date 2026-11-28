# Lacunas pendentes — PT2VHF SDR Tool

> Gerado pelo Revisor em 28/11/2026, atualizado na re-extração sobre a tag `v1.0.9`. Lacunas que continuam abertas depois da revisão. As que dependem de decisão estão em [questions.md](questions.md); as demais dependem de teste com hardware real e não se resolvem por resposta.

## Base da extração
- 🟢 Specs re-extraídas sobre a tag `v1.0.9` (SHA b64aebe), a versão publicada. Pergunta 1 resolvida.

## Homologação com hardware real (não respondível por chat)
| Unit | Lacuna |
|---|---|
| radiossonda-rs41 | Serial, posição e altitude de uma RS41 real no mapa (P0) |
| atualizacao-ota | Atualização ponta a ponta no Windows real, instalador e portátil (P0) |
| cat-rigctl | Leitura e escrita com transceptor e rigctld reais |
| display-e-instrumentos | Calibração do S-meter (offset −45 dB nominal); homologação visual do LCD |
| demodulacao-e-audio | Qualidade de áudio por modo com RF real |
| aprs-packet | Taxa de decodificação com RF real |
| assistente-de-sintonia | Acerto do AUTO com RF real |
| scanner-e-ocupacao | Detecção com antenas e sinais reais |
| reducao-de-ruido-neural | Qualidade, CPU e latência do RNNoise |
| legendas-e-transcricao | Qualidade do Whisper e reconhecimento de indicativos |
| recepcao-sdr | Watchdog com rtl_tcp e SoapySDR sob falha; HF do V4/V4L (amostragem direta e upconverter); SDRplay RSP |
| trafego-adsb-ais | ADS-B nativo e AIS-catcher com antena real (só sintéticos no autoteste) |
| acars | Mensagens ACARS reais em 131,550/131,725/131,825 MHz |
| espectro-e-waterfall | Zoom FFT e Auto contínuo com sinais reais |
| diagnostico-e-recursos | Causa do fechamento com falha no Windows (#8); sonda cobre só Qt sintético |

## Defeitos ou riscos de código registrados
- 🔴 `memorias-e-favoritos`: JSON de memórias corrompido impede a abertura do programa (`memory.py:131-143`).
- 🔴 `recepcao-sdr`: `SourceError` de rtl_tcp/SoapySDR fora da faixa não é tratado (dívida D2).
- 🔴 `painel-web`: falta teste que garanta que nenhuma rota de escrita apareça.

- 🟡 `diagnostico-e-recursos`: `mark_window_close` e `mark_update_exit` sem chamador; decidido ligar (Pergunta 6).
- 🟡 `radiossonda-rs41`: docstring D9 ainda desatualizada.

## Backlog
- 🟢 Auto contínuo, favoritos por uso em menu suspenso, ADS-B e ACARS nativos e zoom FFT estão implementados na v1.0.9 (código e testes sintéticos); falta homologação com RF real (tabela acima).

## Decisões de 28/11/2026 (Perguntas 2 a 6), código ainda não alterado
- Remover iGate órfão (`aprs_igate.py`, `ui/igate_panel.py`).
- Remover `SatellitePanel` e `TrafficFeedsPanel`; biblioteca orbital fica.
- `check_updates` liga ou desliga a verificação automática; `auto_update` segue para instalar ou perguntar.
- DCS entra no escopo de `tons-dtmf-ctcss` (novo, 🔴).
- Ligar `mark_window_close` e `mark_update_exit`.
