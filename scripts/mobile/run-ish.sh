#!/bin/ash
# RedeCanais CLI - Launcher para iSH (iOS/iPadOS)

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# Verifica venv
if [ ! -d "$VENV_DIR" ]; then
    echo "Venv nao encontrado. Execute: ash install-ish.sh"
    exit 1
fi

# Configura DNS fallback
if [ ! -f /etc/resolv.conf ] || ! grep -q "1.1.1.1" /etc/resolv.conf 2>/dev/null; then
    echo "nameserver 1.1.1.1" > /etc/resolv.conf
    echo "nameserver 1.0.0.1" >> /etc/resolv.conf
fi

# Detecta iSH e força modo navegador (sem player nativo)
export ISH_ENV=1

# Ativa venv e executa
source "$VENV_DIR/bin/activate"
exec python3 "$SCRIPT_DIR/redecanais_cli.py" "$@"