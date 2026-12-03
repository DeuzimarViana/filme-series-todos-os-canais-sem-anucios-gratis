# RedeCanais CLI - Project Summary

## Overview
Advanced interactive terminal client for **RedeCanais** (redecanaisby.icu) with a beautiful ASCII banner, interactive menus, and comprehensive content browsing capabilities.

## Files Created

### Core Application
| File | Description |
|------|-------------|
| `redecanais_cli.py` | Main application (~54KB, 1285 lines) |
| `requirements.txt` | Python dependencies |
| `install.sh` | Automated installation script |
| `run_redecanais.sh` | Quick launcher script |

### Documentation
| File | Description |
|------|-------------|
| `README.md` | Complete documentation with screenshots |
| `LICENSE` | MIT License |
| `PROJECT_SUMMARY.md` | This file |

### Test & Demo Scripts
| File | Description |
|------|-------------|
| `test_cli.py` | Component unit tests |
| `demo.py` | Non-interactive demonstration |
| `debug_parser.py` | Parser debugging utility |
| `debug_search.py` | Search debugging utility |

## Features Implemented

### 🎨 Visual Interface
- Custom ASCII art banner (RedeCanais branding)
- Rich terminal UI with colors, tables, panels
- Responsive layout with Columns, Panels, Progress bars
- Professional menu system with numbered options

### 📱 Interactive Menu System
- Main menu with 10 options
- Contextual submenus (Movies, Channels, Account, Settings)
- Keyboard navigation (numbers, N/P for pagination, B for search, V for back)
- Input validation with rich prompts

### 🎬 Movies & Series Browser
- **New Releases** - Latest additions (54 items loaded)
- **Popular** - Most viewed content
- **Movies/Series** - Dedicated category pages
- **By Category** - 32 genres (Action, Comedy, Drama, Anime, etc.)
- **Pagination** - Next/Previous page navigation
- **Rich listings** - Title, quality badge (1080p/720p), type (Movie/Series), views, date

### 📺 Live TV Channels (254 channels)
- **All Channels** - Complete listing
- **By Category** - 23 categories:
  - Globo, HBO, ESPN, Premiere (premium)
  - Sports, News, Kids, Movies, Series
  - Discovery, History, Documentary
  - Adult, Variedades, Abertos (free-to-air)
- **Channel info** - Number, name, category, logo indicator
- **Search** - Filter channels by name/category

### 🔍 Search Functionality
- Global search across movies/series
- Channel search by name/category
- Real-time results display

### ⭐ Favorites & History
- Persistent favorites (JSON config)
- Watch history (last 50 items)
- Add/remove from favorites
- Access via Account menu

### 👤 Account Management
- **Login/Logout** - Session persistence with cookies
- **Profile** - View logged-in user
- **Session restore** - Auto-login on startup
- Secure credential handling (getpass)

### ⚙️ Configuration System
- JSON-based config (`~/.config/redecanais_cli/config.json`)
- **Player selection** - mpv, vlc, celluloid, custom
- **Quality preference** - 4K, 1080p, 720p, 480p, Auto
- **Auto-play** toggle
- **Items per page** (5-100)
- **Cache TTL** configuration
- **Language** selection

### 🎮 External Player Integration
- **mpv** (recommended) - Hardware acceleration, minimal UI
- **VLC** - Maximum codec support
- **Celluloid** - GTK frontend for mpv
- **Custom commands** - e.g., `mpv --vo=gpu-next`
- Automatic fallback if preferred player fails

### 💾 Smart Caching
- File-based HTML cache (`~/.config/redecanais_cli/cache/`)
- Configurable TTL (default 5 minutes)
- Automatic cache invalidation
- Manual cache clear option

### 🔧 Technical Architecture

#### Parsing Engine (BeautifulSoup + lxml)
- Robust HTML parsing with multiple selector fallbacks
- Handles dynamic page structures
- Deduplication by video ID
- Quality detection from titles
- Series vs Movie detection

#### Session Management
- `requests.Session` with cookie persistence
- Automatic session verification
- Secure cookie storage (JSON)
- Login form handling with CSRF tokens

#### Data Models (dataclasses)
```python
VideoItem: id, title, url, thumbnail, category, duration, views, date, quality, is_new, is_series
TVChannel: id, name, number, logo_url, category, is_live, stream_url
Category: name, url, count
```

## Usage Instructions

### Installation
```bash
# Clone/download files
cd redecanais-cli

# Run installer (creates venv, installs deps, creates launcher)
chmod +x install.sh
./install.sh

# Or manual:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Running
```bash
# Using launcher
./run_redecanais.sh

# Or directly
source venv/bin/activate
python3 redecanais_cli.py
```

### Requirements
- Python 3.8+
- **Video player**: mpv (recommended), vlc, or celluloid
  - Ubuntu/Debian: `sudo apt install mpv`
  - Fedora: `sudo dnf install mpv`
  - Arch: `sudo pacman -S mpv`

## Navigation Keys

| Key | Action |
|-----|--------|
| `1-9` | Select menu option |
| `N` | Next page |
| `P` | Previous page |
| `B` | Search |
| `V` / `Enter` | Back/Confirm |
| `Ctrl+C` | Quit |

## Known Limitations

1. **Search page** - Results loaded via JavaScript/AJAX, not in static HTML
   - Workaround: Use category browsing instead
2. **Geo-blocking** - Some content may be region-locked
3. **Login required** - Some premium content needs account
4. **No subtitles** - Player handles external subtitles if available

## Project Structure
```
redecanais-cli/
├── redecanais_cli.py      # Main application
├── requirements.txt       # Dependencies
├── install.sh            # Installer
├── run_redecanais.sh     # Launcher
├── README.md             # Documentation
├── LICENSE               # MIT License
├── PROJECT_SUMMARY.md    # This file
├── test_cli.py           # Unit tests
├── demo.py               # Demo script
├── debug_parser.py       # Parser debug
├── debug_search.py       # Search debug
└── venv/                 # Virtual environment (created by install.sh)
```

## Configuration Files
```
~/.config/redecanais_cli/
├── config.json           # User settings
├── session.json          # Login session (cookies)
└── cache/                # HTML cache files
    ├── *.cache           # Cached pages
```

## Future Enhancements (TODO)
- [ ] JavaScript rendering for search (Playwright/Selenium)
- [ ] Subtitle download/selection
- [ ] Episode selector for series
- [ ] Channel EPG (program guide)
- [ ] Download option (yt-dlp integration)
- [ ] TUI mode with textual/textualize
- [ ] Plugin system for other sites
- [ ] Dark/light theme toggle
- [ ] Keyboard shortcuts customization

## License
MIT License - Free for personal and commercial use.

## Disclaimer
This tool is for educational purposes. It does not host content; only provides a terminal interface to access publicly available web pages. Users must comply with local laws and terms of service.