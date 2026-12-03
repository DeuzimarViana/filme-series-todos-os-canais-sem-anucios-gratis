#!/bin/bash
# RedeCanais CLI - Launcher
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_ROOT/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Venv nao encontrado. Execute: ./scripts/installers/install.sh"
    exit 1
fi

source "$VENV_DIR/bin/activate"
exec python3 "$PROJECT_ROOT/redecanais_cli.py" "$@"
