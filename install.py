#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RedeCanais CLI - Instalador Universal
======================================
Funciona em:
  - Linux: Ubuntu/Debian, Mint, Pop!_OS, Zorin, Kali, Parrot, Fedora, RHEL,
           CentOS, Rocky, AlmaLinux, Arch, Manjaro, EndeavourOS, Garuda,
           openSUSE, SLES, Alpine, e qualquer outra com python3 + venv.
  - Windows: 10 e 11 (via winget/choco para Python e players, venv local).
  - macOS: também suportado (opcional).

Uso:
  python3 install.py          (Linux/macOS)
  py install.py               (Windows, se 'py' estiver disponível)
  python install.py           (Windows)
"""

from __future__ import annotations

import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import List, Optional, Tuple

SYSTEM = platform.system()
IS_WINDOWS = SYSTEM == "Windows"
IS_LINUX = SYSTEM == "Linux"
IS_MACOS = SYSTEM == "Darwin"

APP_NAME = "redecanais-cli"
SCRIPT_NAME = "redecanais_cli.py"
REPO_DIR = Path(__file__).resolve().parent
SCRIPT = REPO_DIR / SCRIPT_NAME
REQUIREMENTS = REPO_DIR / "requirements.txt"

# ---------------------------------------------------------------------------
# Utilitários de output / execução
# ---------------------------------------------------------------------------
def log(msg: str, style: str = "info") -> None:
    prefix = {
        "info": "[*]", "ok": "[+]", "warn": "[!]", "err": "[x]",
        "step": "==>", "cmd": "   $",
    }.get(style, "[*]")
    print(f"{prefix} {msg}")


def sh(cmd: List[str], check: bool = False, capture: bool = False,
       env: Optional[dict] = None, **kwargs) -> subprocess.CompletedProcess:
    """Executa um comando, exibindo-o. Retorna CompletedProcess."""
    log(" ".join(cmd), "cmd")
    run_env = dict(os.environ)
    if env:
        run_env.update(env)
    try:
        return subprocess.run(
            cmd, check=check, capture_output=capture, text=True,
            env=run_env, **kwargs,
        )
    except FileNotFoundError:
        if check:
            raise
        cp = subprocess.CompletedProcess(cmd, 127, "", "comando não encontrado")
        return cp


def which(exe: str) -> Optional[str]:
    return shutil.which(exe)


def is_windows_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def is_linux_root() -> bool:
    try:
        return os.geteuid() == 0
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Detecção de distribuição Linux
# ---------------------------------------------------------------------------
def detect_linux_distro() -> Tuple[str, str, str]:
    """Retorna (ID, ID_LIKE, VERSION_ID) a partir de /etc/os-release."""
    distro_id = "unknown"
    like = ""
    version = ""
    try:
        with open("/etc/os-release", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("ID="):
                    distro_id = line.split("=", 1)[1].strip('"')
                elif line.startswith("ID_LIKE="):
                    like = line.split("=", 1)[1].strip('"')
                elif line.startswith("VERSION_ID="):
                    version = line.split("=", 1)[1].strip('"')
    except Exception:
        pass
    return distro_id, like, version


def linux_pkg_manager() -> Optional[str]:
    for pm in ("apt", "dnf", "yum", "pacman", "zypper", "apk", "xbps-install"):
        if which(pm):
            return pm
    return None


# ---------------------------------------------------------------------------
# Python / venv
# ---------------------------------------------------------------------------
def find_python() -> Optional[str]:
    """Encontra um interpretador Python 3 disponível."""
    candidates = ["python3", "python", "py"] if IS_WINDOWS else ["python3", "python"]
    for c in candidates:
        p = which(c)
        if p:
            try:
                out = sh([p, "--version"], capture=True).stdout.strip()
                if "Python 3" in out:
                    return p
            except Exception:
                continue
    return None


def ensure_python_windows() -> Optional[str]:
    """No Windows, garante que exista Python 3 (tenta winget se faltar)."""
    py = find_python()
    if py:
        return py
    log("Python não encontrado. Tentando instalar via winget...", "warn")
    if which("winget"):
        sh([
            "winget", "install", "--id", "Python.Python.3.12", "-e",
            "--accept-package-agreements", "--accept-source-agreements",
        ], check=False)
        # winget pode exigir logout/login para atualizar o PATH; tenta de novo
        py = find_python()
    return py


def create_venv(venv_dir: Path, python: str) -> Path:
    venv_dir.mkdir(parents=True, exist_ok=True)
    sh([python, "-m", "venv", str(venv_dir)], check=True)
    # Ajusta shebang dos scripts do venv (especialmente pip) no Windows
    py_bin = venv_dir / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")
    if IS_WINDOWS:
        for name in ("pip.exe", "pip3.exe", "python.exe"):
            p = venv_dir / "Scripts" / name
            if p.exists():
                try:
                    subprocess.run(
                        [str(py_bin), "-m", "pip", "install", "--upgrade", "pip"],
                        check=False, capture_output=True,
                    )
                except Exception:
                    pass
                break
    return py_bin


def install_python_deps(python_bin: Path) -> None:
    sh([str(python_bin), "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"], check=False)
    if REQUIREMENTS.exists():
        sh([str(python_bin), "-m", "pip", "install", "-r", str(REQUIREMENTS)], check=True)
    else:
        sh([str(python_bin), "-m", "pip", "install", "requests", "beautifulsoup4",
            "rich", "pyperclip", "lxml", "pysocks"], check=True)
    # yt-dlp é opcional mas muito útil (download)
    sh([str(python_bin), "-m", "pip", "install", "yt-dlp"], check=False)


# ---------------------------------------------------------------------------
# Players de vídeo
# ---------------------------------------------------------------------------
def find_players() -> List[str]:
    found = []
    for p in ("mpv", "vlc", "celluloid"):
        if which(p):
            found.append(p)
    return found


def install_players_linux(pm: str, sudo: str) -> None:
    pkgs = {
        "apt": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git xdg-utils libgl1-mesa-glx libegl1-mesa",
        "dnf": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git mesa-libGL mesa-libEGL xdg-utils",
        "yum": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git mesa-libGL mesa-libEGL xdg-utils",
        "pacman": "python python-pip mpv vlc celluloid curl wget git mesa libglvnd xdg-utils",
        "zypper": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git Mesa-libGL1 Mesa-libEGL1 xdg-utils",
        "apk": "python3 py3-pip mpv vlc curl wget git mesa-gl mesa-egl xdg-utils",
        "xbps-install": "python3 python3-pip mpv vlc celluloid curl wget git mesa-dri libGL libEGL xdg-utils",
    }.get(pm, "")
    if not pkgs:
        log(f"Gerenciador '{pm}' não mapeado para instalação de pacotes.", "warn")
        return
    cmd = ([sudo, pm, "install", "-y"] + pkgs.split()) if pm == "apt" else \
          ([sudo, pm, "install", "-y"] + pkgs.split()) if pm in ("dnf", "yum", "pacman", "zypper", "apk", "xbps-install") else \
          ([sudo, pm, "install", "-y"] + pkgs.split())
    sh(cmd, check=False)


def install_players_windows() -> List[str]:
    """Tenta instalar mpv e vlc via winget (sem exigir admin sempre)."""
    installed: List[str] = []
    if not which("winget"):
        log("winget não encontrado. Instale mpv/vlc manualmente se quiser assistir vídeos.", "warn")
        return installed
    for app_id, name in [("video.mpv", "mpv"), ("VideoLAN.VLC", "vlc")]:
        if which(name):
            installed.append(name)
            continue
        log(f"Instalando {name} via winget...", "step")
        sh(["winget", "install", "--id", app_id, "-e",
            "--accept-package-agreements", "--accept-source-agreements"], check=False)
        if which(name):
            installed.append(name)
    return installed


# ---------------------------------------------------------------------------
# Launcher / PATH
# ---------------------------------------------------------------------------
def windows_add_to_user_path(dir_path: Path) -> None:
    """Adiciona um diretório ao PATH do usuário via registro (HKCU)."""
    try:
        import winreg  # type: ignore
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_ALL_ACCESS)
        try:
            current, _ = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            current = ""
        new_path = str(dir_path)
        if current and new_path not in current.split(";"):
            current = current.rstrip(";") + ";" + new_path
        elif not current:
            current = new_path
        else:
            winreg.CloseKey(key)
            return
        winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, current)
        winreg.CloseKey(key)
        log("PATH do usuário atualizado (reinicie o terminal para aplicar).", "ok")
    except Exception as e:
        log(f"Não foi possível atualizar o PATH automaticamente: {e}", "warn")
        log(f"Adicione manualmente ao PATH: {dir_path}", "warn")


def create_linux_launcher(install_dir: Path, venv_python: Path, bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    launcher = bin_dir / APP_NAME
    launcher.write_text(
        f"#!/bin/bash\n# RedeCanais CLI Launcher\n"
        f"VENV_PYTHON=\"{venv_python}\"\n"
        f"SCRIPT_DIR=\"{install_dir}\"\n"
        f"exec \"$VENV_PYTHON\" \"$SCRIPT_DIR/{SCRIPT_NAME}\" \"$@\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    log(f"Launcher criado: {launcher}", "ok")
    if str(bin_dir) not in os.environ.get("PATH", ""):
        log(f"Adicione {bin_dir} ao seu PATH (ex.: ~/.bashrc, ~/.zshrc).", "warn")


def create_windows_launcher(install_dir: Path, venv_python: Path, bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    bat = bin_dir / f"{APP_NAME}.bat"
    ps1 = bin_dir / f"{APP_NAME}.ps1"
    bat.write_text(
        f"@echo off\n:: RedeCanais CLI Launcher\n"
        f"setlocal\nset VENV_PYTHON={venv_python}\nset SCRIPT_DIR={install_dir}\n"
        f"\"%VENV_PYTHON%\" \"%SCRIPT_DIR%\\{SCRIPT_NAME}\" %*\n",
        encoding="utf-8",
    )
    ps1.write_text(
        f"# RedeCanais CLI Launcher\n"
        f"$VENV_PYTHON = '{venv_python}'\n"
        f"$SCRIPT_DIR = '{install_dir}'\n"
        f"& $VENV_PYTHON \"$SCRIPT_DIR\\{SCRIPT_NAME}\" $args\n",
        encoding="utf-8",
    )
    log(f"Launcher criado: {bat}", "ok")
    log(f"Launcher criado: {ps1}", "ok")
    windows_add_to_user_path(bin_dir)


def create_macos_launcher(install_dir: Path, venv_python: Path, bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    launcher = bin_dir / APP_NAME
    launcher.write_text(
        f"#!/bin/bash\n# RedeCanais CLI Launcher\n"
        f"VENV_PYTHON=\"{venv_python}\"\n"
        f"SCRIPT_DIR=\"{install_dir}\"\n"
        f"exec \"$VENV_PYTHON\" \"$SCRIPT_DIR/{SCRIPT_NAME}\" \"$@\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    log(f"Launcher criado: {launcher}", "ok")


# ---------------------------------------------------------------------------
# Instalação por SO
# ---------------------------------------------------------------------------
def install_linux() -> None:
    distro_id, like, version = detect_linux_distro()
    log(f"Distribuição detectada: {distro_id} {version} (like={like})", "info")

    pm = linux_pkg_manager()
    if not pm:
        log("Nenhum gerenciador de pacotes suportado encontrado.", "err")
        sys.exit(1)
    log(f"Gerenciador de pacotes: {pm}", "info")

    sudo = "" if is_linux_root() else "sudo"
    if not is_linux_root() and not which("sudo"):
        log("Você não é root e não tem sudo. Instalação de pacotes do sistema falhará.", "warn")

    install_players_linux(pm, sudo)

    py = find_python()
    if not py:
        log("Python 3 não encontrado. Instale python3 e python3-venv manualmente.", "err")
        sys.exit(1)

    # Diretórios de instalação (usuário, sem precisar de root)
    install_dir = Path.home() / ".local" / "share" / APP_NAME
    venv_dir = install_dir / "venv"
    bin_dir = Path.home() / ".local" / "bin"

    # Copia o script e requirements para o diretório de instalação
    install_dir.mkdir(parents=True, exist_ok=True)
    if SCRIPT.exists():
        shutil.copy2(SCRIPT, install_dir / SCRIPT_NAME)
    if REQUIREMENTS.exists():
        shutil.copy2(REQUIREMENTS, install_dir / "requirements.txt")

    python_bin = create_venv(venv_dir, py)
    install_python_deps(python_bin)
    create_linux_launcher(install_dir, python_bin, bin_dir)

    # Verificação rápida
    sh([str(python_bin), "-c", "import requests, bs4, rich, pyperclip, lxml; print('imports OK')"], check=False)

    log("Instalação Linux concluída!", "ok")
    log(f"Execute: {bin_dir / APP_NAME}", "info")
    log(f"Ou: source ~/.bashrc  (se adicionou {bin_dir} ao PATH)  =>  redecanais", "info")


def install_windows() -> None:
    log("Windows detectado (10/11).", "info")
    admin = is_windows_admin()
    log(f"Executando como administrador: {admin}", "info")

    py = ensure_python_windows()
    if not py:
        log("Não foi possível encontrar/instalar Python 3.", "err")
        log("Baixe em https://python.org e reinstale marcando 'Add Python to PATH'.", "warn")
        sys.exit(1)

    install_players_windows()

    # Diretório de instalação no perfil do usuário (não precisa de admin)
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    install_dir = Path(local_app_data) / APP_NAME
    venv_dir = install_dir / "venv"
    bin_dir = Path.home() / ".local" / "bin"

    install_dir.mkdir(parents=True, exist_ok=True)
    if SCRIPT.exists():
        shutil.copy2(SCRIPT, install_dir / SCRIPT_NAME)
    if REQUIREMENTS.exists():
        shutil.copy2(REQUIREMENTS, install_dir / "requirements.txt")

    python_bin = create_venv(venv_dir, py)
    install_python_deps(python_bin)
    create_windows_launcher(install_dir, python_bin, bin_dir)

    log("Instalação Windows concluída!", "ok")
    log(f"Execute: {bin_dir / f'{APP_NAME}.bat'}  (ou .ps1)", "info")
    log("Reinicie o terminal para que o PATH entre em efeito, então digite: redecanais", "info")


def install_macos() -> None:
    log("macOS detectado.", "info")
    py = find_python()
    if not py:
        log("Python 3 não encontrado. Instale via https://python.org ou brew install python", "err")
        sys.exit(1)

    # Tenta instalar players via brew se disponível
    if which("brew"):
        for p in ("mpv", "vlc"):
            if not which(p):
                sh(["brew", "install", p], check=False)

    install_dir = Path.home() / ".local" / "share" / APP_NAME
    venv_dir = install_dir / "venv"
    bin_dir = Path.home() / ".local" / "bin"

    install_dir.mkdir(parents=True, exist_ok=True)
    if SCRIPT.exists():
        shutil.copy2(SCRIPT, install_dir / SCRIPT_NAME)
    if REQUIREMENTS.exists():
        shutil.copy2(REQUIREMENTS, install_dir / "requirements.txt")

    python_bin = create_venv(venv_dir, py)
    install_python_deps(python_bin)
    create_macos_launcher(install_dir, python_bin, bin_dir)

    log("Instalação macOS concluída!", "ok")
    log(f"Execute: {bin_dir / APP_NAME}", "info")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 60)
    print("  RedeCanais CLI - Instalador Universal")
    print(f"  SO: {SYSTEM} {platform.release()} ({platform.machine()})")
    print("=" * 60)

    if not SCRIPT.exists():
        log(f"Arquivo {SCRIPT_NAME} não encontrado ao lado do instalador.", "err")
        sys.exit(1)

    if IS_WINDOWS:
        install_windows()
    elif IS_LINUX:
        install_linux()
    elif IS_MACOS:
        install_macos()
    else:
        log(f"SO não suportado automaticamente: {SYSTEM}", "warn")
        log("Você pode instalar manualmente:", "info")
        log("  python3 -m venv venv && venv/bin/pip install -r requirements.txt", "info")
        log("  python3 redecanais_cli.py", "info")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInstalação cancelada pelo usuário.")
        sys.exit(130)
    except Exception as e:
        log(f"Erro inesperado durante a instalação: {e}", "err")
        import traceback
        traceback.print_exc()
        sys.exit(1)
