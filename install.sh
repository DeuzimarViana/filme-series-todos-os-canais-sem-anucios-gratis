#!/bin/bash
# RedeCanais CLI - Launcher / Instalador Linux
# Detecção de distribuições e instalação multiplataforma via install.py

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

case "${1:-}" in
    install|--install|-i)
        echo "Executando instalador universal (install.py)..."
        exec python3 "$SCRIPT_DIR/install.py" install
        ;;
    *)
        # Modo launcher: executa o CLI diretamente com o venv local se existir
        VENV_DIR="$SCRIPT_DIR/venv"
        if [ -d "$VENV_DIR" ]; then
            source "$VENV_DIR/bin/activate"
            exec python3 "$SCRIPT_DIR/redecanais_cli.py" "$@"
        else
            echo "Ambiente virtual não encontrado. Execute primeiro:"
            echo "  $0 install"
            echo "ou:"
            echo "  python3 install.py"
            exit 1
        fi
        ;;
esac
