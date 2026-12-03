# RedeCanais CLI 🎬

Advanced interactive terminal client for **RedeCanais** - Watch movies, series, anime, novelas, and live TV channels directly from your terminal.

## Features

- 🎨 **Custom ASCII Banner** - Beautiful terminal interface
- 📱 **Interactive Menu System** - Navigate with keyboard
- 🎬 **Movies & Series Browser** - Paginated listings with thumbnails
- 📺 **Live TV Channels** - 100+ channels organized by category
- 🔍 **Search Functionality** - Find content instantly
- ⭐ **Favorites System** - Save your favorite content
- 📜 **Watch History** - Track what you've watched
- 👤 **Account Management** - Login/logout with session persistence
- ⚙️ **Configurable Settings** - Player, quality, auto-play, etc.
- 🎮 **External Player Integration** - mpv, VLC, Celluloid support
- 💾 **Smart Caching** - Faster loading with automatic cache
- 🔒 **Secure** - No credentials stored in plain text

## Documentação

- 📖 **Manual do Usuário:** [MANUAL.md](MANUAL.md) - Guia completo de instalação, uso e solução de problemas
- 🎨 **Banner ASCII:** [BANNER.txt](BANNER.txt) - Banner personalizado do projeto
- 📄 **Licença:** [LICENSE](LICENSE) - MIT License

## Screenshots

```
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║    ██████╗ ███████╗██████╗ ███████╗██████╗  █████╗ ██████╗ ███████╗██████╗  ║
║    ██╔══██╗██╔════╝██╔══██╗██╔════╝██╔══██╗██╔══██╗██╔══██╗██╔════╝██╔══██╗ ║
║    ██████╔╝█████╗  ██████╔╝█████╗  ██████╔╝███████║██████╔╝█████╗  ██████╔╝ ║
║    ██╔══██╗██╔══╝  ██╔══██╗██╔══╝  ██╔══██╗██╔══██║██╔══██╗██╔══╝  ██╔══██╗ ║
║    ██████╔╝███████╗██║  ██║███████╗██║  ██║██║  ██║██║  ██║███████╗██║  ██║ ║
║    ╚═════╝ ╚══════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ║
║                                                                              ║
║    ███████╗████████╗ █████╗ ██████╗ ██████╗  ██████╗ ██████╗ ███████╗       ║
║    ██╔════╝╚══██╔══╝██╔══██╗██╔══██╗██╔══██╗██╔═══██╗██╔══██╗██╔════╝       ║
║    ███████╗   ██║   ███████║██████╔╝██████╔╝██║   ██║██████╔╝█████╗         ║
║    ╚════██║   ██║   ██╔══██║██╔═══╝ ██╔══██╗██║   ██║██╔══██╗██╔══╝         ║
║    ███████║   ██║   ██║  ██║██║     ██║  ██║╚██████╔╝██║  ██║███████╗       ║
║    ╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝     ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝       ║
║                                                                              ║
║         🎬  Animes • Séries • Novelas • Filmes • Doramas • Desenhos  🎬      ║
║                    📺  Canais de TV Ao Vivo  📺                              ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

## Installation

### Quick Install (Recommended)

```bash
git clone https://github.com/DeuzimarViana/filme-series-todos-os-canais-sem-anucios-gratis.git
cd filme-series-todos-os-canais-sem-anucios-gratis
chmod +x install.sh
./install.sh
```

### Manual Install

```bash
# Install dependencies
pip3 install -r requirements.txt

# Run directly
python3 redecanais_cli.py
```

### Instalação Universal (Todas as distros Linux + Windows 10/11)

O projeto inclui um instalador único (`install.py`) que detecta automaticamente o
sistema operacional, a distribuição Linux e os gerenciadores de pacotes
disponíveis, e configura tudo (Python, venv, dependências, players e launcher).

```bash
# Clone e entre na pasta
git clone https://github.com/DeuzimarViana/filme-series-todos-os-canais-sem-anucios-gratis.git
cd filme-series-todos-os-canais-sem-anucios-gratis

# Executa o instalador universal
python3 install.py        # Linux / macOS
py install.py             # Windows 10/11 (se 'py' estiver disponível)
python install.py         # Windows 10/11
```

O instalador faz:
- Detecta a distro Linux (Ubuntu/Debian/Mint/Pop/Zorin/Kali/Parrot, Fedora/RHEL/CentOS/Rocky/Alma, Arch/Manjaro/EndeavourOS/Garuda, openSUSE/SLES, Alpine, etc.) e usa `apt`, `dnf`, `pacman`, `zypper`, `apk` ou `xbps-install` conforme disponível.
- No Windows 10/11, instala Python via **winget** (se não estiver presente) e tenta instalar `mpv`/`vlc` também via winget.
- Cria um ambiente virtual (`venv`) isolado no diretório do usuário (não requer root/administrador).
- Instala as dependências Python (`requirements.txt`).
- Cria um launcher (`redecanais`) e adiciona ao PATH do usuário.

Após a instalação:

```bash
redecanais        # depois de reiniciar o terminal / adicionar ~/.local/bin ao PATH
# ou diretamente:
python3 redecanais_cli.py
```

No Windows:

```cmd
redecanais.bat    # ou redecanais.ps1
```

### Requirements

- Python 3.8+
- **Video Player** (pelo menos um):
  - `mpv` (recomendado)
  - `vlc`
  - `celluloid`
- Caso nenhum player esteja instalado, os vídeos são abertos no navegador padrão (opção "navegador" nas configurações).

## Usage

```bash
# After installation
redecanais

