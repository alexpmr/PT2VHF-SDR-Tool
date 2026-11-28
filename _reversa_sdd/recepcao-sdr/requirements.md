# Recepção SDR

## Visão Geral
Base: tag `v1.0.9`.

Aquisição contínua de amostras IQ de um receptor SDR (RTL-SDR local, rtl_tcp, SoapySDR, SDRplay/MSi-SDR via SoapySDR, arquivo WAV IQ ou simulador) e entrega em blocos à engine DSP, com sintonia segura do centro e recuperação automática do dongle. 🟢

## Responsabilidades
- Abrir, configurar e fechar a fonte IQ escolhida pelo operador. 🟢
- Entregar blocos `complex64` numa fila limitada, sem bloquear a thread DSP. 🟢
- Aplicar frequência central, ganho, PPM, bias-T e amostragem direta. 🟢
- Recusar frequências fora do alcance do hardware, com mensagem explicativa. 🟢
- Detectar travamento ou ausência de amostras e reconectar o RTL-SDR. 🟢
- Instalar o driver WinUSB no Windows quando necessário. 🟢

## Regras de Negócio
- Fila de 32 blocos; cheia, descarta o mais antigo e incrementa `dropped`. 🟢 `sources/base.py:60`
- Bloco = max(16384, ⌊fs/20/16384⌋·16384), cerca de 20 blocos/s. 🟢 `sources/base.py:39`
- Taxas aceitas: 240 k, 960 k, 1,2 M, 1,44 M, 1,92 M, 2,4 M e 2,88 MS/s (múltiplos de 240 kHz). 🟢 `dsp/receiver.py:17`
- A UI nunca chama a librtlsdr diretamente; tudo passa por fila e thread de controle. 🟢 `sources/rtlsdr_source.py:1`
- Watchdog: sem blocos por `STALL_S` = 2 s ou comando sem retorno por `CMD_TIMEOUT_S` = 3 s → reconecta, até `MAX_RECOVER` = 3 vezes; depois `failed`. 🟢 `rtlsdr_source.py:218-220,630-656`
- Faixa por sintonizador: RTL-SDR Blog V4/V4L com biblioteca Blog 0,5–1766 MHz (HF pelo conversor interno, amostragem direta ignorada); amostragem direta 0,5–28,8 MHz; E4000 52–2200 MHz; FC0012/13 22–1100 MHz; FC2580 146–924 MHz; R820T/R828D 24–1766 MHz. 🟢 `rtlsdr_source.py:193-207`
- Frequência salva fora do alcance: a fonte RTL abre em 145,5 MHz (`rtlsdr_source.py:336-340`) e, depois de ligar, a janela move o VFO para 145,570 MHz com aviso na barra de status. 🟢 `ui/main_window.py:887-891`
- No Windows, a biblioteca RTL-SDR Blog é tentada primeiro, com stubs para funções ausentes, e cai para a padrão. 🟢 `rtlsdr_source.py:31-130`
- O centro é deslocado para VFO + fs/8 quando fs ≥ 900 kHz, para afastar o VFO do pico de DC. 🟢 `engine.py:226`
- A média do bloco é subtraída (remoção de DC) antes de qualquer processamento. 🟢 `engine.py:358`
- WinUSB só na interface 0 do dispositivo composto, via `wdi-simple` com um único UAC. 🟢 `sources/rtl_driver.py:93-125`
- `set_center_freq` fora da faixa: RTL-SDR devolve `False`; rtl_tcp e SoapySDR levantam `SourceError`. 🟢 `network_sources.py:86,175`. 🟢 A engine só trata `False` (`engine.py:227`); `set_center` do scanner ignora o retorno (`engine.py:195`) [Revisão: 🟡→🟢].
- V4/V4L: identificado pela string USB "Blog V4" (`is_blog_v4`). Com o driver Blog, HF entra pelo conversor interno e `set_direct_sampling` recusa qualquer modo diferente de 0, com aviso; sem o driver Blog, avisa que HF abaixo de 24 MHz exige esse driver. 🟢 `rtlsdr_source.py:172-191,256-264,617-628` (antes 🟡 por memória do projeto; agora confirmado no código v1.0.9)
- Troca automática de caminho no RTL-SDR comum: com o centro acima de 28,8 MHz o modo vira 0 (sintonizador); abaixo de 24 MHz volta ao ramo I/Q que o operador escolheu antes, guardado em `hf_direct_sampling_mode`. Nunca liga amostragem direta sem escolha anterior do operador. 🟢 `rtlsdr_source.py:150-170`, `ui/main_window.py:815-831,951-1000`
- Conversor externo (upconverter): ligado em Receptor, deslocamento padrão +100 MHz (−1500 a +1500 MHz). Frequências públicas (VFO, waterfall, scanner, memórias, CAT) ficam na escala RF da antena; só sintonia e `check_freq` do hardware recebem RF + deslocamento. Vale para RTL-SDR, rtl_tcp, SoapySDR e RSP; nunca para simulador e WAV IQ; mudar a opção com o receptor ligado o reinicia. 🟢 `sources/frequency_translation.py:12-39`, `ui/main_window.py:803-807,882-886`, `ui/panels.py:149-175`
- Fonte "SDRplay / MSi-SDR (RSP)": via SoapySDR, pelo módulo SoapySDRPlay3 (SDRplay API) ou SoapyMiri/libmirisdr (Mirics). O backend é reconhecido só pela chave `driver`, nunca pelo rótulo; descritor sem driver RSP é recusado com a mensagem `MISSING_DRIVER`; o programa nunca instala ou troca driver. 🟢 `sources/mirics.py:1-91`, `ui/main_window.py:839-851`, `ui/panels.py:249-318`
- Ciclo de vida endurecido do RTL-SDR: `_native_lock` serializa comandos e recuperação; a recuperação falha fechada (`failed`, sem reabrir) se o cancelamento ou a leitura antiga não terminam em 2,5 s ou se liberar ou reabrir o dispositivo falha; `close()` é idempotente e espera vigia, leitura e cancelamento antes de liberar o handle; comandos chegados após `close` ou falha definitiva são ignorados. 🟢 `rtlsdr_source.py:428-560,658-742`

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Abrir RTL-SDR local por índice e listar dispositivos | Must | `list_devices()` retorna nomes; `start()` entrega blocos |
| RF-02 | Abrir rtl_tcp por host e porta | Must | Blocos chegam de um servidor rtl_tcp |
| RF-03 | Abrir SoapySDR por string de argumentos | Should | `soapy_devices()` lista e a fonte entrega blocos |
| RF-04 | Reproduzir WAV IQ com centro fixo (`tunable = False`) | Should | O canal se desloca dentro da faixa gravada sem retune |
| RF-05 | Simulador sem hardware (`--sim`) com sinais e Morse | Must | `python run_pt2vhf.py --sim` produz áudio e espectro |
| RF-06 | Ajustar ganho (manual/AGC), PPM, bias-T e amostragem direta | Must | Comando aplicado sem travar a UI |
| RF-07 | Recusar frequência fora da faixa com texto explicativo | Must | `check_freq` devolve mensagem; centro anterior mantido |
| RF-08 | Recuperar o dongle travado até 3 vezes | Must | Evento `source_msg` com tentativa n/3 e "Recepção restabelecida." |
| RF-09 | Indicar falha definitiva e pedir reconexão física | Must | `status = failed` e mensagem de desconectar e clicar Ligar |
| RF-10 | Instalar WinUSB com uma elevação | Should | Após o UAC, a interface 0 aparece com serviço WinUSB |
| RF-11 | Contar blocos perdidos | Should | `engine.status["dropped"]` aumenta quando a DSP atrasa |
| RF-12 | HF no V4/V4L pelo conversor interno | Must | Amostragem direta mantida desligada, com aviso |
| RF-13 | Troca automática HF/VHF no RTL-SDR comum | Must | 145 MHz usa o sintonizador mesmo com ramo Q salvo |
| RF-14 | Conversor externo com deslocamento | Should | 7,100 MHz exibido sintoniza 107,100 MHz no hardware com +100 MHz |
| RF-15 | Fonte SDRplay / MSi-SDR (RSP) | Could | Só lista dispositivos com driver RSP reconhecido |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Disponibilidade | Reconexão automática com 3 tentativas | `sources/rtlsdr_source.py:630-655` | 🟢 |
| Performance | Comando ao dongle com timeout de 3 s | `sources/rtlsdr_source.py:219` | 🟢 |
| Performance | Fila limitada a 32 blocos com descarte | `sources/base.py:33,58-68` | 🟢 |
| Segurança | Elevação só para trocar driver, com UAC explícito | `sources/rtl_driver.py:104-125` | 🟢 |
| Responsividade | UI nunca bloqueia em chamada ao driver | `sources/rtlsdr_source.py:1` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado um RTL-SDR R820T conectado
Quando o operador sintoniza 145,500 MHz a 2,4 MS/s
Então o centro vai para 145,800 MHz e o VFO fica a -300 kHz do centro

