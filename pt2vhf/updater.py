"""Atualização automática (OTA) no padrão do PT2VHF SAT Tool.

- manifesto e pacotes somente de https://www.pt2vhf.com, sem seguir redirecionamentos;
- download com tamanho e SHA-256 obrigatórios (falha fechada);
- a instalação é feita por um auxiliar externo (scripts/apply-update.ps1) depois que o programa fecha:
  instalador /SILENT /OTA ou troca do EXE portátil (com cópia de segurança), e o programa reabre;
- o resultado, ou a falta dele, é mostrado na abertura seguinte.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__

ORIGIN = "https://www.pt2vhf.com"
OFFICIAL_HOST = "www.pt2vhf.com"
PRODUCT = "sdr"
UPDATE_URL = ORIGIN + "/update.php"
WEB_URL = ORIGIN + "/sdr"
DOWNLOAD_PREFIX = "/downloads/sdr-tool/"
USER_AGENT = "PT2VHF-SDR-Tool-updater"  # o site conta como OTA pelo prefixo PT2VHF
HASH_RE = re.compile(r"[0-9a-f]{64}")
VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
MAX_MANIFEST_BYTES = 2_000_000
MAX_PACKAGE_BYTES = 600 * 1024 * 1024
RESULT_FILE = "PT2VHF-SDR-Tool-update-result.txt"
PENDING_FILE = "PT2VHF-SDR-Tool-update-pending.json"
HELPER_LOG = "PT2VHF-SDR-Tool-update-helper.log"      # etapas do apply-update.ps1
HELPER_OUTPUT = "PT2VHF-SDR-Tool-update-helper.out"   # abertura do PowerShell e erros antes da 1ª linha
SETUP_LOG = "PT2VHF-SDR-Tool-setup.log"
PENDING_MAX_AGE_S = 2 * 86400


class UpdateError(Exception):
    pass


@dataclass
class UpdateInfo:
    version: str
    date: str
    notes: str
    page: str
    file: dict | None
    allow_test_host: bool = False
    unavailable_reason: str = ""


def parse_version(v: str) -> tuple[int, ...]:
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)", str(v or "").strip())
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def is_newer(remote: str, local: str = __version__) -> bool:
    return parse_version(remote) > parse_version(local)


def install_kind(exe_path: Path | None = None, frozen: bool | None = None) -> str:
    """'installer', 'portable' ou 'source' (rodando pelo Python: nunca se atualiza sozinho)."""
    frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    if not frozen:
        return "source"
    if sys.platform != "win32":
        # Native Linux/macOS bundles must never execute a Windows .exe.
        # Updates remain manual until an OS-specific updater is tested.
        return "manual"
    exe = (exe_path or Path(sys.executable)).resolve()
    if (exe.parent / "portable.flag").exists() or exe.stem.casefold().endswith("-portable"):
        return "portable"
    return "installer"


def package_name(version: str, kind: str) -> str:
    """Nome exato do pacote Windows desta edição."""
    return f"PT2VHF-SDR-Tool-v{version}-Win11-x64-{'Portable' if kind == 'portable' else 'Setup'}.exe"


def is_official(url: str, name: str) -> bool:
    """Só https://www.pt2vhf.com/downloads/sdr-tool/<nome>.exe, sem query, fragmento ou %."""
    try:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.exe", name, re.IGNORECASE):
            return False
        u = urlsplit(url)
        return (u.scheme == "https" and u.netloc == OFFICIAL_HOST and u.path == DOWNLOAD_PREFIX + name
                and not any(c in url for c in "?#%"))
    except (TypeError, ValueError, AttributeError):
        return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        raise UpdateError("Redirecionamento bloqueado na atualização.")


_opener = urllib.request.build_opener(_NoRedirect)


