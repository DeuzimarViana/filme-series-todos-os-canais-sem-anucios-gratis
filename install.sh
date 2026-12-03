#!/bin/bash
# RedeCanais CLI - Instalador Linux
# Cria venv na pasta do projeto e instala dependencias
# Funciona como usuario normal OU como root
# Uso: ./install.sh [install|--install|-i] [--force]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

log_info() { echo -e "${CYAN}[*]${NC} $1"; }
log_ok()   { echo -e "${GREEN}[+]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[!]${NC} $1"; }
log_err()  { echo -e "${RED}[x]${NC} $1"; }

IS_ROOT=0
if [ "$(id -u)" -eq 0 ]; then
    IS_ROOT=1
    log_warn "Executando como ROOT."
    log_warn "Players de video (mpv) funcionam, mas VLC requer tratamento especial."
fi

# Verifica Python 3
if ! command -v python3 &> /dev/null; then
    log_err "Python 3 nao encontrado!"
    log_info "Instale com: apt install python3 python3-venv python3-pip"
    exit 1
fi

# Modo install explicito ou implicito (se venv nao existe)
case "${1:-}" in
    install|--install|-i|"")
        if [ -d "$VENV_DIR" ] && [ "${1:-}" != "install" ] && [ "${1:-}" != "--install" ] && [ "${1:-}" != "-i" ]; then
            log_info "Ambiente virtual ja existe em: $VENV_DIR"
            log_info "Para reinstalar: ./install.sh install --force"
            exit 0
        fi
        ;;
    *)
        # Qualquer outro argumento: repassa para o CLI
        exec "$SCRIPT_DIR/run_redecanais.sh" "$@"
        ;;
esac

# Remove venv se --force
if [ "${2:-}" = "--force" ] && [ -d "$VENV_DIR" ]; then
    log_warn "Removendo venv existente..."
    rm -rf "$VENV_DIR"
fi

echo ""
echo "============================================================"
echo "  RedeCanais CLI - Instalador"
echo "============================================================"
echo ""

# Instala dependencias do sistema (players e libs)
log_info "Verificando dependencias do sistema..."
PKGS_NEEDED=""
for cmd in mpv vlc curl wget git xdg-open; do
    if ! command -v "$cmd" &> /dev/null; then
        case "$cmd" in
            xdg-open) PKGS_NEEDED="$PKGS_NEEDED xdg-utils" ;;
            *)        PKGS_NEEDED="$PKGS_NEEDED $cmd" ;;
        esac
    fi
done

if [ -n "$PKGS_NEEDED" ]; then
    log_warn "Pacotes faltando:$PKGS_NEEDED"
    log_info "Instalando..."
    apt install -y $PKGS_NEEDED python3-venv python3-pip libgl1 libegl1 2>/dev/null || true
fi

# Garante python3-venv
if ! python3 -m venv --help &> /dev/null; then
    log_warn "python3-venv nao encontrado. Instalando..."
    apt install -y python3-venv python3-pip
fi

# Cria ambiente virtual
log_info "Criando ambiente virtual em: $VENV_DIR"
python3 -m venv "$VENV_DIR"

# Ativa venv e instala dependencias
log_info "Instalando dependencias Python..."
source "$VENV_DIR/bin/activate"

pip install --upgrade pip setuptools wheel > /dev/null 2>&1
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
    pip install -r "$SCRIPT_DIR/requirements.txt"
else
    pip install requests beautifulsoup4 rich pyperclip lxml pysocks yt-dlp
fi

# Verifica imports criticos
log_info "Verificando instalacao..."
if python3 -c "import requests, bs4, rich, pyperclip, lxml" 2>/dev/null; then
    log_ok "Todas as dependencias Python instaladas com sucesso!"
else
    log_err "Erro na verificacao das dependencias!"
    exit 1
fi

# Torna scripts executaveis
chmod +x "$SCRIPT_DIR/run_redecanais.sh" "$SCRIPT_DIR/install.sh" 2>/dev/null || true

# Se rodando como root, informa sobre as limitacoes dos players
if [ "$IS_ROOT" -eq 1 ]; then
    log_info "Configurando ambiente para root..."
    log_info "VLC nao roda como root (seguranca) - o app usa mpv automaticamente."
    log_info "O ambiente grafico (XDG_RUNTIME_DIR, PULSE_SERVER, DISPLAY) sera recuperado."
fi

echo ""
log_ok "Instalacao concluida!"
echo ""
echo "Para executar:"
echo "  ./run_redecanais.sh"
echo "  ou: python3 redecanais_cli.py"
echo ""

# Executa o app automaticamente se nao foi pedido so install
if [ -z "${1:-}" ]; then
    log_info "Iniciando RedeCanais CLI..."
    sleep 1
    exec "$SCRIPT_DIR/run_redecanais.sh"
fi