Dado um RTL-SDR R820T conectado
Quando o operador pede 7,100 MHz sem amostragem direta
Então a sintonia é recusada com a faixa 24–1766 MHz e a dica de HF
E o centro anterior é mantido

Dado um dongle que para de entregar amostras
Quando passam 2 s sem blocos
Então o status vai para recovering e a fonte é reaberta
E após 3 falhas seguidas o status vai para failed com a mensagem de reconectar

Dado uma fonte rtl_tcp
Quando o operador pede uma frequência fora da faixa
Então a fonte levanta SourceError

Dado um RTL-SDR Blog V4L com o driver RTL-SDR Blog
Quando o operador escolhe amostragem direta Ramo Q
Então a amostragem direta fica desligada e aparece o aviso de que o HF entra pelo conversor interno

Dado um RTL-SDR V3 com Ramo Q escolhido para HF
Quando o operador sintoniza 145,500 MHz
Então o modo vira 0 e a preferência Ramo Q fica guardada para voltar abaixo de 24 MHz

Dado o conversor externo ligado com +100 MHz
Quando o operador sintoniza 7,100 MHz
Então o hardware vai para 107,100 MHz e o LCD continua mostrando 7,100 MHz

Dado a fonte RSP sem SoapySDRPlay3 nem SoapyMiri
Quando o operador clica Ligar
Então aparece a mensagem de driver ausente e nada é instalado
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| RTL-SDR local com watchdog | Must | Fonte principal e caminho crítico |
| Simulador | Must | Base de testes e `--sim` |
| rtl_tcp | Should | Alternativa remota |
| SoapySDR | Should | Sem testes dedicados |
| WAV IQ | Should | Reprodução e diagnóstico |
| Instalação WinUSB | Should | Só no Windows, primeira execução |
| V4/V4L e troca HF/VHF | Must | Hardware do operador |
| Conversor externo, RSP | Should/Could | Hardware opcional |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/sources/base.py` | `IQSource`, `SourceError`, `u8_to_complex` | 🟢 |
| `pt2vhf/sources/rtlsdr_source.py` | `RtlSdrSource`, `tuning_range`, `load_library`, `_DllWithStubs` | 🟢 |
| `pt2vhf/sources/network_sources.py` | `RtlTcpSource`, `SoapySource`, `soapy_devices` | 🟢 |
| `pt2vhf/sources/sim_sources.py` | `SimulatorSource`, `WavIQSource`, `morse_keying` | 🟢 |
| `pt2vhf/sources/rtl_driver.py` | `windows_needs_winusb`, `install_winusb` | 🟢 |
| `pt2vhf/engine.py` | `Engine.start`, `_retune`, `_loop` | 🟢 |
| `pt2vhf/sources/frequency_translation.py` | `FrequencyTranslatedSource` | 🟢 |
| `pt2vhf/sources/mirics.py` | `device_backend`, `enumerate_rsp_devices`, `MISSING_DRIVER` | 🟢 |
| `pt2vhf/ui/main_window.py` | `start_source`, `_auto_rtl_sampling`, `_direct_sampling_selected`, `_set_rtl_sampling_state`, `_band_unsupported` | 🟢 |
| `pt2vhf/ui/panels.py` | `ReceiverPanel` (conversor externo, RSP) | 🟢 |
| `tests/test_rtl_direct_sampling_autoswitch.py`, `tests/test_upconverter_external.py`, `tests/test_mirics_detection.py`, `tests/test_rtl_recover_native_lifetime.py`, `tests/test_rtl_watchdog_shutdown.py` | regressões v1.0.x | 🟢 |
