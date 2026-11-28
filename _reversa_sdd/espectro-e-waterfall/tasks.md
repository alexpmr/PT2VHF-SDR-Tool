# Espectro e waterfall, Tarefas de Implementação

## Pré-requisitos
- [ ] Engine entregando blocos (ver `demodulacao-e-audio`)
- [ ] pyqtgraph disponível

## Tarefas

- [ ] T-01, `compute_spectrum` com janela em cache e média de quadros
  - Origem no legado: `pt2vhf/dsp/receiver.py:183-210`
  - Critério de pronto: tom em +100 kHz aparece no bin certo
  - Confiança: 🟢
- [ ] T-02, Produção de linhas na engine por `wf_speed`
  - Origem no legado: `pt2vhf/engine.py:369-377`
  - Critério de pronto: 20 linhas/s com `wf_speed = 20`
  - Confiança: 🟢
- [ ] T-03, Widget com espectro, cascata, eixo em MHz e paletas
  - Origem no legado: `pt2vhf/ui/waterfall.py:22-175`
  - Critério de pronto: 6 paletas e eixo legível
  - Confiança: 🟢
- [ ] T-04, `add_line` com redução, deslocamento de histórico, média e pico
  - Origem no legado: `pt2vhf/ui/waterfall.py:449-506`
  - Critério de pronto: mudança de centro desloca as colunas
  - Confiança: 🟢
- [ ] T-05, Clique, duplo clique, arraste da banda passante e pan
  - Origem no legado: `pt2vhf/ui/waterfall.py:509-600`, `pt2vhf/ui/main_window.py:601-607,1989-2001,2059` (`select_transmission`, `select_transmission_centered`, `_pan_to`)
  - Critério de pronto: `tests/test_waterfall_click_to_tune.py` passa
  - Confiança: 🟢
- [ ] T-06, Níveis manual e automático, atalho Ctrl+L
  - Origem no legado: `pt2vhf/ui/waterfall.py:178-195`, `ui/main_window.py:753,2364`
  - Critério de pronto: percentis aplicados
  - Confiança: 🟢
- [ ] T-07, Auto de níveis contínuo
  - Origem no legado: `pt2vhf/ui/main_window.py:418-421,690-694,2345-2357`
  - Critério de pronto: `test_auto_levels_button_is_a_persistent_toggle` passa
  - Confiança: 🟢
- [ ] T-08, Zoom FFT com DDC contínuo
  - Origem no legado: `pt2vhf/dsp/zoom.py`, `pt2vhf/engine.py:235-245,370-383`
  - Critério de pronto: testes de zoom de `test_v109_backlog.py` passam, sem alias fora da vista
  - Confiança: 🟢
- [ ] T-09, Rasterização por vista com potência média
  - Origem no legado: `pt2vhf/ui/waterfall.py:284-385`
  - Critério de pronto: `test_v106_waterfall_sidebar.py` passa
  - Confiança: 🟢

## Tarefas de Teste

- [ ] TT-01, Clique dentro e fora do IQ (`tests/test_waterfall_click_to_tune.py`)
- [ ] TT-02, Duplo clique com sintonia recusada
- [ ] TT-03, Deslocamento de histórico ao mudar o centro

## Ordem Sugerida
1. T-01 e T-02 (dados).
2. T-03 e T-04 (desenho).
3. T-05 e T-06 (interação).
4. T-07 a T-09 (v1.0.x).

## Lacunas Pendentes (🔴)
- Homologar o zoom FFT e o Auto contínuo com RF real em UHF (relato de tela preta acima de 800 MHz).
