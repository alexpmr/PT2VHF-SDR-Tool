# ACARS, Tarefas de Implementação

## Pré-requisitos
- [ ] `ChannelIQ` (canalização) e `engine.iq_listeners`
- [ ] Orquestração de modo ao vivo único (`trafego-adsb-ais` T-10)

## Tarefas

- [ ] T-01, Paridade, CRC Kermit e `parse_block`
  - Origem no legado: `pt2vhf/decoders/acars.py:26-111`
  - Critério de pronto: `test_acars_block_roundtrip_audio` e rejeição de CRC passam
  - Confiança: 🟢
- [ ] T-02, Correção de um caractere
  - Origem no legado: `pt2vhf/decoders/acars.py:114-128`
  - Critério de pronto: `test_acars_rejects_bad_crc_and_fixes_one_parity_error`
  - Confiança: 🟢
- [ ] T-03, `AcarsDemodulator` com janela de 2 s e deduplicação de 5 s
  - Origem no legado: `pt2vhf/decoders/acars.py:130-225`
  - Critério de pronto: bloco sintético decodificado nas duas polaridades
  - Confiança: 🟢
- [ ] T-04, `AcarsReceiver` com três canais e fila de 24
  - Origem no legado: `pt2vhf/decoders/acars.py:227-294`
  - Critério de pronto: `test_acars_receiver_decodes_all_three_channels_from_iq`
  - Confiança: 🟢
- [ ] T-05, Painel ACARS com CSV
  - Origem no legado: `pt2vhf/ui/acars_panel.py`
  - Critério de pronto: `test_live_controls_and_acars_panel`
  - Confiança: 🟢
- [ ] T-06, Homologar com RF real
  - Origem no legado: —
  - Critério de pronto: mensagens reais com matrícula e voo
  - Confiança: 🔴

## Lacunas Pendentes (🔴)
- Homologação com antena e tráfego real.