def select_update(manifest: dict, kind: str, current: str = __version__,
                  allow_test_host: bool = False) -> UpdateInfo | None:
    """Valida a resposta do update.php e escolhe o pacote desta instalação."""
    if not isinstance(manifest, dict) or manifest.get("schema") != 1:
        raise UpdateError("Manifesto do site PT2VHF inválido")
    if manifest.get("product") != PRODUCT or manifest.get("source") != ORIGIN:
        raise UpdateError("Manifesto não pertence ao PT2VHF SDR Tool")
    if manifest.get("status") == "unpublished":
        return None
    version = str(manifest.get("version") or "")
    if manifest.get("status") != "available" or not VERSION_RE.fullmatch(version):
        raise UpdateError("Versão publicada no site inválida")
    version = version.lstrip("v")
    if not is_newer(version, current):
        return None
    page = str(manifest.get("page") or WEB_URL)
    chosen, wanted = None, package_name(version, kind)
    reason = f"O site não oferece pacote de atualização para '{kind}' nesta versão."
    files = manifest.get("files")
    for f in files if isinstance(files, list) else []:
        if not isinstance(f, dict) or f.get("name") != wanted:
            continue
        size, sha = f.get("size"), f.get("sha256")
        if not (allow_test_host or is_official(f.get("url"), wanted)):
            reason = "URL do pacote incompatível com a política segura de atualização."
        elif type(size) is not int or not 0 < size <= MAX_PACKAGE_BYTES \
                or not isinstance(sha, str) or not HASH_RE.fullmatch(sha):
            reason = "Pacote anunciado sem tamanho e SHA-256 válidos."
        else:
            chosen, reason = f, ""
        break
    return UpdateInfo(version, str(manifest.get("date") or ""), str(manifest.get("notes") or ""),
                      page, chosen, allow_test_host, reason)


def check(kind: str | None = None, base_url: str = UPDATE_URL, timeout: float = 20.0,
          allow_test_host: bool = False) -> UpdateInfo | None:
    kind = kind or install_kind()
    url = f"{base_url}?product={PRODUCT}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with _opener.open(req, timeout=timeout) as r:
            raw = r.read(MAX_MANIFEST_BYTES + 1)
    except UpdateError:
        raise
    except Exception as e:  # noqa: BLE001
        raise UpdateError(f"Não foi possível consultar {OFFICIAL_HOST}: {e}") from e
    if len(raw) > MAX_MANIFEST_BYTES:
        raise UpdateError("Manifesto excede o limite de tamanho")
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as e:
        raise UpdateError("Resposta inválida do site") from e
    return select_update(data, kind, allow_test_host=allow_test_host)


def download(info: UpdateInfo, progress=None, dest_dir: str | None = None, timeout: float = 60.0) -> Path:
    f = info.file
    if not f:
        raise UpdateError("Não há pacote para este tipo de instalação.")
    size, sha, name = int(f["size"]), str(f["sha256"]).lower(), os.path.basename(f["name"])
    if not HASH_RE.fullmatch(sha) or size <= 0 or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise UpdateError("Atualização sem tamanho e SHA-256 verificáveis; bloqueada.")
    target = Path(dest_dir or tempfile.mkdtemp(prefix="pt2vhf_sdr_update_")) / name
    if not info.allow_test_host and not is_official(f["url"], name):
        raise UpdateError("Pacote fora do site oficial PT2VHF.")
    req = urllib.request.Request(f["url"], headers={"User-Agent": USER_AGENT})
    h, got = hashlib.sha256(), 0
    try:
        with _opener.open(req, timeout=timeout) as r, open(target, "wb") as out:
            declared = r.headers.get("Content-Length")
            if declared and int(declared) != size:
                raise UpdateError("Tamanho do pacote diverge do manifesto do site.")
            while True:
                chunk = r.read(1 << 17)
                if not chunk:
                    break
                got += len(chunk)
                if got > size:
                    raise UpdateError("Pacote excede o tamanho publicado.")
                h.update(chunk)
                out.write(chunk)
                if progress:
                    progress(got, size)
    except UpdateError:
        target.unlink(missing_ok=True)
        raise
    except Exception as e:  # noqa: BLE001
        target.unlink(missing_ok=True)
        raise UpdateError(f"Falha no download: {e}") from e
    if got != size or h.hexdigest() != sha:
        target.unlink(missing_ok=True)
        raise UpdateError("SHA-256 ou tamanho não confere: atualização abortada. Nada foi instalado.")
    return target


_PORTABLE_RE = re.compile(r"^PT2VHF-SDR-Tool-v(\d+\.\d+\.\d+)-(.+)-Portable$", re.IGNORECASE)
_renamed_exe: Path | None = None  # sys.executable não acompanha a renomeação do próprio EXE


