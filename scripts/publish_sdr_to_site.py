#!/usr/bin/env python3
"""Copia os pacotes verificados do SDR Tool para o repositório do site e atualiza updates.json.

Uso (no CI): python scripts/publish_sdr_to_site.py --version X.Y.Z --release-dir release --site-dir site --notes "..."

Windows (Setup/Portable): gravados em partes de 48 MiB com <nome>.parts.json; o download.php do site remonta o
arquivo com HTTP 200. O atualizador recusa redirecionamentos, então estes dois NUNCA saem como "github-release".
Linux/macOS: só o manifesto (tamanho e SHA-256); o site entrega o arquivo da GitHub Release pelo navegador.
Recusa regressão de versão, arquivo ausente ou de formato inválido, antes de alterar qualquer coisa.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import date
from pathlib import Path

SITE = "https://www.pt2vhf.com"
FOLDER = "downloads/sdr-tool"
CHUNK = 48 * 1024 * 1024
MIN_SIZE = 20_000_000   # mínimo aceito pelo prop_parts.php e pelo download.php do site
# nome, category, counterKey (estável entre versões), kind, platform, architecture, label, detail, assinatura, em partes
EDITIONS = (
    ("PT2VHF-SDR-Tool-v{v}-Win11-x64-Setup.exe", "windows-installer", "win-setup-x64", "installer", "windows-x64",
     "x64", "Windows — Instalador", "Windows 10/11 x64; instalação por usuário", b"MZ", True),
    ("PT2VHF-SDR-Tool-v{v}-Win11-x64-Portable.exe", "windows-portable", "win-portable-x64", "portable", "windows-x64",
     "x64", "Windows — Portátil", "Windows 10/11 x64; executável portátil", b"MZ", True),
    ("pt2vhf-sdr-tool_{v}_amd64.deb", "linux-deb", "linux-deb-x64", "deb", "linux-x64", "x64",
     "Linux — .deb (Ubuntu/Mint)", "Ubuntu 22.04+ / Linux Mint 21+ 64 bits; instale com: sudo apt install "
     "./pt2vhf-sdr-tool_{v}_amd64.deb", b"!<arch>\n", False),
    ("PT2VHF-SDR-Tool-v{v}-Linux-x86_64.tgz", "linux-targz", "linux-tar-x64", "tar.gz", "linux-x64", "x64",
     "Linux — .tgz", "Linux x64 (glibc 2.35+, ex.: Ubuntu 22.04+); extraia e execute ./pt2vhf-sdr na pasta "
     "PT2VHF-SDR-Tool", b"\x1f\x8b", False),
    ("PT2VHF-SDR-Tool-v{v}-macOS-arm64.dmg", "macos", "mac-dmg-arm64", "dmg", "macos-arm64", "Apple Silicon",
     "macOS — .dmg", "macOS 13+ Apple Silicon (M1 ou superior); arraste para Aplicativos. Sem assinatura da Apple: "
     "na primeira vez, clique com o botão direito e escolha Abrir", b"", False),
)


def vtuple(raw: str) -> tuple[int, ...]:
    return tuple(map(int, raw.split(".")))


def read_blocks(path: Path, size: int):
    with path.open("rb") as fh:
        yield from iter(lambda: fh.read(size), b"")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    for block in read_blocks(path, 1 << 20):
        digest.update(block)
    return digest.hexdigest()


def write_parts(source: Path, target: Path) -> str:
    """Grava target/<nome>.partNN e o .parts.json; devolve o SHA-256 do arquivo inteiro."""
    pieces, full = [], hashlib.sha256()
    for index, block in enumerate(read_blocks(source, CHUNK)):
        part = f"{source.name}.part{index:02d}"
        (target / part).write_bytes(block)
        pieces.append({"name": part, "size": len(block), "sha256": hashlib.sha256(block).hexdigest()})
        full.update(block)
    if not 2 <= len(pieces) <= 16:
        raise SystemExit(f"Número de partes inválido para {source.name}: {len(pieces)}")
    meta = {"name": source.name, "size": source.stat().st_size, "sha256": full.hexdigest(), "parts": pieces}
    (target / f"{source.name}.parts.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta["sha256"]


def publish(version: str, release_dir: Path, site_dir: Path, notes: str) -> list[dict]:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("Versão semântica X.Y.Z obrigatória")
    if not notes.strip():
        raise SystemExit("Notas da versão obrigatórias")
    manifest_path = site_dir / "updates.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1:
        raise SystemExit("Esquema inesperado do updates.json")
    entry = manifest["products"].setdefault("sdr", {})
    if entry.get("version") and vtuple(entry["version"]) > vtuple(version):
        raise SystemExit(f"Recusada regressão de {entry['version']} para {version}")

    sources = []
    for template, *_rest, magic, _parts in EDITIONS:
        source = release_dir / template.format(v=version)
        if not source.is_file() or source.stat().st_size < MIN_SIZE:
            raise SystemExit("Arquivo ausente ou pequeno demais: " + source.name)
        with source.open("rb") as fh:
            if fh.read(len(magic)) != magic:
                raise SystemExit("Pacote com formato inválido: " + source.name)
        sources.append(source)

    target = site_dir / FOLDER
    target.mkdir(parents=True, exist_ok=True)
    for old in target.iterdir():     # binários da versão anterior (a origem continua na GitHub Release)
        if old.is_file() and old.name.startswith("PT2VHF-SDR-Tool-"):
            old.unlink()
    files = []
    for source, edition in zip(sources, EDITIONS):
        _name, category, counter, kind, platform, arch, label, detail, _magic, in_parts = edition
        item = {"category": category, "counterKey": counter, "kind": kind, "label": label,
                "detail": detail.format(v=version), "architecture": arch, "platform": platform, "name": source.name,
                "url": f"{SITE}/{FOLDER}/{source.name}", "size": source.stat().st_size,
                "sha256": write_parts(source, target) if in_parts else sha256(source)}
        if not in_parts:
            item["delivery"] = "github-release"
        files.append(item)
    (target / f"PT2VHF-SDR-Tool-v{version}-SHA256.txt").write_text(
        "".join(f"{f['sha256']}  {f['name']}\n" for f in files), encoding="ascii")

    today = date.today().isoformat()
    entry.update({"name": "PT2VHF SDR Tool", "version": version, "date": today, "page": SITE + "/sdr",
                  "notes": notes.strip(), "files": files,
                  "releaseStatus": "Pacotes oficiais para Windows 10/11 x64, Linux x64 e macOS Apple Silicon. "
                                   "Confira o SHA-256 antes da instalação.",
                  "updateEndpoint": SITE + "/update.php?product=sdr"})
    manifest["updated"] = today
    staging = manifest_path.with_suffix(".json.tmp")
    staging.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(staging, manifest_path)
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", required=True)
    p.add_argument("--release-dir", required=True, type=Path)
    p.add_argument("--site-dir", required=True, type=Path)
    p.add_argument("--notes", required=True)
    a = p.parse_args()
    files = publish(a.version, a.release_dir, a.site_dir, a.notes)
    print(f"SDR Tool v{a.version}: {len(files)} pacotes em {FOLDER}")


if __name__ == "__main__":
    main()
