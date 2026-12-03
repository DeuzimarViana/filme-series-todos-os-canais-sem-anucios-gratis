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

Opcoes:
  --dns-1111    Configura DNS para 1.1.1.1 (Cloudflare) / 1.0.0.1
  --check-dns   Verifica DNS dos dominios do site (redecanaisby.icu, redeflixapi.click)
  --force       Remove venv existente e reinstala
  --help        Mostra esta ajuda
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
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

# Dominios criticos do site
CRITICAL_DOMAINS = [
    "redecanaisby.icu",
    "redeflixapi.click",
    "redeflixapi.cfd",
]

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
# DNS utilities
# ---------------------------------------------------------------------------
def check_dns_domains() -> bool:
    """Verifica DNS dos dominios criticos. Retorna True se todos OK."""
    log("Verificando DNS dos dominios do site...", "info")
    all_ok = True
    for domain in CRITICAL_DOMAINS:
        try:
            result = sh(["dig", "+short", domain], capture=True)
            ips = [line for line in result.stdout.strip().split('\n') if line]
            has_ip = any(line for line in ips if re.match(r'^\d+\.\d+\.\d+\.\d+$', line))
            if has_ip:
                log(f"DNS OK: {domain}", "ok")
            else:
                log(f"DNS FALHOU: {domain} (pode causar falha nos canais/filmes)", "warn")
                all_ok = False
        except Exception as e:
            log(f"DNS ERRO: {domain} ({e})", "warn")
            all_ok = False
    return all_ok


def warn_dns_issues() -> None:
    log("ALERTA: Um ou mais dominios nao resolvem via DNS.", "warn")
    log("Isso causara falha ao abrir canais/filmes.", "warn")
    log("Sugestao: Configure DNS 1.1.1.1 (Cloudflare) ou 8.8.8.8 (Google)", "info")
    log("  Opcao automatica: python3 install.py --dns-1111", "info")
    print()