def current_exe() -> Path:
    return _renamed_exe or Path(sys.executable).resolve()


def versioned_portable_target(exe: Path, version: str) -> Path | None:
    """O EXE portátil leva a versão no nome; o OTA copia o novo por cima do nome antigo."""
    m = _PORTABLE_RE.match(exe.stem)
    if not m or m.group(1) == version:
        return None
    return exe.with_name(f"PT2VHF-SDR-Tool-v{version}-{m.group(2)}-Portable{exe.suffix}")


def rename_portable_to_version(version: str = __version__, exe_path: Path | None = None) -> Path | None:
    """Renomeia o próprio EXE portátil (o Windows permite com ele aberto). Falhas são ignoradas."""
    global _renamed_exe
    if exe_path is None and not (sys.platform == "win32" and getattr(sys, "frozen", False)):
        return None
    exe = (exe_path or Path(sys.executable)).resolve()
    target = versioned_portable_target(exe, version)
    if target is None or target.exists():
        return None
    try:
        exe.rename(target)
    except OSError:
        return None
    if exe_path is None:
        _renamed_exe = target
    return target


def helper_script() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / "scripts" / "apply-update.ps1"


def update_script_args(helper: Path, *, pid: int, package: Path, destination: Path, exe: Path,
                       portable: bool, version: str = "", ready_file: Path | None = None,
                       probe_only: bool = False) -> list:
    ps = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return [str(ps), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", str(helper), "-WaitPid", str(pid), "-Package", str(package), "-Destination", str(destination),
            "-Executable", str(exe), "-Mode", "Portable" if portable else "Setup", "-Version", str(version),
            *(["-ReadyFile", str(ready_file)] if ready_file is not None else []),
            *(["-ProbeOnly"] if probe_only else [])]


