# ACARS

## Visão Geral
Base: tag `v1.0.9`.

Decodifica mensagens ACARS de aeronaves (VHF AM, MSK 2400 bit/s) nas três frequências usadas no Brasil, 131,550, 131,725 e 131,825 MHz, a partir do IQ do SDR atual, com decodificador próprio em NumPy e sem programas externos. Só recebe; nada é transmitido. Um modo ao vivo por vez, compartilhado com ADS-B e AIS ([trafego-adsb-ais](../trafego-adsb-ais/requirements.md)). 🟢

## Responsabilidades
- Canalizar as três frequências do mesmo IQ e demodular AM. 🟢
- Detectar tons, sincronismo, paridade e CRC e montar os blocos. 🟢
- Mostrar as mensagens em tabela e exportar CSV. 🟢

## Regras de Negócio
- Frequências fixas 131,550 / 131,725 / 131,825 MHz; cabem juntas em 2,4 MS/s; o SDR é sintonizado em 131,550 MHz com modo AM. 🟢 `decoders/acars.py:19`, `ui/main_window.py:1804,1827-1828`
- Cada frequência é canalizada para 48 kHz (corte 8 kHz) e a envoltória AM vai ao demodulador. 🟢 `decoders/acars.py:230-280`
- Demodulação: banda 600–3000 Hz por FFT, discriminador por produto conjugado com média por bit, melhor fase de 16 testadas, tom acima de 1800 Hz = 2400 Hz; MSK diferencial (bit = anterior XOR (1 − tom)), testando as duas polaridades. Janela de 2 s com passo de 1 s. 🟢 `decoders/acars.py:130-203`
- Quadro: sincronismo `+*` SYN SYN SOH; bloco termina em ETX ou ETB em até 240 bytes; mínimo 12 caracteres. 🟢 `decoders/acars.py:22-23,205-225`
- Só entrega bloco com paridade ímpar em todos os caracteres e BCS CRC-16 Kermit válido; corrige 1 bit em **um único** caractere com paridade errada se o CRC confirmar (marca `corrected`). 🟢 `decoders/acars.py:91-128`
- Campos: modo, matrícula (sem pontos à esquerda), ACK (NAK se 0x15), label (DEL vira "d"), bloco, texto; em enlace descendente (bloco numérico) extrai número da mensagem e voo. 🟢 `decoders/acars.py:91-111`
- Mensagem repetida (mesma matrícula, label, bloco e texto) em até 5 s é descartada. 🟢 `decoders/acars.py:189-199`
- Frequência fora da banda capturada: registrada em `last_error` e ignorada; as demais continuam. 🟢 `decoders/acars.py:270-274`
- Thread própria `acars-demod`, fila de 24 blocos; fila cheia ou taxa diferente contam em `dropped`. 🟢 `decoders/acars.py:227-260`
- Painel "ACARS" em Decodificação: colunas Hora, MHz, Matrícula, Voo, Label, Bloco, Nº msg, Texto; Exportar CSV e Limpar. 🟢 `ui/acars_panel.py:15-80`, `ui/main_window.py:179,192`

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Receber as três frequências juntas | Should | Mensagem sintética em cada uma é decodificada |
| RF-02 | Só blocos íntegros | Must | CRC errado é rejeitado |
| RF-03 | Corrigir 1 erro de paridade | Could | Bloco com 1 caractere errado é recuperado |
| RF-04 | Tabela e CSV | Should | Colunas listadas |
| RF-05 | Um modo ao vivo por vez | Must | Iniciar ACARS para ADS-B/AIS |
| RF-06 | Homologação com RF real | Must | 🔴 pendente |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Responsividade | Decodificação fora da thread DSP, fila limitada | `decoders/acars.py:227-280` | 🟢 |
| Segurança | Sem binário externo, só recepção | `decoders/acars.py:1-9` | 🟢 |
| CPU | Três canais e 16 fases por janela | `decoders/acars.py:176-183` | 🟡 custo não medido |

## Critérios de Aceitação

```gherkin
Dado o receptor físico ligado a 2,4 MS/s
Quando o operador clica "Receber ACARS"
Então o SDR vai para 131,550 MHz AM e a tabela recebe mensagens das três frequências

Dado um bloco ACARS com CRC errado
Quando é demodulado
Então não aparece na tabela

Dado um bloco com um caractere de paridade errada e CRC válido após corrigir
Quando é demodulado
Então aparece marcado como corrigido

Dado o simulador como fonte
Quando o operador tenta iniciar ACARS
Então aparece "Selecione um receptor físico ou um arquivo IQ gravado."
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Integridade e modo único | Must | Evita dados falsos e conflito de sintonia |
| Recepção e tabela | Should | Recurso entregue na v1.0.6 |
| Correção de paridade | Could | Ganho marginal |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/decoders/acars.py` | `AcarsDemodulator`, `AcarsReceiver`, `parse_block`, `_fix_one_char`, `crc_kermit`, `odd_parity`, `build_block`, `synth_acars_iq` | 🟢 |
| `pt2vhf/ui/acars_panel.py` | `AcarsPanel` | 🟢 |
| `pt2vhf/ui/main_window.py` | `_start_live("ACARS")`, `_handle_live_event` | 🟢 |
| `pt2vhf/sonde_rx.py` | `ChannelIQ` (canalização compartilhada) | 🟢 |
| `tests/test_v106_live_decoders.py` | testes ACARS | 🟢 |
