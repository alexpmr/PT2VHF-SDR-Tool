# Espectro e waterfall

## Visão Geral
Base: tag `v1.0.9`.

Mostra o espectro médio e a cascata (waterfall) do IQ adquirido, com marcação do VFO e da banda passante, e permite sintonizar clicando, arrastando e usando o zoom. 🟢

## Responsabilidades
- Calcular o espectro por FFT a partir dos blocos IQ, na thread DSP. 🟢
- Desenhar a curva média, o pico (peak hold) e a cascata com paletas. 🟢
- Converter um ponto da tela em frequência, só dentro do IQ adquirido. 🟢
- Sintonizar por clique, duplo clique (sintoniza e centraliza), arraste da banda passante e arraste da vista (pan). 🟢
- Ajustar níveis (piso/teto) manual ou automaticamente. 🟢
- Mostrar marcadores (memórias, acertos), receptores extras e faixas do plano de bandas. 🟢

## Regras de Negócio
- Uma linha de espectro a cada `1/wf_speed` s (padrão 20 linhas/s), com até 6 quadros FFT médios por bloco, janela Blackman-Harris. 🟢 `engine.py:369-377`, `dsp/receiver.py:183-196`
- Espectro em dBFS com `fftshift` (−fs/2..+fs/2). 🟢 `dsp/receiver.py:185`
- Tamanho da FFT padrão 4096 (`fft_size`). 🟢 `config.py:60`
- A cascata guarda 400 linhas na resolução nativa da FFT (float16); só a faixa visível é rasterizada, até 2048 colunas (1,5 × a largura da tela). Com mais bins que colunas, cada coluna é a **potência média** dos bins (não mais o máximo, que levantava o piso de ruído); com menos bins, repete o bin nativo. 🟢 `ui/waterfall.py:56,68-72,284-365` (mudou na v1.0.6, `tests/test_v106_waterfall_sidebar.py`)
- Ao mudar o centro, o histórico não é apagado: cada linha antiga é redesenhada na sua posição RF original; zoom, pan e redimensionamento redesenham o histórico sem perder bins. 🟢 `ui/waterfall.py:340-385`
- Curva média com alfa 0,5 (`spectrum_avg`). 🟢 `ui/waterfall.py:58`
- Níveis padrão −110 a −40 dB; teto mínimo = piso + 5 dB. 🟢 `config.py:61-62`, `ui/waterfall.py:178-180`
- Níveis automáticos: piso = percentil 20 − 8 dB; teto = max(percentil 99,8 + 8, piso + 30), calculados sobre o espectro do zoom quando ele está ativo. Ctrl+L aplica uma vez. 🟢 `ui/waterfall.py:188-195`, `ui/main_window.py:753`
- **Auto contínuo** (v1.0.9): o botão "Auto" é um liga/desliga persistente (`wf_auto_levels`, padrão ligado) que reaplica os níveis a cada 1 s com o receptor ligado; mexer no piso ou teto manualmente desliga o Auto. 🟢 `ui/main_window.py:418-421,690-694,2305-2307,2345-2357`, `config.py:63`
- **Zoom FFT** (v1.0.9): quando a FFT nativa tem menos de 1024 bins na vista (e a vista × 1,5 cabe em 98% da banda), a engine faz um DDC da faixa visível (NCO contínuo, FIR polifásico ÷8 + Chebyshev II de ordem 10 com 80 dB), cobrindo 1,5 × a vista, e uma FFT própria de 1024–16384 pontos (~2048 bins na tela). Só roda enquanto há zoom; pan pequeno reaproveita o DDC; vista inteira desliga. 🟢 `dsp/zoom.py:20-143`, `engine.py:70-74,235-245,370-383`, `ui/main_window.py:695,2359-2362`, `ui/waterfall.py:410-447`
- Zoom pela roda nunca mostra largura maior que a banda amostrada. 🟢 `ui/waterfall.py:233-239`
- Botão "Ocultar painel" ao lado da barra do waterfall esconde Volume, AGC, Equalizador e Gravação sem parar o SDR (Ctrl+Shift+A), persistido em `QSettings` `audio_panel`. 🟢 `ui/main_window.py:263-274,564-569,2593,2746`
- Clique só vale dentro de [centro − fs/2, centro + fs/2]; a frequência é arredondada ao passo e recusada se o arredondamento cair fora. 🟢 `ui/waterfall.py:509-527`
- Clique simples no espectro, dentro da banda passante, não sintoniza (reservado às alças). 🟢 `ui/waterfall.py:546-550`
- Duplo clique no espectro = zoom total; duplo clique na cascata = sintoniza e centraliza, só se a sintonia for aceita. 🟢 `ui/waterfall.py:537-544`, `ui/main_window.py:1994-2001`
- Arrastar a banda passante inteira sintoniza; mudar a largura emite `passbandChanged`. 🟢 `ui/waterfall.py:568-584`
- Pan para fora da faixa recebida pede novo centro, se o deslocamento > 10% de fs e a vista < 1,05·fs, e se a fonte for sintonizável e o centro não estiver preso. 🟢 `ui/waterfall.py:556-566`, `ui/main_window.py:2059-2071`
- Roda do mouse com Ctrl sintoniza por passo; sem Ctrl, zoom. 🟢 `ui/waterfall.py:590`
- Paletas: Kiwi, SDR#, Fósforo, Âmbar, Cinza, Inferno. 🟢 `ui/waterfall.py:22-33`

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Espectro e cascata atualizados em tempo real | Must | Linha nova a cada 1/`wf_speed` s |
| RF-02 | Clique sintoniza no IQ adquirido | Must | Clique fora da faixa não muda o VFO |
| RF-03 | Duplo clique sintoniza e centraliza | Must | Sintonia recusada não move a vista |
| RF-04 | Arrastar e redimensionar a banda passante | Must | Arrastar move o VFO; alças mudam a largura |
| RF-05 | Pan que retunea o SDR | Should | Vista fora da faixa gera novo centro |
| RF-06 | Níveis manual e automático | Must | Ctrl+L aplica os percentis |
| RF-07 | Peak hold e limpar pico | Should | Curva de pico acumula o máximo |
| RF-08 | Paletas de cores | Should | 6 paletas selecionáveis |
| RF-09 | Marcadores, extras e faixas de banda | Should | Aparecem nas frequências certas |
| RF-10 | Manter o VFO centralizado (opcional) | Could | `wf_keep_vfo_centered` |
| RF-11 | Auto de níveis contínuo | Should | Botão Auto persistente, reaplica a cada 1 s 🟢 |
| RF-12 | Zoom FFT da faixa visível | Should | Com 10 kHz de vista, ~2048 bins em vez de ~137 🟢 |
| RF-13 | Ocultar o painel lateral | Could | Ctrl+Shift+A, sem parar o SDR 🟢 |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Performance | FFT na thread DSP, limitada a 6 quadros por bloco | `engine.py:374` | 🟢 |
| Performance | Cascata rasterizada só na vista, até 2048 colunas, por potência média | `ui/waterfall.py:284-365` | 🟢 |
| Performance | DDC do zoom só enquanto há zoom | `engine.py:235-245` | 🟢 |
| Memória | Histórico nativo em float16 (~26 MB com 400 × 32768) | `ui/waterfall.py:68-72` | 🟢 |
| Responsividade | Widgets atualizados só na thread principal pelo tick | `ui/main_window.py:_tick` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado o receptor centrado em 145,800 MHz a 2,4 MS/s
Quando o operador clica na cascata em 145,512 MHz com passo de 12,5 kHz
Então o VFO vai para 145,5125 MHz

