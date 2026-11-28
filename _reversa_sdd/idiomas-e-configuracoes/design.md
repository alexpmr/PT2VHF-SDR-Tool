# Idiomas, níveis de interface e configurações, Design Técnico

## Interface

| Símbolo | Assinatura | Retorno | Observação |
|---------|-----------|---------|------------|
| `config_dir` | `()` | `Path` | Por sistema operacional |
| `Config` | `(path=None)` | `dict` | `save()`, `first_run`, `path` |
| `translate` | `(text, code)` | `str` | Código desconhecido = pt |
| `apply_language` | `(root, code)` | `None` | Guarda original em propriedades `_original_*` |
| `flag_icon` | `(country)` | `QIcon` | Vetorial |
| `MainWindow.apply_level` | `(name)` | `None` | Grava `ui_level` |
| `selftest` | `()` | `int` | 0 = ok |
| `ota_helper_qa` | `()` | `int` | Só Windows congelado |

## Fluxo Principal
1. `app.main` trata `--selftest` e `--ota-helper-qa`, liga `crash_diagnostics`, cria o mutex (Windows), cria `Config` (com a migração 915 MHz) e a janela. 🟢 `app.py:27-52`, `config.py:107-114`
2. A janela aplica `ui_level` e o idioma salvo, restaura o layout. 🟢
3. Mudanças de configuração chegam por `SettingsPanel.changed(chave, valor)` → `_setting_changed` grava em `cfg` e aplica efeitos. 🟢 `ui/main_window.py:1895`
4. Ao fechar, salva layout em `QSettings` e `cfg.save()`. 🟢

## Fluxos Alternativos
- **Arquivo inválido:** padrões. 🟢
- **Disco sem permissão:** `save` falha em silêncio. 🟡 O operador não é avisado.
- **Idioma sem termo:** mantém PT-BR. 🟢
- **Instalação anterior à v1.0.9:** ganha a faixa 915 MHz uma única vez. 🟢

## Decisões de design
- Catálogo local em vez de tradução online (privacidade e operação offline). 🟢
- Níveis escondem em vez de desligar, para nunca perder configuração. 🟢

## Lacunas
- 🟡 D4 gravação não atômica; D6 títulos PT-BR como chave; D8 chaves fora de DEFAULTS.
- 🟡 Cobertura de tradução parcial (55 termos) não é medida.
