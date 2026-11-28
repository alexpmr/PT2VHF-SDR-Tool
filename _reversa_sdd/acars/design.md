# ACARS, Design Técnico

## Interface

| Símbolo | Assinatura | Retorno | Observação |
|---------|-----------|---------|------------|
| `AcarsReceiver` | `(sample_rate, on_message, on_status=None, freqs=ACARS_FREQS_HZ)` | — | `start`, `feed(iq, center, fs)`, `stop`, `diagnostics()` |
| `AcarsDemodulator` | `(rate=48000)` | — | `process(audio) -> list[dict]`, `flush()` |
| `parse_block` | `(body, crc_bytes)` | `dict \| None` | Paridade e CRC |
| `synth_acars_iq` | `(blocks, sample_rate, center_hz, …)` | IQ | Sinal de teste |
| `AcarsPanel` | `()` | — | Sinais `startRequested`, `stopRequested`; `add_message`, `running` |

Mensagem entregue: `{mode, reg, ack, label, block_id, text, end, msg_no?, flight?, corrected?, freq_mhz, timestamp}`.

## Fluxo Principal
1. `_start_live("ACARS")` para o modo anterior, sintoniza 131,550 MHz em AM e cria o receptor. 🟢
2. A engine entrega cada bloco IQ a `feed`, que só copia para a fila. 🟢
3. A thread canaliza as três frequências, demodula e chama `on_message`, que vira evento `live_acars`. 🟢
4. O tick da UI adiciona a linha na tabela. 🟢

## Fluxos Alternativos
- **Receptor desligado ou simulador:** mensagem no painel e nada inicia. 🟢
- **Frequência fora da banda:** `last_error`; as outras seguem. 🟢

## Decisões de design
- Decodificador próprio em vez de acarsdec, para não depender de binário externo. 🟢 `decoders/acars.py:1-9`
- Mesmo SDR, um modo por vez (decisão do operador registrada em memória do projeto). 🟢 código; 🟡 motivo

## Lacunas
- 🔴 Nunca demonstrado com aeronave real.
- 🟡 Custo de CPU de 3 canais × 16 fases não medido.
