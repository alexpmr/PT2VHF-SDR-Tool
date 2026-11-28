# Radiossonda RS41

## Visão Geral
Base: tag `v1.0.9`.

Decodifica radiossondas Vaisala RS41 a partir do **mesmo IQ** do SDR em uso: canaliza a frequência da sonda para IQ int16 de 48 kS/s e alimenta `fsk_demod` (LGPL-2.1) e `rs41mod` (GPL-3.0) do projeto radiosonde_auto_rx, **embarcados no Setup/Portable desde a v1.0.6** (licenças e fonte em `_internal/sonde_decoders`). Mostra quadros, posição, altitude e diagnóstico. **Estado: P0 aberto, sem prova com RF real.** 🔴

## Responsabilidades
- Validar fonte, frequência e binários antes de iniciar. 🟢
- Deslocar e decimar o canal da sonda para 48 kS/s sem travar a DSP. 🟢
- Rodar `fsk_demod | rs41mod` como processos sem shell e ler o JSON. 🟢
- Transformar quadros em `Track` e publicá-los na UI. 🟢
- Expor diagnóstico (blocos, bytes, quadros, erros, processos vivos). 🟢
- Capturar IQ de 48 kS/s para diagnóstico reproduzível. 🟢

## Regras de Negócio
- Frequência entre 400 e 406 MHz; senão `ValueError`. 🟢 `sonde_rx.py:94-96`
- IQ de entrada ≥ 2 × taxa de saída (96 kS/s para 48 kS/s); a sonda deve estar a mais de max(30 kHz, metade da taxa de saída) da borda da banda capturada. `ChannelIQ` virou canalizador genérico (taxa e corte configuráveis), reaproveitado por AIS e ACARS. 🟢 `sonde_rx.py:111-126,140-171`
- Exige receptor ligado e fonte física ou arquivo IQ; o simulador é recusado. 🟢 `ui/main_window.py:1733-1741`
- A UI sintoniza a frequência da sonda antes de iniciar. 🟢 `ui/main_window.py:1742`
- Canal centrado em 0 Hz (banda base), porque o `fsk_demod` atual usa máscara de −5 a +5 kHz. 🟢 `sonde_rx.py:30,131-137`, commit fa10118. 🟡 A docstring do módulo ainda fala em FI +12 kHz (dívida D9 continua na v1.0.9, `sonde_rx.py:3`).
- Taxas múltiplas de 48 kS/s usam IIR de 10ª ordem (19 kHz) e seleção com fase contínua; outras usam `resample_poly` com histórico. 🟢 `sonde_rx.py:66-168`
- Saída int16 LE intercalada com escala 30 000. 🟢 `sonde_rx.py:131-137`
- Comandos: `fsk_demod --cs16 -b -5000 -u 5000 -s --mask 5000 --nsym=300 -p 5 --stats=5 2 48000 4800 - -` e `rs41mod --ptu2 --json --jsnsubfrm1 --softin -i --jsn_cfq <Hz>`. 🟢 `sonde_rx.py:98-103`
- Binários: caminho do operador > cópia embarcada (`sonde_decoders/` do PyInstaller ou `packaging/`) > PATH; um caminho preenchido e errado **não** cai para outra cópia; nunca baixados nem executados para descobrir. Ausente: "… indisponível (…). Reinstale o PT2VHF SDR Tool, limpe o campo para usar a cópia embarcada ou indique o executável." 🟢 `sonde_rx.py:33-91`
- Botões "Verificar decodificadores" (localiza sem executar e diz EMBARCADO, LOCALIZADO ou AUSENTE) e "Copiar diagnóstico" (só texto da tela, sem IQ). Presença dos binários não prova decodificação real. 🟢 `ui/sonde_decoder_panel.py:61-68,105-144`
- Autoteste do executável: no pacote congelado exige os dois binários embarcados e roda o pipeline sintético IQ → `fsk_demod` → `rs41mod` (≥ 2 quadros JSON com id `T1234567`). Sintético, não é homologação. 🟢 `sonde_rx.py:409-449`, `sonde_synth.py:1-6`, `app.py:190-203`
- A thread DSP só copia o bloco para uma fila de 12; fila cheia conta `dropped`. Mudança de taxa durante a decodificação conta como perda e pede reinício. 🟢 `sonde_rx.py:239-253`
- Linhas que não começam com `{` são ignoradas; JSON inválido conta `invalid_json`; quadro sem posição conta `unpositioned_frames` e vai para `sonde_frame`. 🟢 `sonde_rx.py:286-312`
- stderr com "error", "usage" ou "invalid" vira status; linhas com SNR/stats viram `last_demod_stats`. 🟢 `sonde_rx.py:318-333`
- Captura: 1 a 60 s (padrão 20 s) de IQ 48 kS/s; só uma por vez. 🟢 `sonde_rx.py:352-378`
- Parar: termina os processos e mata após 1 s. 🟢 `sonde_rx.py:380-396`
- IQ recebido ou sinal no waterfall não provam telemetria; só serial, quadro, posição e altitude no mapa com RF real. 🔴 CLAUDE.md

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Iniciar RS41 na frequência escolhida | Must | Processos vivos e status "aguardando quadros válidos" |
| RF-02 | Recusar condições inválidas | Must | Mensagens para receptor desligado, simulador, faixa e binário ausente |
| RF-03 | Publicar posição e altitude | Must | Evento `sonde_rx` com `Track` |
| RF-04 | Mostrar quadros sem posição | Should | Evento `sonde_frame` |
| RF-05 | Diagnóstico | Must | `diagnostics()` com contadores |
| RF-06 | Captura IQ | Should | Arquivo int16 LE 48 kS/s |
| RF-07 | Homologação com RF real | Must | 🔴 pendente |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Responsividade | DSP só enfileira; conversão e escrita em thread própria | `sonde_rx.py:239-283` | 🟢 |
| Segurança | Subprocessos sem shell, sem janela no Windows | `sonde_rx.py:210-221` | 🟢 |
| Segurança | Sem download automático de binários | `sonde_rx.py:80-91` | 🟢 |
| Disponibilidade | Encerramento com timeout de 1 s e kill | `sonde_rx.py:391-396` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado o receptor desligado
Quando o operador inicia RS41
Então aparece "Ligue primeiro o receptor SDR. O waterfall isolado não decodifica."

