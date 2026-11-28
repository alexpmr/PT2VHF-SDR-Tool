# Memórias e favoritos, Tarefas de Implementação

## Pré-requisitos
- [ ] Diretório de configuração (ver `idiomas-e-configuracoes`)
- [ ] Sintonia e modo da MainWindow

## Tarefas

- [ ] T-01, `Band`, `BAND_PLAN` e `band_for`
  - Origem no legado: `pt2vhf/memory.py:12-62`
  - Critério de pronto: 145,5 MHz → "2 m"; 300 MHz → None
  - Confiança: 🟢
- [ ] T-02, `MemoryChannel` e `MemoryBank` com JSON
  - Origem no legado: `pt2vhf/memory.py:64-188`
  - Critério de pronto: ida e volta preserva todos os campos
  - Confiança: 🟢
- [ ] T-03, Gravação atômica e load tolerante a JSON corrompido
  - Origem no legado: dívida D4 (`memory.py:131-143`)
  - Critério de pronto: arquivo truncado não impede a abertura e gera backup
  - Confiança: 🟡 (melhoria, não comportamento atual)
- [ ] T-04, Importação e exportação CHIRP
  - Origem no legado: `pt2vhf/memory.py:189-230`
  - Critério de pronto: tabela de modos e tons
  - Confiança: 🟢
- [ ] T-05, Pacotes prontos
  - Origem no legado: `pt2vhf/presets.py`
  - Critério de pronto: 8 pacotes, sem duplicar
  - Confiança: 🟢
- [ ] T-06, Regiões
  - Origem no legado: `pt2vhf/memory_regions.py`
  - Critério de pronto: validação de nome e gravação atômica
  - Confiança: 🟢
- [ ] T-07, Barra de favoritos e chamada de memória
  - Origem no legado: `pt2vhf/ui/listening.py:24-119`, `ui/main_window.py:1461-1473`
  - Critério de pronto: clique chama; menu remove
  - Confiança: 🟢
- [ ] T-08, Pilha por banda
  - Origem no legado: `pt2vhf/ui/main_window.py:1217-1254`
  - Critério de pronto: até 3 entradas e alternância
  - Confiança: 🟢
- [ ] T-09, Favoritos em menu suspenso ordenados por uso
  - Origem no legado: `pt2vhf/ui/listening.py:24-119`, `pt2vhf/memory.py:81-90,160-164`, `pt2vhf/ui/main_window.py:1444-1460`
  - Critério de pronto: `test_v109_backlog.py` (favoritos) passa
  - Confiança: 🟢
- [ ] T-10, Atalhos de banda com `quick_freq` e migração da tecla 915 MHz
  - Origem no legado: `pt2vhf/memory.py:15-53`, `pt2vhf/config.py:107-114`
  - Critério de pronto: `test_band_presets_v1.py` passa
  - Confiança: 🟢
- [ ] TT-01, Banco e pacotes (`tests/test_memory_engine.py`, `tests/test_scanner_presets.py`)
- [ ] TT-02, CHIRP ida e volta
- [ ] TT-03, Regiões (`tests/test_v080_integrations.py`)

## Ordem Sugerida
1. T-01 e T-02.
2. T-04 a T-06.
3. T-07 e T-08, UI.
4. T-03 só se aprovado; T-09 e T-10 já estão na v1.0.9.

## Lacunas Pendentes (🔴)
- Decidir o tratamento de JSON corrompido (backup, aviso).