# Or directly
python3 redecanais_cli.py
```

### Navigation

- **Numbers** - Select menu items
- **N/P** - Next/Previous page
- **B** - Search
- **V/Enter** - Back/Go back
- **Ctrl+C** - Exit/Quit

### Main Menu Options

1. **🎬 Filmes & Séries** - Browse movies and series
   - Novos Lançamentos
   - Mais Populares
   - Filmes / Séries
   - Por Categoria
2. **📺 Canais de TV Ao Vivo** - Watch live TV
   - Todos os Canais
   - Por Categoria (Esportes, Filmes, Notícias, Kids, etc.)
   - Buscar Canal
3. **🔍 Buscar Conteúdo** - Search across all content
4. **⭐ Favoritos** - Your saved favorites
5. **📜 Histórico** - Recently watched
6. **📂 Categorias** - Browse by genre/category
7. **👤 Conta / Login** - Manage your account
8. **⚙️ Configurações** - Customize player, quality, etc.

## Configuration

Settings are stored in `~/.config/redecanais_cli/config.json`:

```json
{
  "player": "mpv",
  "quality_preference": "1080p",
  "auto_play": false,
  "show_thumbnails": true,
  "items_per_page": 20,
  "cache_ttl": 300,
  "language": "pt-BR"
}
```

### Change Video Player

```bash
# In the app: Settings → Player
# Or edit config directly:
echo '{"player": "vlc"}' > ~/.config/redecanais_cli/config.json
```

Supported players: `mpv`, `vlc`, `celluloid`, or custom command like `mpv --vo=gpu-next`

### Áudio (Linux)

O app usa PipeWire/PulseAudio (`--ao=pulse`) automaticamente quando estiver ativo. Se não houver, ele detecta e testa os dispositivos ALSA (`aplay -l`). Em Settings há a opção "Detectar dispositivo de áudio automaticamente". Requer `alsa-utils` (e `pactl`, do `pipewire-pulse`/`pulseaudio`).

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `1-9` | Select menu item |
| `N` | Next page |
| `P` | Previous page |
| `B` | Search |
| `V` | Back/Exit current view |
| `Enter` | Confirm/Play |
| `Ctrl+C` | Quit application |

## Project Structure

```
filme-series-todos-os-canais-sem-anucios-gratis/
├── redecanais_cli.py        # Main application
├── requirements.txt         # Python dependencies
├── install.py               # Universal installer (Linux/macOS/Windows)
├── install.sh               # Linux launcher/installer
├── run_redecanais.sh        # Launcher (Linux/macOS)
├── run_redecanais.bat       # Launcher (Windows)
├── demo.py                  # Demo script
├── MANUAL.md                # User manual (pt-BR)
├── BANNER.txt               # ASCII banner
├── test_*.py / debug_*.py   # Test and debug scripts
└── README.md                # This file
```

## How It Works

1. **HTML Parsing** - Uses BeautifulSoup to parse RedeCanais pages
2. **Session Management** - Persistent login with cookie storage
3. **Video Extraction** - Finds embed URLs and extracts direct stream links
4. **External Player** - Launches mpv/VLC with the stream URL
5. **Caching** - Caches HTML responses for 5 minutes by default

## Supported Content

- ✅ Movies (Filmes)
- ✅ Series (Séries)
- ✅ Anime (Animes)
- ✅ Novelas
- ✅ Doramas
- ✅ Cartoons (Desenhos)
- ✅ Live TV Channels (100+ channels)
  - Globo, SBT, Record, Band
  - ESPN, Sportv, Premiere
  - HBO, Telecine, Warner
  - Discovery, History, NatGeo
  - Cartoon Network, Nickelodeon
  - News: CNN, BandNews, GloboNews
  - And many more...

## Troubleshooting

### "Player not found"
```bash
# Install mpv (recommended)
sudo apt install mpv  # Ubuntu/Debian
sudo dnf install mpv  # Fedora
sudo pacman -S mpv    # Arch / CachyOS
```

### "Login failed"
- Check your credentials
- Ensure you're not using 2FA (not supported yet)
- Try logging in via browser first

### "No stream found"
- Some content may require login
- Try opening in browser first: Option 3 (🌐 Abrir no navegador)
- Check if content is geo-blocked
- If the domain does not resolve (`Name or service not known`), your ISP's DNS may be blocking it: try another DNS such as `1.1.1.1`

### Sem áudio
- Instale `alsa-utils` e confira `aplay -l` e `pactl list short sinks`
- Em Settings use "Detectar dispositivo de áudio automaticamente"

### Slow loading
- Clear cache: Main Menu → 🧹 Limpar Cache
- Reduce items per page in Settings
- Check internet connection

## Legal Disclaimer

⚠️ **This tool is for educational purposes only.** 

- This project does not host any content
- It only provides a terminal interface to access publicly available web pages
- Users are responsible for complying with local laws and terms of service
- Support the official content creators when possible

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - See LICENSE file for details.

## Acknowledgments

- [Rich](https://github.com/Textualize/rich) - Beautiful terminal formatting
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) - HTML parsing
- [Requests](https://requests.readthedocs.io/) - HTTP library
- RedeCanais - Content source

---

**Made with ❤️ for terminal enthusiasts**
