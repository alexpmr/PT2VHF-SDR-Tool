# Memórias e favoritos

## Visão Geral
Base: tag `v1.0.9`.

Banco de canais do operador (memórias) com categorias, favoritos num menu suspenso ordenado por uso, pacotes de canais prontos, importação e exportação CHIRP, perfis por região e plano de bandas com pilha de frequências por banda. 🟢

## Responsabilidades
- Guardar, editar, remover e chamar canais com frequência, modo, largura, squelch e CTCSS. 🟢
- Organizar canais em categorias; categoria nova é criada ao adicionar. 🟢
- Mostrar favoritos num menu suspenso, do mais usado para o menos usado. 🟢
- Importar pacotes prontos sem duplicar. 🟢
- Importar e exportar CSV do CHIRP. 🟢
- Salvar e carregar bancos por região. 🟢
- Fornecer o plano de bandas e lembrar as últimas frequências por banda. 🟢

## Regras de Negócio
- `MemoryChannel`: `name`, `freq` (Hz), `mode` (NFM), `bandwidth` (12 000), `category` (Simplex), `squelch`, `ctcss`, `offset`, `notes`, `favorite`, `skip_scan`, `id` (uuid4 hex de 10), `use_count` (0) e `last_used` (epoch, 0) desde a v1.0.9; JSON antigo sem esses campos carrega normalmente. 🟢 `memory.py:71-97`, `tests/test_v109_backlog.py`
- Categorias padrão: Repetidoras, Simplex, APRS / Digital, Satélites, Aviação, Marítimo, Broadcast, Utilidades, Favoritos. 🟢 `memory.py:64-67`
- Sem arquivo de memórias, o banco nasce com `default_memories()`. 🟢 `memory.py:125-128`
- `memorias.json` = `{categories, channels}`; campos desconhecidos são ignorados no load. 🟢 `memory.py:131-136`
- `MemoryBank.save` não é atômico e o load não trata JSON corrompido (o programa falha ao abrir). 🟢 `memory.py:131-143`. 🟡 Risco de perda (dívida D4).
- Chamar uma memória aplica modo e largura, sintoniza e aplica o squelch salvo, se houver. 🟢 `ui/main_window.py:1461-1467`
- Salvar o canal atual propõe nome = frequência em MHz com 4 casas, categoria Favoritos e o CTCSS medido. 🟢 `ui/main_window.py:1469-1473`
- Favoritos (v1.0.9): menu suspenso (até 25 itens visíveis) com "nome — MHz modo · N×"; ordem por `use_count` decrescente, depois `last_used` mais recente, nome e frequência. Escolher um item chama a memória; o item correspondente ao VFO (a menos de 60 Hz) fica selecionado; botão "−" e o menu do botão direito removem dos favoritos; sem favoritos, o menu fica desativado com a dica. 🟢 `ui/listening.py:24-119`, `memory.py:160-164`
- Cada chamada de memória (lista, favoritos) incrementa `use_count`, grava `last_used` e salva o banco; falha de gravação só gera log. 🟢 `ui/main_window.py:1444-1460`, `memory.py:87-90`
- Pacotes: Radioamador chamada e fonia, modos digitais (FT8/FT4/WSPR), Satélites e ISS, Aviação, Marítimo VHF, PX 11 m, Rádio comunicador (FRS/PMR446), Sinais horários (HF). Não duplica pela chave (categoria, freq/100). 🟢 `presets.py:130-168`
- CHIRP: Frequency em MHz; FM→NFM 12 kHz, NFM 8 kHz, WFM 180 kHz, AM 8 kHz, USB/LSB 2,7 kHz, CW 500 Hz, outros→NFM; CTCSS de `rToneFreq`/`cToneFreq` quando Tone/TSQL; nome exportado até 16 caracteres; Skip = S vira `skip_scan`; coluna extra Category. 🟢 `memory.py:189-230`
- Regiões: nome de 1 a 100 caracteres sem caracteres de controle; gravação atômica; carregar uma região substitui o banco ativo e grava. Importar CHIRP sem canais válidos dá erro. 🟢 `memory_regions.py:11-70`
- Plano de bandas com 22 faixas (inclui 915 MHz desde a v1.0.x) (160 m a 23 cm, mais FM, aviação, satélites meteo, marítimo, PMR), cada uma com modo e passo. 🟢 `memory.py:26-54`
- Pilha por banda: guarda até 3 entradas (frequência, modo) por banda, sem repetir frequências a menos de max(1 kHz, 2 × passo) no mesmo modo; clicar de novo na banda atual alterna a entrada; sem histórico, vai ao meio da banda no modo padrão. 🟢 `ui/main_window.py:1217-1254`
- Banda não suportada pelo SDR: mensagem por 12 s e nada é sintonizado. 🟢 `ui/main_window.py:1228-1231`
- Atalhos de banda com frequência fixa (`quick_freq`, sem arredondar ao passo): FM 100,000 MHz, AIR 123,450 MHz, 2m 146,000 MHz, 433 MHz 433,000 MHz e a faixa nova **915 MHz** (902–928 MHz, ISM, só recepção) em 915,000 MHz; as demais bandas seguem a pilha. A tecla 915 MHz é adicionada uma única vez a configurações antigas (`bands_v1_migrated`) e depois respeita a escolha do operador. 🟢 `memory.py:15-53`, `ui/main_window.py:1236-1250`, `config.py:107-114`, `tests/test_band_presets_v1.py`

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | CRUD de memórias com categorias | Must | Canal salvo reaparece após reiniciar |
| RF-02 | Chamar memória | Must | Modo, largura, frequência e squelch aplicados |
| RF-03 | Barra de favoritos | Must | Clique chama; menu remove |
| RF-04 | Pacotes prontos sem duplicar | Should | Importar duas vezes não cria cópias |
| RF-05 | Importar e exportar CHIRP | Should | Ida e volta preserva frequência, modo e tom |
| RF-06 | Perfis por região | Should | Carregar troca o banco ativo |
| RF-07 | Plano de bandas e pilha por banda | Must | Ver regras |
| RF-08 | Marcar `skip_scan` | Should | Canal fora da varredura |
| RF-09 | Favoritos em menu suspenso e por uso | Should | Mais usado no topo; JSON antigo carrega 🟢 |
| RF-10 | Atalhos de banda com frequência fixa e 915 MHz | Should | AIR vai a 123,450 MHz exatos 🟢 |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Integridade | Regiões gravadas de forma atômica | `memory_regions.py:30-35` | 🟢 |
| Integridade | Memórias e config sem gravação atômica | `memory.py:138-143` | 🟢 |
| Compatibilidade | CSV com BOM (`utf-8-sig`) aceito | `memory.py:194` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado um banco sem o pacote Marítimo
Quando o operador importa o pacote duas vezes
Então os canais aparecem uma vez só

