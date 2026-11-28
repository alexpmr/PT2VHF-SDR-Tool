# Boas-vindas (splash)

## Visão Geral
Camada de boas-vindas com o banner "Powered by www.PT2VHF.com", igual à do PT2VHF Sat Tool 1.9.2: não é janela separada, cobre a janela principal com fundo escurecido e um cartão no centro, e fecha sozinha em 10 s. 🟢

Base: tag `v1.0.9`.

## Responsabilidades
- Mostrar o banner, o link do site e a versão ao abrir. 🟢
- Fechar por contagem, botão Fechar, Esc ou clique fora do cartão. 🟢
- Só depois de fechar, mostrar o aviso da última atualização. 🟢
- Empacotar o banner em todas as formas de instalação. 🟢

## Regras de Negócio
- Agendada 1,8 s depois de abrir a janela, em toda abertura, exceto com `PT2VHF_NO_STARTUP_DIALOGS`. 🟢 `ui/main_window.py:732-733`
- `_startup_notices` chama `show_welcome(self, on_close=self.updates.show_last_result)`; o aviso de OTA nunca fica por cima do splash. 🟢 `ui/main_window.py:1687-1691`, `ui/assist_panels.py:466-469`
- Contagem `WELCOME_SECONDS = 10`, rótulo "⏱ N s" e barra laranja que encolhe; chega a 0 e fecha. 🟢 `ui/welcome.py:27,164-170`
- Clique no banner abre `https://www.pt2vhf.com` no navegador; o rótulo do link também. Clique no cartão não fecha; clique no fundo fecha. 🟢 `ui/welcome.py:38-44,84,110-113,150-152`
- Largura do banner: 80 % da janela, entre 320 e 760 px, respeitando o DPR. 🟢 `ui/welcome.py:89-96`
- Sem o arquivo de imagem, mostra o texto "Feito por radioamadores, para radioamadores" (só diagnóstico). 🟢 `ui/welcome.py:103-107`
- Acompanha o redimensionamento da janela por filtro de eventos, removido ao fechar. 🟢 `ui/welcome.py:47-62,177`
- Chamar de novo fecha o splash anterior; `on_close` roda uma vez. 🟢 `ui/welcome.py:172-198`
- Sem rede, sem telemetria, sem atualização no splash. 🟢 `ui/welcome.py:11-12`
- Banner `pt2vhf/assets/branding/welcome-banner.jpg`, JPEG 1200×675, > 25 kB; caminho resolve no código-fonte, no pacote instalado e no PyInstaller (`_MEIPASS`). 🟢 `ui/welcome.py:32-35`, `pt2vhf.spec:34,45`, `pyproject.toml:31`
- `scripts/prepare_splash.py` gera o JPEG (1200 px de largura, sem cortar, qualidade 82) a partir da imagem fornecida; usa Pillow só nessa preparação. 🟢 `scripts/prepare_splash.py:1-40`

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Splash não modal dentro da janela | Must | Nenhuma janela nova; fundo escurecido sobre o programa |
| RF-02 | Fechamento automático em 10 s | Must | Some ao fim da contagem |
| RF-03 | Fechar por botão, Esc e clique fora | Must | Os três caminhos fecham |
| RF-04 | Aviso de OTA depois do splash | Should | `show_last_result` roda só em `on_close` |
| RF-05 | Banner empacotado | Must | Presente no .exe, no pacote Python e no código-fonte |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Privacidade | Sem acesso à rede | `ui/welcome.py:11-12` | 🟢 |
| Acessibilidade | Nome acessível no banner | `ui/welcome.py:101` | 🟢 |
| Testabilidade | Desligável por variável de ambiente | `ui/main_window.py:732` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado o programa aberto sem PT2VHF_NO_STARTUP_DIALOGS
Quando passam 1,8 s
Então o banner aparece sobre a janela principal com contagem de 10 s

Dado o splash visível
Quando o operador clica no fundo escurecido ou tecla Esc
Então o splash fecha e o aviso da última atualização pode aparecer

Dado o splash visível
Quando o operador clica no cartão fora do banner
Então o splash continua aberto

Dado o splash visível
Quando a contagem chega a 0
Então o splash fecha sozinho
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Splash, fechamento, empacotamento | Must | Identidade PT2VHF |
| Ordem com o aviso de OTA | Should | Não empilhar avisos |
| Opção para desligar o splash | Won't | Não existe chave de configuração |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/ui/welcome.py` | `WelcomeOverlay`, `show_welcome`, `banner_path` | 🟢 |
| `pt2vhf/ui/assist_panels.py` | `show_welcome` (adaptador) | 🟢 |
| `pt2vhf/ui/main_window.py` | `_startup_notices` | 🟢 |
| `pt2vhf/assets/branding/welcome-banner.jpg` | banner | 🟢 |
| `scripts/prepare_splash.py` | `prepare` | 🟢 |
| `tests/test_splash_v1.py` | 6 testes | 🟢 |