Dado o mesmo receptor
Quando o operador clica em 147,500 MHz, fora do IQ adquirido
Então nada é sintonizado

Dado um duplo clique na cascata numa frequência que o SDR recusa
Quando a sintonia falha
Então a vista não é centralizada

Dado um espectro com ruído de -100 dB e um sinal de -50 dB
Quando o operador pressiona Ctrl+L
Então o piso fica perto de -108 dB e o teto acima de -42 dB

Dado o Auto ligado
Quando o operador muda o piso manualmente
Então o Auto desliga e o valor manual fica

Dado 2,4 MS/s, FFT 32768 e uma vista de 10 kHz
Quando o zoom FFT entra
Então duas portadoras a 20 Hz uma da outra aparecem separadas
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Espectro, cascata e clique para sintonizar | Must | Principal forma de navegar |
| Arraste da banda passante e níveis | Must | Uso constante |
| Pan, peak hold, paletas, marcadores | Should | Conforto |
| Auto contínuo, zoom FFT | Should | Entregues na v1.0.9 |
| VFO centralizado, ocultar painel | Could | Opcional |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/dsp/receiver.py` | `compute_spectrum`, `_window` | 🟢 |
| `pt2vhf/engine.py` | `process_block` (trecho de espectro), `wf_lines`, `spectrum`, `fft_size`, `wf_speed` | 🟢 |
| `pt2vhf/ui/waterfall.py` | `SpectrumWaterfall`, `COLORMAPS`, `make_lut`, `MHzAxis` | 🟢 |
| `pt2vhf/ui/main_window.py` | `select_transmission_centered`, `_pan_to`, `_auto_levels`, `_auto_levels_toggled`, `_auto_levels_tick`, `_wf_view_changed`, `_center_waterfall` | 🟢 |
| `pt2vhf/dsp/zoom.py` | `ZoomSpectrum`, `zoom_needed`, `native_bins_in_view` | 🟢 |
| `tests/test_v109_backlog.py`, `tests/test_v106_waterfall_sidebar.py` | zoom, Auto, rasterização, painel | 🟢 |