def apply(path: Path, kind: str, version: str = "", *, probe_only: bool = False) -> None:
    """Inicia o auxiliar externo, registra falhas e aguarda confirmação READY.

    probe_only exercises the actual packed PowerShell script and spawn flags
    without closing the app or running an installer. CI and --ota-helper-qa use it.
    """
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        raise UpdateError("A atualização automática só funciona nos executáveis Windows.")
    if path.suffix.lower() != ".exe" or not path.is_file():
        raise UpdateError("Pacote verificado não encontrado.")
    script = helper_script()
    if not script.is_file():
        raise UpdateError("Auxiliar de atualização ausente do pacote.")
    helper = path.parent / "apply-update.ps1"  # fora da pasta temporária do EXE portátil
    shutil.copy2(script, helper)
    exe = current_exe()
    # Unique acknowledgement ensures the PowerShell script actually STARTED,
    # not merely that CreateProcess returned successfully.
    ready = path.parent / ("ota-helper-ready-" + uuid.uuid4().hex + ".txt")
    args = update_script_args(helper, pid=os.getpid(), package=path, destination=exe.parent, exe=exe,
                              portable=(kind == "portable"), version=version, ready_file=ready,
                              probe_only=probe_only)
    # DETACHED_PROCESS can leave Windows PowerShell 5.1 without valid standard
    # handles; on some real PCs it exits before even parsing the .ps1. Use a
    # console-free process with explicit stdin/stdout/stderr handles instead.
    # This also captures parser/AV/runtime failures *before* Write-Phase runs.
    flags = (getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
             | getattr(subprocess, "CREATE_NO_WINDOW", 0)
             | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))
    diagnostic = Path(tempfile.gettempdir()) / HELPER_OUTPUT
    worker = None
    try:
        with diagnostic.open("a", encoding="utf-8") as output:
            output.write(f"\n--- OTA {time.strftime('%Y-%m-%d %H:%M:%S')} mode={kind} version={version} "
                         f"probe={probe_only} ---\n")
            output.write(f"powershell={args[0]} helper={helper} ready={ready}\n")
            output.flush()
            try:
                try:
                    worker = subprocess.Popen(
                        args, close_fds=True, creationflags=flags, cwd=str(path.parent),
                        stdin=subprocess.DEVNULL, stdout=output,
                        stderr=subprocess.STDOUT)
                except OSError as first:
                    output.write(f"CREATE_BREAKAWAY_FROM_JOB unavailable: {first}\n")
                    output.flush()
                    worker = subprocess.Popen(
                        args, close_fds=True, cwd=str(path.parent),
                        creationflags=flags & ~getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0),
                        stdin=subprocess.DEVNULL, stdout=output,
                        stderr=subprocess.STDOUT)
            except OSError as exc:
                output.write(f"CREATE_PROCESS_FAILED: {exc}\n")
                output.flush()
                raise UpdateError(f"Não foi possível iniciar o auxiliar OTA: {exc}. "
                                  f"Veja o diagnóstico em {diagnostic}") from exc
    except OSError as exc:
        raise UpdateError(f"Falha ao criar diagnóstico do OTA ({diagnostic}): {exc}") from exc
    try:
        until = time.monotonic() + 25.0
        while time.monotonic() < until:
            if ready.is_file():
                # PowerShell creates the file before completing Set-Content:
                # an empty partial read is NOT a failed acknowledgement.
                try:
                    response = ready.read_text(encoding="utf-8-sig").strip()
                except OSError:
                    response = ""
                if response == "READY":
                    if probe_only:
                        # CI must prove that the PowerShell process actually
                        # completed the harmless probe, not merely wrote ACK.
                        try:
                            code = worker.wait(timeout=10)
                        except subprocess.TimeoutExpired as exc:
                            worker.terminate()
                            raise UpdateError(
                                f"OTA probe did not exit safely. Veja {diagnostic}") from exc
                        if code != 0:
                            raise UpdateError(
                                f"OTA probe returned code {code}. Veja {diagnostic}")
                    return
                if response:
                    raise UpdateError("Auxiliar OTA respondeu incorretamente. O aplicativo permanecerá aberto.")
            code = worker.poll()
            if code is not None:
                try:
                    tail = diagnostic.read_text(encoding="utf-8", errors="replace")[-1200:]
                except OSError:
                    tail = "(diagnóstico indisponível)"
                raise UpdateError(
                    f"O PowerShell encerrou antes da confirmação READY (código {code}). "
                    f"Consulte {diagnostic}. Últimas mensagens:\n{tail}")
            time.sleep(0.15)
        # On timeout the external helper must be stopped. Otherwise it might
        # eventually install over a still-running GUI despite a rejected ACK.
        try:
            if worker.poll() is None:
                worker.terminate()
        except OSError:
            pass
        raise UpdateError("O auxiliar OTA não confirmou inicialização em 25 segundos; "
                          f"o aplicativo permanecerá aberto. Consulte {diagnostic}.")
    finally:
        ready.unlink(missing_ok=True)


def read_update_result(temp_dir: Path | None = None) -> tuple[str, str, str] | None:
    """(status, versão, detalhe) da última atualização externa; apaga o arquivo depois de ler."""
    path = Path(temp_dir or tempfile.gettempdir()) / RESULT_FILE
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        path.unlink()
    except OSError:
        return None
    lines += ["", "", ""]
    return lines[0].strip(), lines[1].strip(), lines[2].strip()


def mark_update_pending(version: str, temp_dir: Path | None = None) -> None:
    """Anota a atualização antes de fechar o programa (diagnóstico na próxima abertura)."""
    try:
        (Path(temp_dir or tempfile.gettempdir()) / PENDING_FILE).write_text(
            json.dumps({"version": str(version), "at": time.time()}), encoding="utf-8")
    except OSError:
        pass


def check_pending_update(current: str = __version__, temp_dir: Path | None = None) -> tuple[str, list[str]] | None:
    """(versão alvo, últimas 8 linhas do log do atualizador) quando a atualização anotada não terminou.

    Remove a anotação. None sem pendência, com mais de 2 dias ou se a versão aberta já é a nova.
    """
    folder = Path(temp_dir or tempfile.gettempdir())
    path = folder / PENDING_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        path.unlink()
        target, at = str(data.get("version") or ""), float(data.get("at") or 0)
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    if not target or target == current or time.time() - at > PENDING_MAX_AGE_S:
        return None
    try:
        lines = (folder / HELPER_LOG).read_text(encoding="utf-8-sig", errors="replace").splitlines()[-8:]
    except OSError:
        lines = []
    return target, lines