Dado o simulador como fonte
Quando o operador inicia RS41
Então aparece "Selecione um receptor físico ou um arquivo IQ gravado."

Dado fsk_demod ausente do PATH
Quando o operador inicia RS41
Então aparece a orientação para instalar os demoduladores do radiosonde_auto_rx

Dado 405,1 MHz
Quando build_decoder_commands é chamado com 410 MHz
Então levanta "A recepção RS41 configurada suporta a faixa 400–406 MHz"

Dado uma RS41 real em voo dentro do alcance
Quando a decodificação roda por 5 minutos
Então o serial, o número do quadro, a posição e a altitude aparecem no mapa
# 🔴 cenário de homologação, nunca demonstrado
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Pipeline e validações | Must | P0 do BACKLOG |
| Diagnóstico e captura | Must | Necessários para fechar o P0 |
| Homologação RF | Must | Critério de aceite |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/sonde_rx.py` | `locate_binary`, `bundled_binary`, `find_binary`, `build_decoder_commands`, `ChannelIQ`, `RS41Receiver`, `synthetic_pipeline_check`, `OUTPUT_RATE`, `SIGNAL_OFFSET_HZ` | 🟢 |
| `pt2vhf/sonde_synth.py` | `rs41_frame`, `rs41_iq`, `crc16` (sinal de teste) | 🟢 |
| `pt2vhf/app.py` | autoteste RS41 sintético | 🟢 |
| `tests/test_v106_bundled_sonde_decoders.py` | localização, licenças, sintético ponta a ponta | 🟢 |
| `pt2vhf/traffic.py` | `parse_radiosondes` | 🟢 |
| `pt2vhf/ui/sonde_decoder_panel.py` | `SondeDecoderPanel`, `verify_tools`, `copy_diagnostics` | 🟢 |
| `pt2vhf/ui/main_window.py` | `_start_sonde`, `_stop_sonde`, eventos `sonde_*` | 🟢 |
| `pt2vhf/engine.py` | `iq_listeners` | 🟢 |
