#!/data/data/com.termux/files/usr/bin/bash
# RedeCanais CLI - Instalador para Termux (Android)
# Funciona no Termux (terminal Linux no Android)
# Uso: bash install-termux.sh [--dns-1111] [--check-dns] [--force]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"
TERMUX_PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"

# Cores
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

# Verifica se estamos no Termux
if [ ! -d "/data/data/com.termux" ] && [ -z "$TERMUX_VERSION" ]; then
    log_warn "Este script e para Termux (Android)."
    log_info "Se estiver no Termux, ignore este aviso."
fi

# Verifica Python
if ! command -v python3 &> /dev/null; then
    log_err "Python 3 nao encontrado!"
    log_info "Instale com: pkg install python"
    exit 1
fi

# Verifica git
if ! command -v git &> /dev/null; then
    log_warn "git nao encontrado. Instalando..."
    pkg install -y git
fi

# Check DNS early
check_dns_domains() {
    log_info "Verificando DNS dos dominios do site..."
    local failed=0
    for domain in redecanaisby.icu redeflixapi.click redeflixapi.cfd; do
        if dig +short "$domain" 2>/dev/null | grep -qE '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'; then
            log_ok "DNS OK: $domain"
        else
            log_warn "DNS FALHOU: $domain (canais/filmes podem falhar)"
            failed=1
        fi
    done
    if [ $failed -eq 1 ]; then
        log_warn "Configure DNS: pkg install dnsutils && echo 'nameserver 1.1.1.1' > \$PREFIX/etc/resolv.conf"
        echo
    fi
}

if [ "$CHECK_DNS" = true ]; then
    check_dns_domains
    exit 0
fi

# DNS setup for Termux
if [ "$DNS_SETUP" = true ]; then
    log_info "Configurando DNS 1.1.1.1 no Termux..."
    echo "nameserver 1.1.1.1" > "$PREFIX/etc/resolv.conf"
    echo "nameserver 1.0.0.1" >> "$PREFIX/etc/resolv.conf"
    log_ok "DNS configurado para 1.1.1.1 / 1.0.0.1"
    exit 0
fi

# Verifica Python venv
if ! python3 -m venv --help &> /dev/null; then
    log_warn "python3-venv nao disponivel. No Termux, python3 ja vem com venv."
fi

# Modo install
case "${1:-}" in
    install|--install|-i|"")
        if [ -d "$VENV_DIR" ] && [ "${1:-}" != "install" ] && [ "${1:-}" != "--install" ] && [ "${1:-}" != "-i" ]; then
            log_info "Venv ja existe em: $VENV_DIR"
            log_info "Para reinstalar: ./install-termux.sh install --force"
            exit 0
        fi
        ;;
    --dns-1111)
        log_info "Configurando DNS 1.1.1.1..."
        echo "nameserver 1.1.1.1" > "$PREFIX/etc/resolv.conf"
        echo "nameserver 1.0.0.1" >> "$PREFIX/etc/resolv.conf"
        log_ok "DNS configurado"
        exit 0
        ;;
    --check-dns)
        check_dns_domains
        exit 0
        ;;
    *)
        exec "$SCRIPT_DIR/run-termux.sh" "$@"
        ;;
esac

# Remove venv se --force
if [ "$FORCE" = true ] && [ -d "$VENV_DIR" ]; then
    log_warn "Removendo venv existente..."
    rm -rf "$VENV_DIR"
fi

echo ""
echo "============================================================"
echo "  RedeCanais CLI - Instalador Termux (Android)"
echo "============================================================"
echo ""

# Verifica dependencias do sistema (Termux usa pkg)
log_info "Verificando dependencias do Termux..."
pkg update -y 2>/dev/null || true

PKGS_NEEDED=""
for cmd in mpv curl wget git dig; do
    if ! command -v "$cmd" &> /dev/null; then
        case "$cmd" in
            dig) PKGS_NEEDED="$PKGS_NEEDED dnsutils" ;;
            *) PKGS_NEEDED="$PKGS_NEEDED $cmd" ;;
        esac
    fi
done

if [ -n "$PKGS_NEEDED" ]; then
    log_warn "Instalando: $PKGS_NEEDED"
    pkg install -y $PKGS_NEEDED
fi

# Garante python3
if ! python3 -m venv --help &> /dev/null; then
    log_err "venv nao disponivel no python3 do Termux"
    exit 1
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
chmod +x "$SCRIPT_DIR/run-termux.sh" "$SCRIPT_DIR/install-termux.sh" 2>/dev/null || true

# AVISO IMPORTANTE PARA TERMUX
log_warn "=== IMPORTANTE PARA TERMUX ==="
log_warn "Players de video no Android:"
log_warn "  - mpv: funciona (pkg install mpv)"
log_warn "  - vlc: nao recomendado no Termux"
log_warn "  - O app abrira no navegador se mpv nao estiver instalado"
log_info ""
log_info "Dica: pkg install mpv termux-api"
log_info "      termux-setup-storage (para acesso a arquivos)"
echo ""

# Executa DNS check se nao foi skipado
if [ "$CHECK_DNS" != true ] && [ "$DNS_SETUP" != true ]; then
    check_dns_domains
fi

echo ""
log_ok "Instalacao Termux concluida!"
echo ""
echo "Para executar:"
echo "  ./run-termux.sh"
echo "  ou: python3 redecanais_cli.py"
echo ""

# Executa automaticamente se nao foi so install
if [ -z "${1:-}" ]; then
    log_info "Iniciando RedeCanais CLI..."
    sleep 1
    exec "$SCRIPT_DIR/run-termux.sh"
fi