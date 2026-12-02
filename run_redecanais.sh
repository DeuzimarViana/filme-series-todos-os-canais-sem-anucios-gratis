#!/bin/bash
# RedeCanais CLI - Quick Launcher

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Ambiente virtual não encontrado. Execute ./install.sh primeiro."
    exit 1
fi

source "$VENV_DIR/bin/activate"
python3 "$SCRIPT_DIR/redecanais_cli.py" "$@"