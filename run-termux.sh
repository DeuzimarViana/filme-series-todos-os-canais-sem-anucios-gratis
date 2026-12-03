#!/data/data/com.termux/files/usr/bin/bash
# RedeCanais CLI - Launcher para Termux (Android)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# Verifica venv
if [ ! -d "$VENV_DIR" ]; then
    echo "Venv nao encontrado. Execute: bash install-termux.sh"
    exit 1
fi

# Configura DNS se nao estiver setado (fallback para 1.1.1.1)
if [ -z "$(grep 'nameserver 1.1.1.1' "$PREFIX/etc/resolv.conf" 2>/dev/null)" ]; then
    echo "nameserver 1.1.1.1" > "$PREFIX/etc/resolv.conf"
    echo "nameserver 1.0.0.1" >> "$PREFIX/etc/resolv.conf"
fi

# Ativa venv e executa
source "$VENV_DIR/bin/activate"
exec python3 "$SCRIPT_DIR/redecanais_cli.py" "$@"