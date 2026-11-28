# Tráfego ADS-B e AIS, Tarefas de Implementação

## Pré-requisitos
- [ ] Decodificadores externos para teste manual (opcional)

## Tarefas

- [ ] T-01, `Track` com validação
  - Origem no legado: `pt2vhf/traffic.py:24-55`
  - Critério de pronto: lat 91 levanta `ValueError`
  - Confiança: 🟢
- [ ] T-02, `parse_adsb` com conversões e filtros
  - Origem no legado: `pt2vhf/traffic.py:57-90`
  - Critério de pronto: critério de aceitação de unidades
  - Confiança: 🟢
- [ ] T-03, `parse_radiosondes` tolerante a formatos
  - Origem no legado: `pt2vhf/traffic.py:93-135`
  - Critério de pronto: os quatro formatos aceitos
  - Confiança: 🟢
- [ ] T-04, `AISDecoder` com checksum, fragmentos e tipos 1/2/3/5/18/19
  - Origem no legado: `pt2vhf/traffic.py:138-247`
  - Critério de pronto: mensagem de 2 fragmentos decodificada
  - Confiança: 🟢
- [ ] T-05, `load_traffic` com limites de 2 MB e 8 MB
  - Origem no legado: `pt2vhf/traffic.py:250-273`
  - Critério de pronto: limites testados
  - Confiança: 🟢
- [ ] T-06, Exportações
  - Origem no legado: `pt2vhf/traffic.py:275-362`
  - Critério de pronto: GPX/KML válidos e escapados
  - Confiança: 🟢
- [ ] T-07, `SourceTab` com atualização de 5 s
  - Origem no legado: `pt2vhf/ui/traffic_panel.py:24-235`
  - Critério de pronto: auto liga e desliga
  - Confiança: 🟢

- [ ] T-08, Demodulador e decodificador ADS-B nativos
  - Origem no legado: `pt2vhf/decoders/modes.py`
  - Critério de pronto: vetores públicos, correção de 1 bit e IQ sintético de `test_v106_live_decoders.py`
  - Confiança: 🟢
- [ ] T-09, AIS ao vivo com AIS-catcher e servidor rtl_tcp local
  - Origem no legado: `pt2vhf/ais_rx.py`
  - Critério de pronto: servidor só aceita loopback; ponta a ponta sintético passa
  - Confiança: 🟢
- [ ] T-10, Orquestração de um modo ao vivo por vez
  - Origem no legado: `pt2vhf/ui/main_window.py:1791-1880`
  - Critério de pronto: `test_main_window_live_mode_one_at_a_time` passa
  - Confiança: 🟢
- [ ] T-11, Homologar ADS-B e AIS com antena real
  - Origem no legado: —
  - Critério de pronto: aeronave e navio reais na tabela e no mapa
  - Confiança: 🔴

## Tarefas de Teste

- [ ] TT-01, Parsers (`tests/test_v080_integrations.py`)
- [ ] TT-02, Limites de tamanho
- [ ] TT-03, Escape nas exportações

## Ordem Sugerida
1. T-01 a T-05.
2. T-06.
3. T-07.

## Lacunas Pendentes (🔴)
- Homologar ADS-B e AIS ao vivo com RF real.
- Remover `TrafficFeedsPanel` (decisão do mantenedor (28/11/2026); aguarda autorização para mudar o código).
