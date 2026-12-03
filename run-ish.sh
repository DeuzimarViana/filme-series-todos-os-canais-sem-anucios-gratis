#!/bin/ash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_ROOT/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Venv nao encontrado. Execute: ash scripts/mobile/install-ish.sh install"
    exit 1
fi

if [ ! -f /etc/resolv.conf ] || ! grep -q "1.1.1.1" /etc/resolv.conf 2>/dev/null; then
    echo "nameserver 1.1.1.1" > /etc/resolv.conf
    echo "nameserver 1.0.0.1" >> /etc/resolv.conf
fi

export ISH_ENV=1
source "$VENV_DIR/bin/activate"
exec python3 "$PROJECT_ROOT/redecanais_cli.py" "$@"
