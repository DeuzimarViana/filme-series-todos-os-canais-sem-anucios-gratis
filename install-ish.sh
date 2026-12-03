#!/bin/ash
# RedeCanais CLI - Instalador para iSH (iOS/iPadOS)
# Funciona no iSH Shell (Alpine Linux no iOS)
# Uso: ash install-ish.sh [--dns-1111] [--check-dns] [--force]

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# Cores (suportado no iSH)
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log_info() { echo -e "${CYAN}[*]${NC} $1"; }
log_ok()   { echo -e "${GREEN}[+]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[!]${NC} $1"; }
log_err()  { echo -e "${RED}[x]${NC} $1"; }

# Parse args
DNS_SETUP=false
CHECK_DNS=false
FORCE=false

for arg in "$@"; do
    case $arg in
        --dns-1111) DNS_SETUP=true ;;
        --check-dns) CHECK_DNS=true ;;
        --force) FORCE=true ;;
    esac
done

# Verifica se estamos no iSH (Alpine)
if [ ! -f "/etc/alpine-release" ]; then
    log_warn "Este script e para iSH (Alpine Linux no iOS)."
    log_info "Se estiver no iSH, ignore este aviso."
fi

# Verifica Python
if ! command -v python3 &> /dev/null; then
    log_err "Python 3 nao encontrado!"
    log_info "Instale com: apk add python3 py3-pip"
    exit 1
fi

# Verifica git
if ! command -v git &> /dev/null; then
    log_warn "git nao encontrado. Instalando..."
    apk add --no-cache git
fi

# Check DNS
check_dns_domains() {
    log_info "Verificando DNS dos dominios do site..."
    local failed=0
    for domain in redecanaisby.icu redeflixapi.click redeflixapi.cfd; do
        if nslookup "$domain" 2>/dev/null | grep -qE '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'; then
            echo -e "${GREEN}[+]${NC} DNS OK: $domain"
        else
            echo -e "${YELLOW}[!]${NC} DNS FALHOU: $domain (canais/filmes podem falhar)"
            failed=1
        fi
    done
    if [ $failed -eq 1 ]; then
        echo -e "${YELLOW}[!]${NC} Configure DNS: echo 'nameserver 1.1.1.1' > /etc/resolv.conf"
        echo
    fi
}

if [ "$CHECK_DNS" = true ]; then
    check_dns_domains
    exit 0
fi

# DNS setup for iSH (Alpine)
if [ "$DNS_SETUP" = true ]; then
    echo "nameserver 1.1.1.1" > /etc/resolv.conf
    echo "nameserver 1.0.0.1" >> /etc/resolv.conf
    echo -e "${GREEN}[+]${NC} DNS configurado para 1.1.1.1 / 1.0.0.1"
    exit 0
fi

# Verifica Python venv
if ! python3 -m venv --help &> /dev/null; then
    log_warn "python3-venv nao encontrado. Instalando..."
    apk add --no-cache python3-dev py3-virtualenv
fi

# Parse args
FORCE=false
for arg in "$@"; do
    case $arg in
        --force) FORCE=true ;;
    esac
done

# Modo install
case "${1:-}" in
    install|--install|-i|"")
        if [ -d "$VENV_DIR" ] && [ "${1:-}" != "install" ] && [ "${1:-}" != "--install" ] && [ "${1:-}" != "-i" ]; then
            echo -e "${CYAN}[*]${NC} Venv ja existe em: $VENV_DIR"
            echo -e "${CYAN}[*]${NC} Para reinstalar: ash install-ish.sh install --force"
            exit 0
        fi
        ;;
    --dns-1111)
        echo "nameserver 1.1.1.1" > /etc/resolv.conf
        echo "nameserver 1.0.0.1" >> /etc/resolv.conf
        echo -e "${GREEN}[+]${NC} DNS configurado para 1.1.1.1 / 1.0.0.1"
        exit 0
        ;;
    --check-dns)
        check_dns_domains
        exit 0
        ;;
    *)
        exec "$SCRIPT_DIR/run-ish.sh" "$@"
        ;;
esac

# Remove venv se --force
if [ "$FORCE" = true ] && [ -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}[!]${NC} Removendo venv existente..."
    rm -rf "$VENV_DIR"
fi

echo ""
echo "============================================================"
echo "  RedeCanais CLI - Instalador iSH (iOS/iPadOS)"
echo "============================================================"
echo ""

# Verifica dependencias do sistema (Alpine usa apk)
log_info "Verificando dependencias do iSH (Alpine)..."
apk update 2>/dev/null || true

PKGS_NEEDED=""
for cmd in mpv curl wget git nslookup; do
    if ! command -v "$cmd" &> /dev/null; then
        case "$cmd" in
            nslookup) PKGS_NEEDED="$PKGS_NEEDED bind-tools" ;;
            *) PKGS_NEEDED="$PKGS_NEEDED $cmd" ;;
        esac
    fi
done

if [ -n "$PKGS_NEEDED" ] && [ "$(id -u)" -eq 0 ]; then
    log_warn "Instalando: $PKGS_NEEDED"
    apk add --no-cache $PKGS_NEEDED
elif [ -n "$PKGS_NEEDED" ]; then
    log_warn "Precisa de root para instalar: $PKGS_NEEDED"
    log_warn "Execute: sudo apk add $PKGS_NEEDED"
fi

# Garante python3 e venv
if ! python3 -m venv --help &> /dev/null; then
    log_warn "Instalando python3-venv..."
    apk add --no-cache python3-dev py3-virtualenv 2>/dev/null || true
fi

# Cria venv
log_info "Criando ambiente virtual em: $VENV_DIR"
python3 -m venv "$VENV_DIR"

# Ativa e instala deps
log_info "Instalando dependencias Python..."
source "$VENV_DIR/bin/activate"
pip install --upgrade pip setuptools wheel > /dev/null 2>&1
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
    pip install -r "$SCRIPT_DIR/requirements.txt"
else
    pip install requests beautifulsoup4 rich pyperclip lxml pysocks yt-dlp
fi

# Verifica
if python3 -c "import requests, bs4, rich, pyperclip, lxml" 2>/dev/null; then
    log_ok "Dependencias Python OK!"
else
    log_err "Falha nas dependencias"
    exit 1
fi

# Torna executavel
chmod +x "$SCRIPT_DIR/run-ish.sh" "$SCRIPT_DIR/install-ish.sh" 2>/dev/null || true

# AVISO IMPORTANTE PARA iSH
echo -e "${YELLOW}[!]${NC} === IMPORTANTE PARA iSH (iOS) ==="
echo -e "${YELLOW}[!]${NC} Players de video no iOS via iSH:"
echo -e "${YELLOW}[!]${NC}   - mpv: nao disponivel no iSH (sem GPU/decodificacao HW)"
echo -e "${YELLOW}[!]${NC}   - O app abrira no navegador (Safari) automaticamente"
echo -e "${YELLOW}[!]${NC}   - Use 'Abrir no navegador' no menu (opcao 3)"
echo -e "${CYAN}[*]${NC} Dica: O app detecta iSH e usa navegador por padrao"
echo ""

# Check DNS
check_dns_domains

echo ""
echo -e "${GREEN}[+]${NC} Instalacao iSH concluida!"
echo ""
echo "Para executar:"
echo "  ./run-ish.sh"
echo "  ou: python3 redecanais_cli.py"
echo ""

# Executa automaticamente se nao foi so install
if [ -z "${1:-}" ]; then
    echo -e "${CYAN}[*]${NC} Iniciando RedeCanais CLI..."
    sleep 1
    exec "$SCRIPT_DIR/run-ish.sh"
fi