Dado um CSV do CHIRP com uma linha FM 145.500 Tone 88.5
Quando o operador importa
Então surge um canal NFM de 12 kHz em 145,500 MHz com CTCSS 88,5 Hz

Dado o nome de região vazio
Quando o operador salva a região
Então aparece o erro "Nome de região inválido (1–100 caracteres)"

Dado o VFO em 145,500 MHz NFM na banda 2 m
Quando o operador vai para 70 cm e volta para 2 m
Então o VFO volta para 145,500 MHz NFM

Dado um RTL-SDR sem HF
Quando o operador clica na banda 40 m
Então aparece o motivo na barra de status e nada é sintonizado

Dado dois favoritos, A chamado 3 vezes e B chamado 1 vez
Quando o menu de favoritos é aberto
Então A aparece antes de B com "3×"

Dado um memorias.json de versão anterior sem use_count
Quando o programa abre
Então as memórias carregam com use_count 0

Dado a tecla AIR
Quando o operador clica
Então o VFO vai a 123,450 MHz AM sem arredondar ao passo de 8,33 kHz
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Banco de memórias, chamada, favoritos | Must | Uso diário |
| Plano de bandas e pilha | Must | Teclas de banda dependem dele |
| CHIRP, pacotes, regiões | Should | Importação e organização |
| Menu suspenso, ordem por uso, atalhos de banda | Should | Entregues na v1.0.9 |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/memory.py` | `Band`, `BAND_PLAN`, `band_for`, `MemoryChannel`, `MemoryBank`, `default_memories`, `DEFAULT_CATEGORIES` | 🟢 |
| `pt2vhf/presets.py` | `PresetPack`, `PACKS`, `import_packs` | 🟢 |
| `pt2vhf/memory_regions.py` | `RegionMemoryStore` | 🟢 |
| `pt2vhf/ui/listening.py` | `FavoritesBar` (menu suspenso), `PresetDialog` | 🟢 |
| `tests/test_v109_backlog.py`, `tests/test_band_presets_v1.py` | favoritos por uso, atalhos de banda | 🟢 |
| `pt2vhf/ui/panels.py` | `MemoryDialog` (`panels.py:571`), `MemoryPanel` (`panels.py:636`) [Revisão: 🟡→🟢] | 🟢 |
| `pt2vhf/ui/main_window.py` | `_recall`, `_save_current_memory`, `_remember_current_band`, `_goto_band`, `_unfavorite`, `recall_memory`, `_count_memory_use` | 🟢 |
