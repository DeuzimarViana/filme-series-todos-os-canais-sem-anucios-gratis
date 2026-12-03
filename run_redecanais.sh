#!/bin/bash
# RedeCanais CLI - Quick Launcher
# Funciona como usuario normal OU como root.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# ============================================================
# Descobre o usuario dono da sessao grafica (display/audio)
# ============================================================
find_session_user() {
    # 1. Usuario que iniciou o sudo
    if [ -n "$SUDO_USER" ] && [ "$SUDO_USER" != "root" ]; then
        echo "$SUDO_USER"; return
    fi
    # 2. logname (usuario do terminal)
    local lg
    lg=$(logname 2>/dev/null)
    if [ -n "$lg" ] && [ "$lg" != "root" ]; then
        echo "$lg"; return
    fi
    # 3. Quem tem sessao grafica ativa (who)
    local w
    w=$(who 2>/dev/null | grep -E ":[0-9]+|tty[0-9]" | head -1 | awk '{print $1}')
    if [ -n "$w" ] && [ "$w" != "root" ]; then
        echo "$w"; return
    fi
    echo ""
}

SESSION_USER=$(find_session_user)
SESSION_UID=""
if [ -n "$SESSION_USER" ]; then
    SESSION_UID=$(id -u "$SESSION_USER" 2>/dev/null)
fi

# ============================================================
# CONFIGURACAO DE AMBIENTE GRAFICO
# ============================================================
if [ -n "$SESSION_UID" ] && [ "$SESSION_UID" != "0" ]; then
    SESSION_RUNTIME="/run/user/$SESSION_UID"

    # XDG_RUNTIME_DIR (necessario para Wayland, PipeWire e sockets de usuario)
    if [ -z "$XDG_RUNTIME_DIR" ] && [ -d "$SESSION_RUNTIME" ]; then
        export XDG_RUNTIME_DIR="$SESSION_RUNTIME"
    fi

    # PULSE_SERVER (PipeWire/PulseAudio) - garante o audio no sink correto
    if [ -S "$SESSION_RUNTIME/pulse/native" ]; then
        export PULSE_SERVER="unix:$SESSION_RUNTIME/pulse/native"
    fi

    # DBUS (necessario para alguns players e para integracoes do desktop)
    if [ -z "$DBUS_SESSION_BUS_ADDRESS" ] && [ -S "$SESSION_RUNTIME/bus" ]; then
        export DBUS_SESSION_BUS_ADDRESS="unix:path=$SESSION_RUNTIME/bus"
    fi
fi

# ============================================================
# SOMENTE PARA ROOT: precisa de DISPLAY/XAUTHORITY e acesso ao X
# ============================================================
if [ "$(id -u)" -eq 0 ]; then
    # DISPLAY: herda do ambiente ou assume :0
    if [ -z "$DISPLAY" ]; then
        export DISPLAY=":0"
    fi

    # XAUTHORITY: necessario para acessar o X server
    if [ -z "$XAUTHORITY" ]; then
        for xa in "/home/$SESSION_USER/.Xauthority" \
                  /run/user/*/gdm/Xauthority \
                  /run/user/*/Xauthority \
                  /home/*/.Xauthority; do
            if [ -f "$xa" ]; then
                export XAUTHORITY="$xa"
                break
            fi
        done
    fi

    # Autoriza o root a conectar no X server
    if [ -n "$SESSION_USER" ]; then
        xhost +SI:localuser:root > /dev/null 2>&1 || true
    fi

    # XDG_RUNTIME_DIR proprio do root, caso ainda nao exista nenhum
    if [ -z "$XDG_RUNTIME_DIR" ]; then
        export XDG_RUNTIME_DIR="/run/user/0"
        mkdir -p "$XDG_RUNTIME_DIR" 2>/dev/null
        chmod 700 "$XDG_RUNTIME_DIR" 2>/dev/null
    fi
fi

# ============================================================
# VERIFICA VENV
# ============================================================
if [ ! -d "$VENV_DIR" ]; then
    echo "Ambiente virtual nao encontrado. Execute ./install.sh primeiro."
    exit 1
fi

# ============================================================
# EXECUTA O CLI
# ============================================================
source "$VENV_DIR/bin/activate"
exec python3 "$SCRIPT_DIR/redecanais_cli.py" "$@"
