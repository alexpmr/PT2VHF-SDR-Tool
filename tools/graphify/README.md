# Graphify vendorizado

Cópia do [Graphify](https://github.com/Graphify-Labs/graphify) **0.9.125** (pacote PyPI `graphifyy`, wheel oficial `py3-none-any`), mantida dentro do repositório para que o Claude Code use o grafo de conhecimento do código sem `pip install graphifyy` em cada máquina.

- `vendor/graphify/`: código-fonte do Graphify, sem alterações.
- `vendor/graphifyy-0.9.125.dist-info/`: metadados e licenças (Apache-2.0, MIT e NOTICE em `licenses/`).
- `run.py`: executa a cópia acima (equivale ao comando `graphify`).
- `requirements.txt`: dependências do Graphify (tree-sitter, networkx, numpy etc.), que têm partes compiladas e por isso continuam vindo do pip.

Ferramenta só de desenvolvimento: não entra no app, no PyInstaller nem no instalador Windows.

## Uso (na raiz do repositório)

```bash
python -m pip install -r tools/graphify/requirements.txt   # uma vez por ambiente
python tools/graphify/run.py update .                      # atualiza graphify-out/ (só AST, sem LLM)
python tools/graphify/run.py query "como o waterfall sintoniza?"
python tools/graphify/run.py explain "Engine"
```

Onde a skill ou as mensagens do Graphify disserem `graphify <comando>`, use `python tools/graphify/run.py <comando>`.

Os hooks em `.claude/settings.json` chamam `python "$CLAUDE_PROJECT_DIR/tools/graphify/run.py" hook-guard ...`. O `.graphifyignore` na raiz impede que esta pasta entre no grafo do SDR Tool.

## Atualizar a versão

```bash
pip download graphifyy==X.Y.Z --no-deps -d /tmp/g && unzip /tmp/g/graphifyy-X.Y.Z-py3-none-any.whl -d /tmp/g/x
```

Substitua `vendor/graphify/` e o `dist-info` pelos novos (sem `RECORD`/`INSTALLER`), copie as linhas `Requires-Dist` sem `extra ==` do `METADATA` para `requirements.txt`, rode `python tools/graphify/run.py update .` e confira `--version`.
