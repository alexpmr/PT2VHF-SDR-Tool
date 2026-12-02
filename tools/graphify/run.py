"""Executa o Graphify vendorizado em tools/graphify/vendor, sem `pip install graphifyy`.

Uso (na raiz do repositório):
    python tools/graphify/run.py update .
    python tools/graphify/run.py query "como o waterfall sintoniza?"

As dependências (tree-sitter, networkx etc.) continuam vindo do pip:
    python -m pip install -r tools/graphify/requirements.txt
"""
from __future__ import annotations

import os
import sys

VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")

# A cópia do repositório tem prioridade sobre qualquer graphify instalado.
sys.path.insert(0, VENDOR)
# Subprocessos do próprio graphify (`python -m graphify ...`) também precisam achar a cópia.
os.environ["PYTHONPATH"] = os.pathsep.join(
    p for p in (VENDOR, os.environ.get("PYTHONPATH", "")) if p
)

from graphify.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.argv[0] = "graphify"
    main()
