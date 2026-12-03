#!/data/data/com.termux/files/usr/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_ROOT/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Venv nao encontrado. Execute: bash scripts/mobile/install-termux.sh install"
    exit 1
fi

if [ -z "$(grep 'nameserver 1.1.1.1' "$PREFIX/etc/resolv.conf" 2>/dev/null)" ]; then
    echo "nameserver 1.1.1.1" > "$PREFIX/etc/resolv.conf"
    echo "nameserver 1.0.0.1" >> "$PREFIX/etc/resolv.conf"
fi

source "$VENV_DIR/bin/activate"
exec python3 "$PROJECT_ROOT/redecanais_cli.py" "$@"
