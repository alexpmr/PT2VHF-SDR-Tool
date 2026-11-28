# Boas-vindas (splash), Design Técnico

## Interface

| Símbolo | Assinatura | Retorno | Observação |
|---------|-----------|---------|------------|
| `show_welcome` | `(parent, *, seconds=10, on_close=None)` | `WelcomeOverlay` | Fecha o anterior; guarda em `parent.welcome_overlay` |
| `WelcomeOverlay.start` | `()` | `self` | Cobre `host.rect()`, foca Fechar |
| `WelcomeOverlay.close_welcome` | `()` | `None` | Idempotente; `deleteLater` |
| `banner_path` | `()` | `Path` | `_MEIPASS` ou raiz do pacote |
| `prepare` | `(source, destination)` | `Path` | Pillow, só no preparo |

## Fluxo Principal
1. A janela agenda `_startup_notices` em 1,8 s. 🟢
2. `show_welcome` cria a camada filha da janela, com cartão, banner, link, versão, barra e botão. 🟢
3. `_tick` a cada 1 s atualiza rótulo e barra; em 0 chama `close_welcome`. 🟢
4. `close_welcome` para o timer, solta o filtro de redimensionamento, limpa `welcome_overlay`, esconde, destrói e chama `on_close`. 🟢
5. `on_close` mostra o resultado da última atualização. 🟢

## Fluxos Alternativos
- **Banner ausente:** título em texto. 🟢
- **`seconds=0`:** fecha no primeiro `_tick`, sem iniciar o timer. 🟢 `ui/welcome.py:154-162`

## Decisões de design
- Camada dentro da janela em vez de diálogo, igual ao Sat Tool, para não roubar foco nem ficar atrás da janela. 🟢 `ui/welcome.py:6-9`
- Imagem preparada fora do app, sem Pillow em tempo de execução. 🟢

## Lacunas
- 🟡 Não há opção do operador para desligar o splash; só a variável de ambiente dos testes.
- 🟡 Textos do splash não passam pelo catálogo de idiomas.