def setup_dns_1111() -> None:
    log("Configurando DNS para 1.1.1.1 (Cloudflare)...", "info")
    if SYSTEM == "Linux":
        if is_linux_root():
            resolv = Path("/etc/resolv.conf")
            if resolv.read_text().strip().find("nameserver 1.1.1.1") >= 0:
                log("DNS 1.1.1.1 ja configurado em /etc/resolv.conf", "ok")
            else:
                try:
                    shutil.copy2("/etc/resolv.conf", f"/etc/resolv.conf.bak.{int(time.time())}")
                except Exception:
                    pass
                resolv.write_text("nameserver 1.1.1.1\nnameserver 1.0.0.1\n")
                log("DNS configurado para 1.1.1.1 / 1.0.0.1", "ok")
        else:
            log("Como usuario normal, nao e possivel alterar /etc/resolv.conf diretamente.", "warn")
            log("Execute como root: sudo python3 install.py --dns-1111", "info")
            log("Ou configure manualmente: echo 'nameserver 1.1.1.1' | sudo tee /etc/resolv.conf", "info")
    elif IS_WINDOWS:
        log("No Windows, use: netsh interface ip set dns \"Ethernet\" static 1.1.1.1", "info")
        log("Ou configure manualmente nas configuracoes de rede.", "info")
    elif IS_MACOS:
        log("No macOS, use: networksetup -setdnsservers Wi-Fi 1.1.1.1 1.0.0.1", "info")
    else:
        log("Sistema nao suportado para configuracao automatica de DNS.", "warn")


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
        "apt": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git xdg-utils libgl1 libegl1 alsa-utils",
        "dnf": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git mesa-libGL mesa-libEGL xdg-utils alsa-utils",
        "yum": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git mesa-libGL mesa-libEGL xdg-utils alsa-utils",
        "pacman": "python python-pip mpv vlc celluloid curl wget git mesa libglvnd xdg-utils alsa-utils",
        "zypper": "python3 python3-venv python3-pip mpv vlc celluloid curl wget git Mesa-libGL1 Mesa-libEGL1 xdg-utils alsa-utils",
        "apk": "python3 py3-pip mpv vlc curl wget git mesa-gl mesa-egl xdg-utils alsa-utils",
        "xbps-install": "python3 python3-pip mpv vlc celluloid curl wget git mesa-dri libGL libEGL xdg-utils alsa-utils",
    }.get(pm, "")
    if not pkgs:
        log(f"Gerenciador '{pm}' não mapeado para instalação de pacotes.", "warn")
        return

    # Só instala o que realmente falta (evita falha por pacote indisponível)
    missing = [p for p in pkgs.split() if not which(p)]
    if not missing:
        log("Todas as dependências de sistema já estão instaladas.", "ok")
        return

    base_cmd = [pm, "install", "-y"] + missing
    if sudo and sudo.strip():
        base_cmd = [sudo] + base_cmd
    sh(base_cmd, check=False)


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

    is_root = is_linux_root()
    if is_root:
        log("Executando como root: players gráficos exigem sessão do usuário real.", "warn")
        log("O app recupera XDG_RUNTIME_DIR, PULSE_SERVER e DISPLAY automaticamente.", "info")

    sudo = "" if is_root else "sudo"
    if not is_root and not which("sudo"):
        log("Você não é root e não tem sudo. Instalação de pacotes do sistema falhará.", "warn")

    install_players_linux(pm, sudo)

    py = find_python()
    if not py:
        log("Python 3 não encontrado. Instale python3 e python3-venv manualmente.", "err")
        sys.exit(1)

    # O venv fica NO DIRECTÓRIO DO PROJETO, para que install.sh,
    # run_redecanais.sh e install.py usem sempre o mesmo ambiente.
    venv_dir = REPO_DIR / "venv"
    bin_dir = Path.home() / ".local" / "bin"

    python_bin = create_venv(venv_dir, py)
    install_python_deps(python_bin)
    create_linux_launcher(REPO_DIR, python_bin, bin_dir)

    # Verificação rápida
    sh([str(python_bin), "-c", "import requests, bs4, rich, pyperclip, lxml; print('imports OK')"], check=False)

    log("Instalação Linux concluída!", "ok")
    log(f"Execute: {REPO_DIR / 'run_redecanais.sh'}", "info")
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

    # venv no diretório do projeto (mesmo ambiente usado por install.sh/run_redecanais.sh)
    venv_dir = REPO_DIR / "venv"
    bin_dir = Path.home() / ".local" / "bin"

    python_bin = create_venv(venv_dir, py)
    install_python_deps(python_bin)
    create_windows_launcher(REPO_DIR, python_bin, bin_dir)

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
    parser = argparse.ArgumentParser(
        description="RedeCanais CLI - Instalador Universal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python3 install.py              # Instalacao padrao
  python3 install.py --dns-1111   # Instala e configura DNS 1.1.1.1
  python3 install.py --check-dns  # So verifica DNS dos dominios
  python3 install.py --force      # Reinstala forçando remocao do venv
        """
    )
    parser.add_argument("--dns-1111", action="store_true",
                        help="Configura DNS para 1.1.1.1 (Cloudflare)")
    parser.add_argument("--check-dns", action="store_true",
                        help="Verifica DNS dos dominios do site")
    parser.add_argument("--force", action="store_true",
                        help="Remove venv existente e reinstala")
    args = parser.parse_args()

    print("=" * 60)
    print("  RedeCanais CLI - Instalador Universal")
    print(f"  SO: {SYSTEM} {platform.release()} ({platform.machine()})")
    print("=" * 60)

    if not SCRIPT.exists():
        log(f"Arquivo {SCRIPT_NAME} não encontrado ao lado do instalador.", "err")
        sys.exit(1)

    # Verifica DNS se solicitado ou por padrao (a menos que --dns-1111)
    if args.check_dns or (not args.dns_1111):
        if not check_dns_domains():
            warn_dns_issues()
            print()

    # Configura DNS se solicitado
    if args.dns_1111:
        setup_dns_1111()
        print()

    # Se apenas check-dns ou dns-1111, nao instala
    if args.check_dns or args.dns_1111:
        return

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
