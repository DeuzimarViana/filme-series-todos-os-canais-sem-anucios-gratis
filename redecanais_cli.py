#!/usr/bin/env python3
"""
RedeCanais CLI - Advanced Interactive Terminal Client
Features:
- Custom ASCII banner
- Interactive menu system
- Movie/Series listing with pagination
- TV Channels listing with categories
- Video player integration (mpv/vlc)
- Login system
- Search functionality
- Favorites/Watchlist
- Episode selector for series
- Download support (yt-dlp)
- Theme support
"""

import os
import sys
import re
import json
import time
import getpass
import platform
import subprocess
import threading
import shutil
from datetime import datetime
from urllib.parse import urljoin, quote_plus, urlparse
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass, asdict, field
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.prompt import Prompt, Confirm, IntPrompt
from rich.text import Text
from rich.align import Align
from rich.columns import Columns
from rich.layout import Layout
from rich.live import Live
from rich.tree import Tree
from rich import box
from rich.style import Style
from rich.theme import Theme

# Configuration
BASE_URL = "https://redecanaisby.icu"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# Platform detection (Linux, macOS, Windows 10/11, Termux, iSH)
SYSTEM = platform.system()
IS_WINDOWS = SYSTEM == "Windows"
IS_MACOS = SYSTEM == "Darwin"
IS_LINUX = SYSTEM == "Linux"
IS_TERMUX = "TERMUX_VERSION" in os.environ or "com.termux" in os.environ.get("PREFIX", "")
IS_ISH = "ISH_ENV" in os.environ or os.path.exists("/etc/alpine-release") and "ISH" in os.environ.get("SHELL", "")
IS_MOBILE = IS_TERMUX or IS_ISH


def _default_config_dir() -> Path:
    """Config dir per OS: %APPDATA% on Windows, ~/.config elsewhere, special for mobile"""
    if IS_WINDOWS:
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "redecanais_cli"
        return Path.home() / "AppData" / "Roaming" / "redecanais_cli"
    if IS_TERMUX:
        # Termux: use $PREFIX/../home or $HOME
        termux_home = os.environ.get("HOME", "/data/data/com.termux/files/home")
        return Path(termux_home) / ".config" / "redecanais_cli"
    if IS_ISH:
        # iSH: use $HOME/.config
        return Path.home() / ".config" / "redecanais_cli"
    return Path.home() / ".config" / "redecanais_cli"


def _default_download_dir() -> Path:
    """Download dir per OS"""
    if IS_MACOS:
        return Path.home() / "Movies" / "RedeCanais"
    if IS_TERMUX:
        return Path.home() / "storage" / "downloads" / "RedeCanais"
    if IS_ISH:
        return Path.home() / "Downloads" / "RedeCanais"
    return Path.home() / "Videos" / "RedeCanais"


CONFIG_DIR = _default_config_dir()
CONFIG_FILE = CONFIG_DIR / "config.json"
CACHE_DIR = CONFIG_DIR / "cache"
SESSION_FILE = CONFIG_DIR / "session.json"
DOWNLOAD_DIR = _default_download_dir()


def _detect_players() -> List[str]:
    """Detect installed players + browser fallback (works on any OS)"""
    # Em ambientes mobile (Termux, iSH), forca navegador pois players nativos nao funcionam bem
    if IS_MOBILE:
        return ["navegador"]
    
    players = [p for p in ["mpv", "vlc", "celluloid"] if shutil.which(p)]
    players.append("navegador")  # open with the OS default browser/player
    return players


def setup_root_session_env() -> bool:
    """Corrige o ambiente gráfico quando executando como root.

    Quando o app roda como root, XDG_RUNTIME_DIR, PULSE_SERVER,
    DBUS_SESSION_BUS_ADDRESS e XAUTHORITY apontam para a sessão do root,
    que não possui display nem servidor de audio. Esta funcao localiza a
    sessao grafica real do usuario logado e reaproveita os recursos dela.

    Retorna True se algum ajuste foi aplicado.
    """
    if not IS_LINUX:
        return False
    try:
        if os.geteuid() != 0:
            return False
    except AttributeError:
        return False

    changed = False

    # 1. Descobre o usuario dono da sessao grafica
    real_user = os.environ.get("SUDO_USER") or os.environ.get("PKEXEC_UID")
    if not real_user:
        try:
            real_user = subprocess.run(
                ["logname"], capture_output=True, text=True, timeout=3
            ).stdout.strip()
        except Exception:
            real_user = ""
    if not real_user:
        # Procura o usuario com sessao X ativa
        try:
            out = subprocess.run(["who"], capture_output=True, text=True, timeout=3).stdout
            for line in out.splitlines():
                if ":0" in line or ":1" in line or "tty7" in line:
                    real_user = line.split()[0]
                    break
        except Exception:
            pass
    if not real_user:
        return False

    try:
        uid = int(subprocess.run(
            ["id", "-u", real_user], capture_output=True, text=True, timeout=3
        ).stdout.strip())
    except Exception:
        return False

    runtime_dir = f"/run/user/{uid}"

    # 2. XDG_RUNTIME_DIR
    if os.environ.get("XDG_RUNTIME_DIR") != runtime_dir and os.path.isdir(runtime_dir):
        os.environ["XDG_RUNTIME_DIR"] = runtime_dir
        changed = True

    # 3. PULSE_SERVER (PipeWire/PulseAudio)
    pulse_sock = os.path.join(runtime_dir, "pulse", "native")
    if os.path.exists(pulse_sock):
        os.environ.setdefault("PULSE_SERVER", f"unix:{pulse_sock}")
        os.environ["PULSE_SERVER"] = f"unix:{pulse_sock}"
        changed = True

    # 4. DBUS_SESSION_BUS_ADDRESS
    dbus_sock = os.path.join(runtime_dir, "bus")
    if os.path.exists(dbus_sock):
        os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={dbus_sock}"
        changed = True

    # 5. XAUTHORITY
    if not os.environ.get("XAUTHORITY"):
        home = Path(f"/home/{real_user}")
        for xa in (home / ".Xauthority", Path(runtime_dir) / "gdm" / "Xauthority"):
            if xa.exists():
                os.environ["XAUTHORITY"] = str(xa)
                changed = True
                break

    # 6. DISPLAY
    if not os.environ.get("DISPLAY"):
        os.environ["DISPLAY"] = ":0"
        changed = True

    # 7. Libera acesso do root ao X server
    if shutil.which("xhost"):
        try:
            subprocess.run(["xhost", "+SI:localuser:root"], capture_output=True, timeout=5)
        except Exception:
            pass

    return changed


# Player preferences
PLAYERS = _detect_players() + ["mpv --vo=gpu-next", "vlc --fullscreen"]


def run_subprocess(cmd: List[str], **kwargs) -> subprocess.CompletedProcess:
    """Run subprocess hiding the extra console window on Windows"""
    if IS_WINDOWS:
        kwargs.setdefault("creationflags", getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return subprocess.run(cmd, **kwargs)

# Custom theme
CUSTOM_THEME = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "red bold",
    "success": "green bold",
    "title": "bold cyan",
    "subtitle": "bold yellow",
    "menu.number": "bold white",
    "menu.item": "white",
    "menu.hotkey": "bold yellow",
    "video.title": "bold white",
    "video.quality": "green",
    "video.series": "yellow",
    "video.movie": "cyan",
    "video.new": "bold green",
    "channel.name": "white",
    "channel.number": "yellow",
    "channel.category": "green",
    "progress.bar": "cyan",
    "progress.percent": "bold cyan",
})

# Rich console
console = Console(theme=CUSTOM_THEME)


@dataclass
class VideoItem:
    """Represents a movie/series/video item"""
    id: str
    title: str
    url: str
    thumbnail: str
    category: str = ""
    duration: str = ""
    views: str = ""
    date: str = ""
    quality: str = ""
    is_new: bool = False
    is_series: bool = False
    episode_count: int = 0
    episodes: List[Dict] = field(default_factory=list)  # For series: list of episodes
    description: str = ""
    rating: str = ""
    year: str = ""
    cast: str = ""
    genre: str = ""
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data):
        # Handle backward compatibility
        if 'episodes' not in data:
            data['episodes'] = []
        return cls(**data)


@dataclass
class TVChannel:
    """Represents a TV channel"""
    id: str
    name: str
    number: str
    logo_url: str
    category: str
    is_live: bool = True
    stream_url: str = ""
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)


@dataclass
class Category:
    """Represents a content category"""
    name: str
    url: str
    count: int = 0


class SessionManager:
    """Manages user session and authentication"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.logged_in = False
        self.username = ""
        self.user_id = ""
        self.load_session()
    
    def load_session(self):
        """Load saved session from file"""
        if SESSION_FILE.exists():
            try:
                with open(SESSION_FILE, 'r') as f:
                    data = json.load(f)
                    self.session.cookies.update(data.get('cookies', {}))
                    self.logged_in = data.get('logged_in', False)
                    self.username = data.get('username', '')
                    self.user_id = data.get('user_id', '')
                    # Verify session is still valid
                    if self.logged_in and self.verify_session():
                        console.print(f"[success]✓ Sessão restaurada para {self.username}[/success]")
                    else:
                        self.logged_in = False
                        self.username = ""
                        self.user_id = ""
            except Exception as e:
                console.print(f"[warning]Aviso: Não foi possível carregar sessão: {e}[/warning]")
    
    def save_session(self):
        """Save current session to file"""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            'cookies': requests.utils.dict_from_cookiejar(self.session.cookies),
            'logged_in': self.logged_in,
            'username': self.username,
            'user_id': self.user_id,
            'saved_at': datetime.now().isoformat()
        }
        with open(SESSION_FILE, 'w') as f:
            json.dump(data, f)
    
    def verify_session(self) -> bool:
        """Verify if current session is valid"""
        try:
            resp = self.session.get(BASE_URL, timeout=10)
            return "_LOGGEDIN_ =  true" in resp.text or "logout" in resp.text.lower()
        except:
            return False
    
    def login(self, username: str, password: str) -> bool:
        """Perform login"""
        try:
            # First get the login page to get any CSRF tokens
            login_page = self.session.get(f"{BASE_URL}/login.html", timeout=10)
            soup = BeautifulSoup(login_page.text, 'html.parser')
            
            # Find login form
            form = soup.find('form', {'id': 'login-form'}) or soup.find('form', action='/login.php')
            if not form:
                form = soup.find('form', method='post')
            
            payload = {
                'username': username,
                'pass': password,
                'Login': 'Login'
            }
            
            # Add any hidden fields
            for hidden in form.find_all('input', type='hidden'):
                payload[hidden.get('name', '')] = hidden.get('value', '')
            
            resp = self.session.post(f"{BASE_URL}/login.php", data=payload, timeout=15)
            
            # Check if login succeeded
            if "logout" in resp.text.lower() or "_LOGGEDIN_ =  true" in resp.text:
                self.logged_in = True
                self.username = username
                # Try to get user ID
                self.extract_user_info(resp.text)
                self.save_session()
                return True
            return False
        except Exception as e:
            console.print(f"[error]Erro no login: {e}[/error]")
            return False
    
    def extract_user_info(self, html: str):
        """Extract user ID and info from HTML"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            # Look for user profile link or ID
            user_link = soup.find('a', href=re.compile(r'/user/'))
            if user_link:
                href = user_link.get('href', '')
                match = re.search(r'/user/([^/]+)/', href)
                if match:
                    self.user_id = match.group(1)
        except:
            pass
    
    def logout(self):
        """Logout and clear session"""
        try:
            self.session.get(f"{BASE_URL}/logout.php", timeout=10)
        except:
            pass
        self.session.cookies.clear()
        self.logged_in = False
        self.username = ""
        self.user_id = ""
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()
    
    def is_premium(self) -> bool:
        """Check if user has premium access"""
        # This would need to be implemented based on site's premium indicators
        return False


class CacheManager:
    """Simple file-based cache for HTML responses"""
    
    def __init__(self, ttl: int = 300):  # 5 minutes default TTL
        self.ttl = ttl
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_path(self, url: str) -> Path:
        safe_name = re.sub(r'[^\w\-_.]', '_', url)
        return CACHE_DIR / f"{safe_name[:200]}.cache"
    
    def get(self, url: str) -> Optional[str]:
        path = self._get_cache_path(url)
        if path.exists():
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                    if time.time() - data['timestamp'] < self.ttl:
                        return data['content']
            except:
                pass
        return None
    
    def set(self, url: str, content: str):
        path = self._get_cache_path(url)
        try:
            data = {'timestamp': time.time(), 'content': content}
            with open(path, 'w') as f:
                json.dump(data, f)
        except:
            pass
    
    def clear(self):
        for f in CACHE_DIR.glob("*.cache"):
            try:
                f.unlink()
            except:
                pass


class RedeCanaisParser:
    """Parses HTML content from RedeCanais"""
    
    @staticmethod
    def parse_video_list(html: str, base_url: str = BASE_URL) -> List[VideoItem]:
        """Parse video listings from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        videos = []
        
        # Primary selector for the main video grid
        containers = soup.select('ul.pm-ul-browse-videos li')
        
        # If not found, try carousel
        if not containers:
            containers = soup.select('ul.pm-ul-carousel-videos li')
        
        # If still not found, try generic thumbnail containers
        if not containers:
            containers = soup.select('div.thumbnail')
        
        # Deduplicate by ID
        seen_ids = set()
        
        for container in containers:
            try:
                # Find the main video link (not the watch later link)
                links = container.find_all('a', href=True)
                video_link = None
                for link in links:
                    href = link.get('href', '')
                    # Skip modal links and user links
                    if href.startswith('#') or '/user/' in href or 'javascript:' in href:
                        continue
                    if '.html' in href and '_' in href:
                        video_link = link
                        break
                
                if not video_link:
                    continue
                
                href = video_link.get('href', '')
                if not href or href.startswith('#'):
                    continue
                
                # Extract video ID from URL
                vid_match = re.search(r'_([a-f0-9]{8,})\.html', href)
                video_id = vid_match.group(1) if vid_match else href.split('/')[-1].replace('.html', '')
                
                # Deduplicate
                if video_id in seen_ids:
                    continue
                seen_ids.add(video_id)
                
                # Get title - prefer the h3 in caption
                title = ""
                h3 = container.find('h3')
                if h3:
                    a_in_h3 = h3.find('a')
                    if a_in_h3:
                        title = a_in_h3.get('title', '') or a_in_h3.text.strip()
                if not title:
                    title = video_link.get('title', '') or video_link.text.strip()
                title = re.sub(r'\s+', ' ', title).strip()
                
                if not title or len(title) < 3:
                    continue
                
                # Get thumbnail
                img = container.find('img')
                thumbnail = ""
                if img:
                    thumbnail = img.get('data-src') or img.get('src') or img.get('data-original', '')
                
                # Get metadata
                meta = container.find('div', class_='pm-video-meta')
                views = ""
                date = ""
                if meta:
                    views_elem = meta.find('span', class_='pm-video-views')
                    if views_elem:
                        views = views_elem.text.strip()
                    date_elem = meta.find('time') or meta.find('span', class_='pm-video-since')
                    if date_elem:
                        date = date_elem.get('datetime', '') or date_elem.text.strip()
                
                # Check if new
                is_new = bool(container.find('span', class_='label-new'))
                
                # Determine quality from title
                quality = ""
                for q in ['4K', '2160p', '1080p', '720p', '480p', '360p']:
                    if q.lower() in title.lower():
                        quality = q
                        break
                
                # Check if series
                is_series = 'episodios' in href.lower() or 'serie' in href.lower() or 'season' in href.lower() or 'lista-de-episodios' in href.lower()
                
                videos.append(VideoItem(
                    id=video_id,
                    title=title,
                    url=urljoin(base_url, href),
                    thumbnail=thumbnail,
                    views=views,
                    date=date,
                    quality=quality,
                    is_new=is_new,
                    is_series=is_series
                ))
            except Exception as e:
                continue
        
        return videos

    @staticmethod
    def parse_search_results(html: str, base_url: str = BASE_URL) -> List[VideoItem]:
        """Parse search.php results.

        The search page uses a different layout than browse pages:
        <div class="listagem"><div><span>Title</span> - <a href="/x_abc12345.html?audio=dub">Acessar</a></div>...
        """
        soup = BeautifulSoup(html, 'html.parser')
        videos = []
        seen_ids = set()

        container = soup.select_one('div.listagem')
        items = container.find_all('div') if container else []

        # Fallback: any link matching the video URL pattern inside the page body
        if not items:
            items = soup.select('a[href]')

        for item in items:
            try:
                if item.name == 'a':
                    link, span = item, None
                else:
                    link = item.find('a', href=True)
                    span = item.find('span')
                if not link:
                    continue
                href = link.get('href', '')
                if '.html' not in href or href.startswith('#'):
                    continue

                vid_match = re.search(r'_([a-f0-9]{8,})\.html', href)
                video_id = vid_match.group(1) if vid_match else href.split('/')[-1].split('?')[0].replace('.html', '')
                if video_id in seen_ids:
                    continue
                seen_ids.add(video_id)

                title = ''
                if span:
                    title = span.get_text(strip=True)
                if not title:
                    title = link.get('title', '') or link.get_text(strip=True)
                title = re.sub(r'\s+', ' ', title).strip()
                if not title or len(title) < 3:
                    continue

                quality = ''
                for q in ['4K', '2160p', '1080p', '720p', '480p', '360p']:
                    if q.lower() in title.lower():
                        quality = q
                        break

                is_series = 'lista-de-episodios' in href.lower() or 'serie' in href.lower()

                # Strip query string (?audio=dub) - the app resolves audio itself
                clean_href = href.split('?')[0]

                videos.append(VideoItem(
                    id=video_id,
                    title=title,
                    url=urljoin(base_url, clean_href),
                    thumbnail='',
                    quality=quality,
                    is_series=is_series,
                ))
            except Exception:
                continue

        return videos

    @staticmethod
    def parse_categories(html: str) -> List[Category]:
        """Parse categories from sidebar/menu"""
        soup = BeautifulSoup(html, 'html.parser')
        categories = []
        
        # From nav menu
        for link in soup.select('.navslide-wrap a[href*="/browse-"]'):
            name = link.text.strip()
            href = link.get('href', '')
            if name and href:
                categories.append(Category(name=name, url=urljoin(BASE_URL, href)))
        
        # From filter buttons on channels page
        for btn in soup.select('#filters button[data-category]'):
            name = btn.text.strip()
            if name and name != "Todos":
                categories.append(Category(name=name, url=f"{BASE_URL}/canais-de-tv/?cat={quote_plus(name)}"))
        
        return categories
    
    @staticmethod
    def parse_tv_channels(html: str) -> List[TVChannel]:
        """Parse TV channels from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        channels = []

        # Extract real player URLs from inline JS: window.tvChannels = [{id, name, url, ...}]
        channel_urls: Dict[str, str] = {}
        m = re.search(r'window\.tvChannels\s*=\s*(\[.*?\])\s*;', html, re.S)
        if m:
            try:
                for ch in json.loads(m.group(1)):
                    if isinstance(ch, dict) and ch.get('id') and ch.get('url'):
                        channel_urls[str(ch['id'])] = str(ch['url'])
            except Exception:
                pass

        seen = set()

        # Parse channel cards (grid view)
        for card in soup.select('.channel-card'):
            try:
                channel_id = card.get('data-id', '')
                if not channel_id or channel_id in seen:
                    continue
                seen.add(channel_id)
                name = card.get('data-name', '').strip().title()
                category = card.get('data-categories', '')

                img = card.find('img')
                logo = img.get('src', '') if img else ''

                channels.append(TVChannel(
                    id=channel_id,
                    name=name,
                    number="",
                    logo_url=logo,
                    category=category,
                    stream_url=channel_urls.get(channel_id, '')
                ))
            except:
                continue

        # Parse channel rows (list view)
        for row in soup.select('.channel-row'):
            try:
                channel_id = row.get('data-id', '')
                if not channel_id or channel_id in seen:
                    continue
                seen.add(channel_id)
                name = row.get('data-name', '').strip().title()
                number_el = row.select_one('.channel-number')
                number = number_el.text.strip() if number_el else ""

                img = row.find('img')
                logo = img.get('src', '') if img else ""

                # Try to find category from data attribute or parent
                category = row.get('data-categories', '') or row.get('data-category', '')

                channels.append(TVChannel(
                    id=channel_id,
                    name=name,
                    number=number,
                    logo_url=logo,
                    category=category,
                    stream_url=channel_urls.get(channel_id, '')
                ))
            except:
                continue

        return channels
    
    @staticmethod
    def parse_series_episodes(html: str, base_url: str = BASE_URL) -> List[Dict]:
        """Extrai temporadas e episodios da pagina 'lista-de-episodios'.

        Estrutura da pagina:
            <div class="pm-category-description"><p>
              ... <span style="font-size:x-large..."><strong>1ª Temporada</strong></span>
              <strong>Episódio 01 - </strong>Titulo do episodio -
                 <a href="...episodio-01....html?audio=dub">Assistir</a><br>
              ...
            </p></div>

        Retorna lista de temporadas:
            [{'season': '1ª Temporada', 'number': 1,
              'episodes': [{'number': 1, 'title': '...', 'url': '...'}, ...]}, ...]
        """
        if not html:
            return []

        soup = BeautifulSoup(html, 'html.parser')
        desc = soup.find('div', class_='pm-category-description')
        if not desc:
            return []

        seasons: List[Dict] = []
        current: Optional[Dict] = None
        ep_number = 0
        title_buffer = ""

        def ensure_season() -> Dict:
            nonlocal current
            if current is None:
                current = {'season': '1ª Temporada', 'number': 1, 'episodes': []}
                seasons.append(current)
            return current

        # Percorre os nós do container em ordem textual.
        for node in desc.descendants:
            # Cabecalho de temporada
            if getattr(node, 'name', None) == 'span':
                style = (node.get('style') or '').replace(' ', '')
                if 'font-size:x-large' in style:
                    label = node.get_text(strip=True)
                    if re.search(r'temporada|season', label, re.I):
                        current = {
                            'season': label,
                            'number': RedeCanaisParser._extract_season_number(label),
                            'episodes': [],
                        }
                        seasons.append(current)
                        title_buffer = ""
                        continue

            # Marcador do episodio: <strong>Episódio 01 - </strong>
            if getattr(node, 'name', None) == 'strong':
                strong_text = node.get_text(strip=True)
                if re.match(r'^Epis[oó]dio\s*\d+', strong_text, re.I):
                    num_match = re.search(r'Epis[oó]dio\s*(\d+)', strong_text, re.I)
                    ep_number = int(num_match.group(1)) if num_match else ep_number + 1
                    title_buffer = ""
                continue

            # Link do episodio
            if getattr(node, 'name', None) == 'a':
                href = node.get('href') or ''
                if not re.search(r'episodio|epis[oó]dio', href, re.I):
                    continue
                season = ensure_season()
                num_match = re.search(r'episodio[-_]?(\d+)', href, re.I)
                number = int(num_match.group(1)) if num_match else ep_number
                title = re.sub(r'\s+', ' ', title_buffer).strip(' -·,')
                season['episodes'].append({
                    'number': number,
                    'title': title or f'Episódio {number}',
                    'url': urljoin(base_url, href),
                })
                title_buffer = ""
                continue

            # Texto solto entre o marcador e o link = titulo do episodio
            if isinstance(node, str):
                parent_name = getattr(getattr(node, 'parent', None), 'name', None)
                if parent_name in ('strong', 'a', 'span'):
                    continue
                if re.match(r'^\s*Assistir\s*$', node):
                    continue
                title_buffer += node

        return [s for s in seasons if s['episodes']]

    @staticmethod
    def _extract_season_number(label: str) -> int:
        """Extrai o numero da temporada de um rotulo (ex: '2ª Temporada' -> 2)."""
        m = re.search(r'(\d+)', label)
        return int(m.group(1)) if m else 1

    @staticmethod
    def get_video_stream_url(html: str) -> Optional[str]:
        """Extract the actual video stream URL from player page"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for iframe with player
        iframe = soup.find('iframe', {'name': 'Player'}) or soup.find('iframe', src=re.compile(r'player'))
        if iframe and iframe.get('src'):
            return urljoin(BASE_URL, iframe['src'])
        
        # Look for video sources
        video = soup.find('video')
        if video:
            source = video.find('source')
            if source and source.get('src'):
                return urljoin(BASE_URL, source['src'])
            if video.get('src'):
                return urljoin(BASE_URL, video['src'])
        
        # Check for embedded player data
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string:
                # Look for m3u8 or mp4 URLs
                urls = re.findall(r'["\'](https?://[^"\']+\.(?:m3u8|mp4|mkv|avi|mov)[^"\']*)["\']', script.string)
                if urls:
                    return urls[0]
        
        return None
    
    @staticmethod
    def get_embed_url(video_id: str) -> str:
        """Get embed URL for a video"""
        return f"{BASE_URL}/embed.php?vid={video_id}"


class ConfigManager:
    """Manages user configuration"""
    
    DEFAULT_CONFIG = {
        'player': 'mpv',
        'quality_preference': '1080p',
        'auto_play': False,
        'show_thumbnails': True,
        'items_per_page': 20,
        'cache_ttl': 300,
        'language': 'pt-BR',
        'theme': 'default',
        'favorites': [],
        'watch_history': [],
        'download_path': str(DOWNLOAD_DIR),
        'download_quality': 'best',
        'subtitle_lang': 'pt-BR',
        'auto_skip_intro': False,
        'continue_watching': True,
        'audio_output': 'auto',  # auto, alsa, pulse, jack, null, etc.
        'audio_device': '',      # dispositivo específico (ex: alsa/USB, alsa/HDMI)
        'video_output': 'auto',  # auto, x11, gpu, gpu-next, wayland
    }
    
    def __init__(self):
        self.config = self.DEFAULT_CONFIG.copy()
        self.load()
        self.ensure_download_dir()
    
    def ensure_download_dir(self):
        Path(self.config.get('download_path', DOWNLOAD_DIR)).mkdir(parents=True, exist_ok=True)
    
    def load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    self.config.update(json.load(f))
            except:
                pass
        self.migrate()
        self.ensure_download_dir()

    def migrate(self):
        """Migracoes de schema da configuracao.

        v2: O modo de audio auto-detectado era gravado como 'alsa' fixo, o que
            impedia o PipeWire/PulseAudio de ser usado e mandava o som para o
            dispositivo ALSA errado (ex: HDMI em vez do USB que e o sink padrao).
            Agora o modo fica 'auto' e o PipeWire e preferido.
        """
        version = self.config.get('config_version', 0)
        if version >= 2:
            return

        if self.config.get('audio_output') == 'alsa':
            self.config['audio_output'] = 'auto'
        self.config['config_version'] = 2
        self.save()

    def save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get(self, key: str, default=None):
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any):
        self.config[key] = value
        if key == 'download_path':
            Path(value).mkdir(parents=True, exist_ok=True)
        self.save()
    
    def reset_to_defaults(self):
        self.config = self.DEFAULT_CONFIG.copy()
        self.save()


class Banner:
    """Custom ASCII banner for the application"""
    
    BANNER = r"""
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
"""
    
    @staticmethod
    def show():
        console.print(Banner.BANNER, style="bold cyan")
        console.print(Align.center("[dim]Terminal Client v2.0 | Powered by Python & Rich[/dim]"))
        console.print()


class InteractiveMenu:
    """Interactive menu system"""
    
    def __init__(self, app):
        self.app = app
        self.current_page = 1
        self.current_category = ""
        self.search_query = ""
    
    def show_main_menu(self) -> str:
        """Show main menu and return selected action"""
        options = [
            ("🎬  Filmes & Séries", "movies"),
            ("📺  Canais de TV Ao Vivo", "channels"),
            ("🔍  Buscar Conteúdo", "search"),
            ("⭐  Favoritos", "favorites"),
            ("📜  Histórico", "history"),
            ("📂  Categorias", "categories"),
            ("👤  Conta / Login", "account"),
            ("⚙️  Configurações", "settings"),
            ("🧹  Limpar Cache", "clear_cache"),
            ("🚪  Sair", "exit")
        ]
        
        console.print(Panel.fit(
            "[bold cyan]MENU PRINCIPAL[/bold cyan]",
            border_style="cyan"
        ))
        
        for i, (label, _) in enumerate(options, 1):
            console.print(f"  [bold]{i}.[/bold] {label}")
        
        console.print()
        choice = Prompt.ask(
            "Selecione uma opção",
            choices=[str(i) for i in range(1, len(options)+1)],
            default="1"
        )
        return options[int(choice)-1][1]
    
    def show_movies_menu(self) -> str:
        """Show movies/series submenu"""
        options = [
            ("🆕  Novos Lançamentos", "new"),
            ("🔥  Mais Populares", "popular"),
            ("🎭  Filmes", "movies"),
            ("📺  Séries", "series"),
            ("🎯  Por Categoria", "category"),
            ("🔍  Buscar Filme/Série", "search"),
            ("🔙  Voltar", "back")
        ]
        
        console.print(Panel.fit("[bold cyan]FILMES & SÉRIES[/bold cyan]", border_style="cyan"))
        for i, (label, _) in enumerate(options, 1):
            console.print(f"  [bold]{i}.[/bold] {label}")
        
        choice = Prompt.ask("Opção", choices=[str(i) for i in range(1, len(options)+1)], default="1")
        return options[int(choice)-1][1]
    
    def show_channels_menu(self) -> str:
        """Show TV channels submenu"""
        options = [
            ("📋  Todos os Canais", "all"),
            ("📂  Por Categoria", "category"),
            ("🔍  Buscar Canal", "search"),
            ("⭐  Favoritos", "favorites"),
            ("🔙  Voltar", "back")
        ]
        
        console.print(Panel.fit("[bold cyan]CANAIS DE TV[/bold cyan]", border_style="cyan"))
        for i, (label, _) in enumerate(options, 1):
            console.print(f"  [bold]{i}.[/bold] {label}")
        
        choice = Prompt.ask("Opção", choices=[str(i) for i in range(1, len(options)+1)], default="1")
        return options[int(choice)-1][1]
    
    def show_category_selector(self, categories: List[Category], title: str = "CATEGORIAS") -> Optional[str]:
        """Show category selection menu"""
        if not categories:
            console.print("[yellow]Nenhuma categoria disponível[/yellow]")
            return None
        
        console.print(Panel.fit(f"[bold cyan]{title}[/bold cyan]", border_style="cyan"))
        
        # Show in columns
        cols = []
        for i, cat in enumerate(categories, 1):
            cols.append(f"[bold]{i:2}.[/bold] {cat.name}")
        
        console.print(Columns(cols, equal=True, expand=True))
        console.print()
        console.print(f"  [bold]{len(categories)+1}.[/bold] 🔙 Voltar")
        
        max_choice = len(categories) + 1
        choice = Prompt.ask("Selecione", choices=[str(i) for i in range(1, max_choice+1)], default=str(max_choice))
        
        if int(choice) == max_choice:
            return None
        return categories[int(choice)-1].url
    
    def show_season_episode_selector(self, video: VideoItem) -> Optional[Dict]:
        """Exibe as temporadas de uma serie e deixa o usuario escolher um episodio.

        Retorna o dict do episodio escolhido ({'number','title','url'}) ou None.
        """
        seasons = video.episodes or []
        if not seasons:
            return None

        console.print(Panel.fit(f"[bold cyan]{video.title}[/bold cyan]", border_style="cyan"))

        # Se houver apenas uma temporada, vai direto para os episodios.
        if len(seasons) == 1:
            return self._show_episode_list(seasons[0], video)

        # Escolha da temporada
        console.print("[bold]TEMPORADAS[/bold]\n")
        for i, season in enumerate(seasons, 1):
            console.print(f"  [bold]{i}.[/bold] {season.get('season', 'Temporada')} "
                          f"[dim]({len(season.get('episodes', []))} episódios)[/dim]")
        console.print(f"  [bold]{len(seasons)+1}.[/bold] 🔙 Voltar")

        max_choice = len(seasons) + 1
        choice = Prompt.ask("Temporada", choices=[str(i) for i in range(1, max_choice + 1)],
                            default=str(max_choice))
        if int(choice) == max_choice:
            return None
        return self._show_episode_list(seasons[int(choice) - 1], video)

    def _show_episode_list(self, season: Dict, video: VideoItem) -> Optional[Dict]:
        """Exibe a lista de episodios de uma temporada."""
        episodes = season.get('episodes', [])
        if not episodes:
            console.print("[yellow]Nenhum episódio encontrado nesta temporada[/yellow]")
            return None

        label = season.get('season', 'Temporada')

        per_page = self.app.config.get('items_per_page', 20) if hasattr(self, 'app') else 20
        page = 1
        total_pages = max(1, (len(episodes) + per_page - 1) // per_page)

        while True:
            start = (page - 1) * per_page
            end = min(start + per_page, len(episodes))
            console.print(Panel.fit(
                f"[bold cyan]{label} — {len(episodes)} episódios "
                f"(página {page}/{total_pages})[/bold cyan]",
                border_style="cyan"))
            table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
            table.add_column("Ep", style="dim", width=5)
            table.add_column("Título", style="white", min_width=35)
            table.add_column("Audio", style="green", width=10)
            for i in range(start, end):
                ep = episodes[i]
                audio = 'dub'
                m = re.search(r'audio=(\w+)', ep.get('url', ''))
                if m:
                    audio = {'dub': 'Dublado', 'leg': 'Legendado'}.get(m.group(1), m.group(1))
                table.add_row(str(i + 1), ep.get('title', f"Episódio {ep.get('number', i+1)}")[:60], audio)
            console.print(table)
            console.print()
            console.print("  [bold]N[/bold] Próxima  [bold]P[/bold] Anterior  [bold]V[/bold] Voltar")

            choice = Prompt.ask("Episódio (número) ou comando", default="v").strip().lower()
            if choice in ('n', 'p', 'v', 'b'):
                if choice == 'n' and page < total_pages:
                    page += 1
                    continue
                if choice == 'p' and page > 1:
                    page -= 1
                    continue
                return None
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(episodes):
                    return episodes[idx]
                console.print("[red]Opção inválida[/red]")
                continue

    def show_video_list(self, videos: List[VideoItem], title: str = "RESULTADOS") -> Optional[VideoItem]:
        """Display video list and let user select one"""
        if not videos:
            console.print("[yellow]Nenhum resultado encontrado[/yellow]")
            return None
        
        while True:
            console.print(Panel.fit(f"[bold cyan]{title} ({len(videos)} itens)[/bold cyan]", border_style="cyan"))
            
            table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
            table.add_column("#", style="dim", width=4)
            table.add_column("Título", style="white", min_width=40)
            table.add_column("Qualidade", style="green", width=10)
            table.add_column("Tipo", style="yellow", width=8)
            table.add_column("Info", style="dim", width=25)
            
            for i, video in enumerate(videos, 1):
                vtype = "📺 Série" if video.is_series else "🎬 Filme"
                if video.is_new:
                    vtype = "🆕 " + vtype
                info_parts = []
                if video.views:
                    info_parts.append(f"👁 {video.views}")
                if video.date:
                    info_parts.append(f"📅 {video.date[:10]}")
                if video.is_series and video.episode_count:
                    info_parts.append(f"📺 {video.episode_count} eps")
                info = " | ".join(info_parts) if info_parts else ""
                
                table.add_row(str(i), video.title[:60], video.quality or "HD", vtype, info)
            
            console.print(table)
            console.print()
            console.print("  [bold]N[/bold] Próxima página  [bold]P[/bold] Página anterior  [bold]B[/bold] Buscar  [bold]V[/bold] Voltar")
            
            choice = Prompt.ask("Selecione um item (número) ou comando", default="v").strip().lower()
            
            if choice in ('v', 'voltar', 'back'):
                return None
            elif choice in ('n', 'next', 'proxima'):
                return "next"
            elif choice in ('p', 'prev', 'anterior'):
                return "prev"
            elif choice in ('b', 'buscar', 'search'):
                return "search"
            
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(videos):
                    return videos[idx]
            except ValueError:
                pass
            
            console.print("[red]Opção inválida[/red]")
    
    def show_channel_list(self, channels: List[TVChannel], title: str = "CANAIS") -> Optional[TVChannel]:
        """Display channel list and let user select one"""
        if not channels:
            console.print("[yellow]Nenhum canal encontrado[/yellow]")
            return None
        
        while True:
            console.print(Panel.fit(f"[bold cyan]{title} ({len(channels)} canais)[/bold cyan]", border_style="cyan"))
            
            table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
            table.add_column("#", style="dim", width=4)
            table.add_column("Nº", style="yellow", width=5)
            table.add_column("Canal", style="white", min_width=30)
            table.add_column("Categoria", style="green", width=20)
            table.add_column("Logo", style="dim", width=8)
            
            for i, ch in enumerate(channels, 1):
                has_logo = "✓" if ch.logo_url else "✗"
                table.add_row(str(i), ch.number or "-", ch.name, ch.category or "Geral", has_logo)
            
            console.print(table)
            console.print()
            console.print("  [bold]N[/bold] Próxima  [bold]P[/bold] Anterior  [bold]B[/bold] Buscar  [bold]V[/bold] Voltar")
            
            choice = Prompt.ask("Selecione", default="v").strip().lower()
            
            if choice in ('v', 'voltar', 'back'):
                return None
            elif choice in ('n', 'next', 'proxima'):
                return "next"
            elif choice in ('p', 'prev', 'anterior'):
                return "prev"
            elif choice in ('b', 'buscar', 'search'):
                return "search"
            
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(channels):
                    return channels[idx]
            except ValueError:
                pass
            
            console.print("[red]Opção inválida[/red]")
    
    def get_search_query(self) -> str:
        """Get search query from user"""
        console.print(Panel.fit("[bold cyan]BUSCAR[/bold cyan]", border_style="cyan"))
        query = Prompt.ask("Digite sua busca").strip()
        return query
    
    def show_player_selection(self) -> str:
        """Let user select video player"""
        console.print(Panel.fit("[bold cyan]SELECIONAR PLAYER[/bold cyan]", border_style="cyan"))
        for i, player in enumerate(PLAYERS, 1):
            console.print(f"  [bold]{i}.[/bold] {player}")
        console.print(f"  [bold]{len(PLAYERS)+1}.[/bold] Outro (digitar comando)")
        
        choice = Prompt.ask("Player", choices=[str(i) for i in range(1, len(PLAYERS)+2)], default="1")
        idx = int(choice) - 1
        if idx < len(PLAYERS):
            return PLAYERS[idx]
        return Prompt.ask("Comando do player personalizado")
    
    def show_account_menu(self) -> str:
        """Show account management menu"""
        if self.app.session_manager.logged_in:
            options = [
                ("👤  Perfil", "profile"),
                ("⭐  Meus Favoritos", "favorites"),
                ("📜  Histórico", "history"),
                ("🚪  Logout", "logout"),
                ("🔙  Voltar", "back")
            ]
        else:
            options = [
                ("🔐  Login", "login"),
                ("📝  Registrar", "register"),
                ("🔙  Voltar", "back")
            ]
        
        console.print(Panel.fit("[bold cyan]CONTA[/bold cyan]", border_style="cyan"))
        if self.app.session_manager.logged_in:
            console.print(f"  [green]Logado como: {self.app.session_manager.username}[/green]")
        else:
            console.print("  [yellow]Não logado[/yellow]")
        console.print()
        
        for i, (label, _) in enumerate(options, 1):
            console.print(f"  [bold]{i}.[/bold] {label}")
        
        choice = Prompt.ask("Opção", choices=[str(i) for i in range(1, len(options)+1)], default="1")
        return options[int(choice)-1][1]
    
    def show_settings_menu(self) -> str:
        """Show settings menu"""
        cfg = self.app.config
        options = [
            (f"🎮  Player: {cfg.get('player')}", "player"),
            (f"📊  Qualidade preferida: {cfg.get('quality_preference')}", "quality"),
            (f"🔢  Itens por página: {cfg.get('items_per_page')}", "per_page"),
            (f"⚡  Auto-play: {'Sim' if cfg.get('auto_play') else 'Não'}", "autoplay"),
            (f"🖼️  Mostrar thumbnails: {'Sim' if cfg.get('show_thumbnails') else 'Não'}", "thumbs"),
            (f"🌐  Idioma: {cfg.get('language')}", "language"),
            (f"🔊  Detectar dispositivo de áudio automaticamente", "audio_detect"),
            (f"🖥️  Saída de vídeo: {cfg.get('video_output', 'auto')}", "video_output"),
            (f"🔙  Voltar", "back")
        ]
        
        console.print(Panel.fit("[bold cyan]CONFIGURAÇÕES[/bold cyan]", border_style="cyan"))
        for i, (label, _) in enumerate(options, 1):
            console.print(f"  [bold]{i}.[/bold] {label}")
        
        choice = Prompt.ask("Opção", choices=[str(i) for i in range(1, len(options)+1)], default="1")
        return options[int(choice)-1][1]


class RedeCanaisApp:
    """Main application class"""
    
    def __init__(self):
        self.session_manager = SessionManager()
        self.cache = CacheManager()
        self.config = ConfigManager()
        self.parser = RedeCanaisParser()
        self.menu = InteractiveMenu(self)
        self.running = True
        
        # Current state
        self.current_videos: List[VideoItem] = []
        self.current_channels: List[TVChannel] = []
        self.current_categories: List[Category] = []
        self.current_page = 1
        self.last_url = ""
    
    def fetch_page(self, url: str, use_cache: bool = True) -> Optional[str]:
        """Fetch a page with caching"""
        # Check cache first
        if use_cache:
            cached = self.cache.get(url)
            if cached:
                return cached
        
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True
            ) as progress:
                task = progress.add_task(f"Carregando {url}...", total=None)
                resp = self.session_manager.session.get(url, timeout=30)
                resp.raise_for_status()
                progress.update(task, completed=True)
            
            html = resp.text
            if use_cache:
                self.cache.set(url, html)
            return html
        except Exception as e:
            console.print(f"[red]Erro ao carregar página: {e}[/red]")
            return None
    
    def fetch_videos(self, url: str, page: int = 1) -> List[VideoItem]:
        """Fetch and parse video list from URL"""
        if page > 1:
            # Handle pagination
            if '?' in url:
                url = f"{url}&page={page}"
            else:
                url = f"{url}?page={page}"
        
        html = self.fetch_page(url)
        if not html:
            return []

        videos = self.parser.parse_video_list(html)
        if not videos:
            # search.php uses a different layout (div.listagem)
            videos = self.parser.parse_search_results(html)
        self.current_categories = self.parser.parse_categories(html)
        return videos
    
    def fetch_channels(self, url: str = None) -> List[TVChannel]:
        """Fetch and parse TV channels"""
        if url is None:
            url = f"{BASE_URL}/canais-de-tv/"
        
        html = self.fetch_page(url)
        if not html:
            return []
        
        channels = self.parser.parse_tv_channels(html)
        return channels

    def load_series_episodes(self, video: VideoItem) -> bool:
        """Carrega as temporadas/episodios de uma serie.

        Retorna True se encontrou episodios.
        """
        if video.episodes:
            return True

        html = self.fetch_page(video.url, use_cache=False)
        if not html:
            return False

        seasons = self.parser.parse_series_episodes(html)
        if not seasons:
            return False

        video.episodes = seasons
        video.episode_count = sum(len(s.get('episodes', [])) for s in seasons)
        return True

    def play_series(self, video: VideoItem):
        """Abre o seletor de temporada/episodio e reproduz o episodio escolhido."""
        if not self.load_series_episodes(video):
            console.print("[red]Não foi possível carregar os episódios desta série.[/red]")
            console.print("[yellow]Tentando abrir a página no navegador...[/yellow]")
            self.open_in_browser(video.url)
            return

        episode = self.menu.show_season_episode_selector(video)
        if not episode:
            return

        season_label = ''
        for season in video.episodes:
            if episode in season.get('episodes', []):
                season_label = season.get('season', '')
                break

        ep_title = episode.get('title') or f"Episódio {episode.get('number', '?')}"
        ep_number = episode.get('number', '?')

        console.print(f"[cyan]▶ {season_label} · Episódio {ep_number}: {ep_title}[/cyan]")

        # Cria um VideoItem para o episodio, reaproveitando os metadados da serie
        ep_video = VideoItem(
            id=video.id,
            title=f"{video.title} - {season_label} Episódio {ep_number}".strip(' -'),
            url=episode['url'],
            thumbnail=video.thumbnail,
            category=video.category,
            duration=video.duration,
            views=video.views,
            date=video.date,
            quality=video.quality,
            is_new=video.is_new,
            is_series=False,
            episode_count=0,
            episodes=[],
            description=video.description,
            rating=video.rating,
            year=video.year,
            cast=video.cast,
            genre=video.genre,
        )
        self.play_video(ep_video)

    def get_video_stream(self, video: VideoItem) -> Optional[str]:
        """Get the actual stream URL (m3u8/mp4) by calling the player's resolve API"""
        # Try direct video page first to get iframe
        html = self.fetch_page(video.url, use_cache=False)
        if not html:
            return None
            
        soup = BeautifulSoup(html, 'html.parser')
        # Find the player iframe
        iframe = soup.find('iframe', {'name': 'Player'}) or soup.find('iframe', src=re.compile(r'player|server'))
        if not iframe or not iframe.get('src'):
            return None
            
        player_url = iframe['src']
        if not player_url.startswith('http'):
            player_url = urljoin(BASE_URL, player_url)
        
        # Extract video ID and audio from player URL
        # Format: /player3/server.php?categoria=vod&server=XT&subfolder=movie&vid=xxx.mp4&audio=dub
        vid_match = re.search(r'[?&]vid=([^&]+)', player_url)
        audio_match = re.search(r'[?&]audio=([^&]+)', player_url)
        
        if not vid_match:
            return None
        
        vid = vid_match.group(1)
        audio = audio_match.group(1) if audio_match else 'dub'
        
        # Call the resolve API (same as JavaScript does)
        # O parametro "_" (cache-buster) e ESSENCIAL: sem ele o servidor/CDN
        # devolve uma URL assinada antiga (X-Amz-Date antigo) que ja expirou,
        # causando "HTTP 403 ExpiredRequest" no player.
        resolve_url = (
            f"{BASE_URL}/player3/server.php?action=resolve"
            f"&vid={quote_plus(vid)}&audio={quote_plus(audio)}&_={int(time.time())}"
        )
        
        try:
            # Use session with same-origin credentials
            resp = self.session_manager.session.get(
                resolve_url, 
                timeout=15,
                headers={
                    'Referer': player_url,
                    'X-Requested-With': 'XMLHttpRequest',
                    'Accept': 'application/json, text/javascript, */*; q=0.01',
                }
            )
            
            if resp.status_code == 200:
                data = resp.json()
                # API returns 'src' not 'url'
                stream_url = data.get('src') or data.get('url')
                if data.get('ok') and stream_url:
                    # Ensure absolute URL
                    if not stream_url.startswith('http'):
                        stream_url = urljoin(BASE_URL, stream_url)
                    return stream_url
        except Exception as e:
            console.print(f"[dim]Resolve API failed: {e}[/dim]")
        
        # Fallback: return player URL (mpv/VLC might handle it)
        return player_url
    
    def get_stream_headers(self) -> Dict[str, str]:
        """Get headers needed for stream access (cookies, referer, user-agent)"""
        cookies = self.session_manager.session.cookies.get_dict()
        cookie_header = '; '.join([f"{k}={v}" for k, v in cookies.items()])
        
        return {
            'User-Agent': USER_AGENT,
            'Referer': BASE_URL + '/',
            'Origin': BASE_URL,
            'Cookie': cookie_header,
        }
    
    def play_video(self, video: VideoItem):
        """Play video using external player with proper headers"""
        console.print(f"[cyan]Obtendo player para: {video.title}[/cyan]")
        
        player_url = self.get_video_stream(video)
        if not player_url:
            console.print("[red]Não foi possível obter o link do player[/red]")
            console.print("[yellow]Tentando abrir a página no navegador...[/yellow]")
            self.open_in_browser(video.url)
            return
        
        player = self.config.get('player', 'mpv')
        console.print(f"[green]▶ Reproduzindo com {player}[/green]")
        console.print(f"[dim]Player URL: {player_url}[/dim]")

        # Add to history
        self.add_to_history(video)

        if player == 'navegador':
            self.open_in_browser(video.url)
            return

        # Get headers for authentication
        headers = self.get_stream_headers()

        # Salva cookies em arquivo Netscape para o player
        cookie_file = self._save_cookies_netscape(self.session_manager.session.cookies.get_dict())

        try:
            # Build player command with headers + cookies
            player_cmd = self._build_player_command(player, player_url, headers, cookie_file=cookie_file)

            try:
                console.print(f"[dim]Comando: {' '.join(player_cmd)}[/dim]")
                run_subprocess(player_cmd, check=True)
            except subprocess.CalledProcessError as e:
                console.print(f"[red]Erro ao iniciar {player} (código {e.returncode}). Tentando fallback...[/red]")
                self.try_fallback_players(player_url, headers, cookie_file=cookie_file)
            except FileNotFoundError:
                console.print(f"[red]Player {player} não encontrado. Tentando alternativas...[/red]")
                self.try_fallback_players(player_url, headers, cookie_file=cookie_file)
            except KeyboardInterrupt:
                console.print("\n[yellow]Reprodução interrompida[/yellow]")
        finally:
            if cookie_file:
                try:
                    os.unlink(cookie_file)
                except Exception:
                    pass
    
    def get_channel_stream(self, channel: TVChannel) -> Optional[Tuple[str, str, Dict[str, str]]]:
        """Resolve a live channel's HLS stream.

        Flow (as the site's own JS does):
          1. GET channel.stream_url (redeflixapi.../canal/<id>) -> follows redirect
          2. find player iframe (/playerkys/index.php?channel=<id>)
          3. GET player page -> extract window.__RF_INITIAL_CONFIG (liveTicket)
          4. GET /canal-source.php?channel=<id> with X-RF-Live-Ticket header -> JSON {"url": m3u8}

        Returns (stream_url, player_url_for_referer, cookies_dict) or None.
        """
        sess = self.session_manager.session
        start_url = channel.stream_url or f"https://redeflixapi.click/canal/{channel.id}"

        try:
            # 1. Channel page (redirects to the active API domain)
            r = sess.get(start_url, timeout=30, headers={'Referer': f'{BASE_URL}/canais-de-tv/'})
            r.raise_for_status()
            parsed = urlparse(r.url)
            origin = f"{parsed.scheme}://{parsed.netloc}"

            # 2. Find the player iframe
            soup = BeautifulSoup(r.text, 'html.parser')
            iframe = soup.find('iframe', id='rf-channel-frame') or soup.find('iframe', src=re.compile(r'playerkys|player'))
            if not iframe or not iframe.get('src'):
                # Maybe the stream is directly on this page
                direct = self.parser.get_video_stream_url(r.text)
                return (direct, r.url, sess.cookies.get_dict()) if direct else None
            player_url = urljoin(r.url, iframe['src'])

            # 3. Player page -> live ticket
            r2 = sess.get(player_url, timeout=30, headers={'Referer': r.url})
            r2.raise_for_status()
            m = re.search(r'window\.__RF_INITIAL_CONFIG\s*=\s*(\{.*?\})\s*;', r2.text, re.S)
            if not m:
                direct = self.parser.get_video_stream_url(r2.text)
                return (direct, player_url, sess.cookies.get_dict()) if direct else None
            cfg = json.loads(m.group(1))
            ticket = cfg.get('liveTicket', '')
            ch_id = cfg.get('channel', channel.id)

            # 4. Resolve API -> m3u8 URL
            # Cache-buster "_" evita que o CDN devolva uma URL de ticket expirada
            api_url = f"{origin}/canal-source.php?channel={quote_plus(ch_id)}&_={int(time.time())}"
            r3 = sess.get(api_url, timeout=30, headers={
                'Accept': 'application/json',
                'X-RF-Live-Ticket': ticket,
                'X-Requested-With': 'XMLHttpRequest',
                'Referer': player_url,
            })
            if r3.status_code == 200:
                data = r3.json()
                stream = data.get('url') or data.get('src')
                if stream:
                    if not stream.startswith('http'):
                        stream = urljoin(origin + '/', stream)
                    # Cookies coletados durante todo o fluxo (essenciais pro HLS)
                    return stream, player_url, sess.cookies.get_dict()
        except Exception as e:
            console.print(f"[dim]Resolve do canal falhou: {e}[/dim]")

        return None

    def _build_stream_headers(self, referer: str, cookies: Dict[str, str]) -> Dict[str, str]:
        """Build headers needed to access HLS streams (cookies are critical)."""
        cookie_header = '; '.join(f"{k}={v}" for k, v in cookies.items()) if cookies else ''
        headers = {
            'User-Agent': USER_AGENT,
            'Referer': referer,
            'Origin': f"{urlparse(referer).scheme}://{urlparse(referer).netloc}",
        }
        if cookie_header:
            headers['Cookie'] = cookie_header
        return headers

    def play_channel(self, channel: TVChannel):
        """Play live TV channel"""
        console.print(f"[cyan]Obtendo stream de {channel.name}...[/cyan]")

        result = self.get_channel_stream(channel)
        channel_page = f"{BASE_URL}/canais-de-tv/?canal={channel.id}"

        if not result:
            console.print("[yellow]Não foi possível obter o stream direto. Abrindo no navegador...[/yellow]")
            self.open_in_browser(channel_page)
            return

        stream_url, player_url, cookies = result
        player = self.config.get('player', 'mpv')
        console.print(f"[green]▶ Assistindo {channel.name} ({channel.number})[/green]")
        console.print(f"[dim]Stream: {stream_url[:100]}[/dim]")

        if player == 'navegador':
            self.open_in_browser(player_url)
            return

        headers = self._build_stream_headers(player_url, cookies)

        # Salva cookies em arquivo Netscape (formato que mpv e yt-dlp leem)
        cookie_file = self._save_cookies_netscape(cookies)

        try:
            # Tentativa 1: mpv/VLC direto com headers + arquivo de cookies
            try:
                cmd = self._build_player_command(player, stream_url, headers, cookie_file=cookie_file, is_live=True)
                run_subprocess(cmd, check=True)
                return
            except Exception as e:
                console.print(f"[yellow]Player {player} falhou ({e}).[/yellow]")

            # Tentativa 2: yt-dlp para resolver o stream (lida com cookies/headers/403)
            ytdlp_url = self._resolve_with_ytdlp(stream_url, headers, cookie_file=cookie_file)
            if ytdlp_url:
                console.print(f"[dim]yt-dlp resolveu o stream real.[/dim]")
                try:
                    cmd = self._build_player_command(player, ytdlp_url, headers, cookie_file=cookie_file, is_live=True)
                    run_subprocess(cmd, check=True)
                    return
                except Exception as e:
                    console.print(f"[yellow]Falha após yt-dlp ({e}).[/yellow]")

            # Tentativa 3: fallback players
            self.try_fallback_players(stream_url, headers, cookie_file=cookie_file, is_live=True)

        finally:
            # Limpa arquivo temporário de cookies
            if cookie_file:
                try:
                    os.unlink(cookie_file)
                except Exception:
                    pass

    def _save_cookies_netscape(self, cookies: Dict[str, str]) -> Optional[str]:
        """Salva cookies em arquivo temporário no formato Netscape (lido por mpv/yt-dlp).

        Retorna o caminho do arquivo ou None se não houver cookies.
        """
        if not cookies:
            return None
        try:
            import tempfile
            fd, path = tempfile.mkstemp(suffix='.txt', prefix='rc_cookies_')
            with os.fdopen(fd, 'w') as f:
                f.write("# Netscape HTTP Cookie File\n")
                f.write("# https://curl.haxx.se/docs/http-cookies.html\n")
                f.write("# generated by redecanais-cli\n")
                for domain in ('.redeflixapi.cfd', 'redeflixapi.cfd', '.redecanaisby.icu', 'redecanaisby.icu'):
                    for k, v in cookies.items():
                        f.write(f"{domain}\tTRUE\t/\tFALSE\t0\t{k}\t{v}\n")
            return path
        except Exception:
            return None

    def _build_player_command(
        self,
        player: str,
        url: str,
        headers: Dict[str, str],
        cookie_file: Optional[str] = None,
        is_live: bool = False,
    ) -> List[str]:
        """Build player command with proper headers and cookies for mpv/VLC"""
        # Em mobile (Termux, iSH), forca navegador pois players nativos nao funcionam
        if IS_MOBILE and player != 'navegador':
            console.print("[dim]Ambiente mobile detectado - usando navegador[/dim]")
            player = 'navegador'
        
        cmd = player.split()

        if 'mpv' in cmd[0]:
            # mpv: --no-ytdl (força leitor nativo, evita yt-dlp hook com 403)
            # --user-agent / --referrer são opções nativas do mpv
            cmd.append('--no-ytdl')
            if 'User-Agent' in headers and headers['User-Agent']:
                cmd.append(f"--user-agent={headers['User-Agent']}")
            if 'Referer' in headers and headers['Referer']:
                cmd.append(f"--referrer={headers['Referer']}")
            # Outros headers via --http-header-fields (um por header)
            extra_headers = {k: v for k, v in headers.items()
                           if k not in ('User-Agent', 'Referer') and v}
            for k, v in extra_headers.items():
                cmd.append(f'--http-header-fields={k}: {v}')
            if cookie_file:
                cmd.append(f'--cookies={cookie_file}')

            if is_live:
                # Cache específico para HLS ao vivo
                cmd.append('--cache=yes')
                cmd.append('--cache-secs=10')
                # Mostra informações do stream na tela
                cmd.append('--term-playing-msg=${media-title} | ${width}x${height} | ${audio-codec} | ${video-codec}')
            else:
                # Para filmes e séries: mostrar info de códigocs
                cmd.append('--term-playing-msg=${media-title} | ${width}x${height} | ${audio-codec} | ${video-codec}')

            # Opções de áudio para TODOS os tipos (filmes, séries e canais ao vivo):
            # --hwdec=no evita problemas de hardware decoding que causam falta de áudio
            # --audio-channels=stereo força áudio estéreo compatível
            cmd.append('--hwdec=no')
            cmd.append('--audio-channels=stereo')

            # Saída de vídeo (--vo).
            # 'gpu' depende de DRI3/EGL e falha em varios sistemas (ex: NVIDIA
            # sem DRI3 no X server), encerrando o mpv com codigo 2. O 'x11'
            # usa o X server diretamente e e bem mais compativel.
            vo = (self.config.get('video_output') or 'auto').strip().lower()
            if vo == 'auto':
                vo = 'x11' if self.prefer_x11_video_output() else 'gpu'
            cmd.append(f'--vo={vo}')

            # Configuração de output de áudio (auto-detecta se não configurado)
            audio_output, audio_device = self.resolve_audio_options()

            if audio_output == 'pulse':
                # PipeWire (via pipewire-pulse) ou PulseAudio: respeita o sink
                # padrao do sistema (dispositivo que o usuario realmente escuta)
                cmd.append('--ao=pulse')
            elif audio_output == 'alsa':
                cmd.append('--ao=alsa')
                if audio_device:
                    cmd.append(f'--audio-device={audio_device}')
            # Se None, deixa o mpv decidir (não adiciona --ao)

            cmd.append(url)
        elif 'vlc' in cmd[0]:
            if 'User-Agent' in headers and headers['User-Agent']:
                cmd.extend(['--http-user-agent', headers['User-Agent']])
            if 'Referer' in headers and headers['Referer']:
                cmd.extend(['--http-referrer', headers['Referer']])
            if 'Cookie' in headers and headers['Cookie']:
                cmd.extend(['--http-cookie', headers['Cookie']])
            if cookie_file:
                cmd.extend(['--cookies-file', cookie_file])
            if is_live:
                cmd.extend(['--network-caching=1000'])
            cmd.append(url)
        else:
            # Generic player
            cmd.append(url)

        return cmd

    def prefer_x11_video_output(self) -> bool:
        """True se deve usar --vo=x11 em vez de --vo=gpu.

        O VO 'gpu' depende de DRI3/EGL. Em sistemas com NVIDIA (ou X server sem
        DRI3) ele falha com "DRI3 error: Could not get DRI3 device" e o mpv
        encerra. O VO 'x11' fala direto com o X server e funciona nesses casos.

        Retorna True quando:
          - o DRI3 nao esta disponivel, ou
          - a GPU e NVIDIA (driver proprietario costuma nao expor DRI3), ou
          - o usuario esta em sessao X11 (nao Wayland).
        """
        if not IS_LINUX:
            return False

        # Em Wayland o VO 'gpu' e o caminho correto (wl vo).
        if os.environ.get('WAYLAND_DISPLAY'):
            return False

        # NVIDIA: driver proprietario normalmente sem DRI3 no X server.
        if shutil.which('nvidia-smi'):
            try:
                r = subprocess.run(['nvidia-smi', '-L'], capture_output=True,
                                   text=True, timeout=5)
                if r.returncode == 0 and 'GPU' in r.stdout:
                    return True
            except Exception:
                pass

        # Verifica se existe device DRI com suporte a DRI3
        dri_dir = Path('/dev/dri')
        if dri_dir.is_dir():
            try:
                for dev in dri_dir.iterdir():
                    if dev.name.startswith('renderD'):
                        return True
            except Exception:
                pass

        # Sem /dev/dri (ou sem permission): o VO gpu nao tera aceleracao.
        return not any(Path('/dev/dri').glob('renderD*')) if Path('/dev/dri').is_dir() else True

    def detect_pulse_sinks(self) -> bool:
        """True se PipeWire/PulseAudio estiver rodando com pelo menos uma saída."""
        if not IS_LINUX or not shutil.which('pactl'):
            return False
        try:
            r = subprocess.run(['pactl', 'list', 'short', 'sinks'],
                               capture_output=True, text=True, timeout=5)
            return r.returncode == 0 and bool(r.stdout.strip())
        except Exception:
            return False

    def detect_default_sink(self) -> str:
        """Retorna o nome do sink padrão do PulseAudio/PipeWire (ex: 'alsa_output.usb-...')."""
        if not IS_LINUX or not shutil.which('pactl'):
            return ''
        try:
            r = subprocess.run(['pactl', 'get-default-sink'],
                               capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                return r.stdout.strip()
        except Exception:
            pass
        return ''

    def resolve_audio_options(self) -> Tuple[Optional[str], Optional[str]]:
        """Resolve (audio_output, audio_device) a passar ao mpv.

        Modos:
          'auto'  -> prefere PipeWire/PulseAudio (segue o sink padrao do sistema);
                     so usa ALSA quando nao existe servidor de audio.
          'pulse' -> forca PipeWire/PulseAudio.
          'alsa'  -> forca ALSA com o dispositivo configurado.

        Retorna (None, None) para deixar o mpv decidir.
        """
        mode = (self.config.get('audio_output') or 'auto').strip().lower()
        device = (self.config.get('audio_device') or '').strip()

        if mode == 'pulse':
            return 'pulse', None

        if mode == 'alsa':
            if device:
                return 'alsa', device
            # ALSA pedido sem dispositivo: tenta detectar
            detected = self.ensure_audio_device_configured()
            if detected and detected != 'auto':
                return 'alsa', detected
            return None, None

        # auto: PipeWire/PulseAudio e o caminho mais confiavel porque respeita
        # o sink padrao do sistema (o dispositivo ALSA "cruzado" costuma nao
        # ser o que o usuario realmente escuta).
        if self.detect_pulse_sinks():
            return 'pulse', None

        detected = self.ensure_audio_device_configured()
        if detected and detected != 'auto':
            return 'alsa', detected
        return None, None

    def detect_audio_devices(self) -> List[Tuple[str, str]]:
        """Detecta dispositivos ALSA via 'aplay -l'.

        Retorna lista de (descricao, device_string) para usar com --audio-device,
        no formato alsa/plughw:PLACA,DISPOSITIVO.
        """
        devices: List[Tuple[str, str]] = []
        if not shutil.which('aplay'):
            return devices
        try:
            # LC_ALL=C força a saída em inglês; antes o parser só entendia
            # "dispositivo" (pt-BR) e falhava em qualquer outro idioma do sistema.
            env = dict(os.environ, LC_ALL='C', LANG='C', LANGUAGE='C')
            result = subprocess.run(['aplay', '-l'], capture_output=True,
                                    text=True, timeout=5, env=env)
            pattern = re.compile(
                r'card\s+(\d+):\s*([^\[]*?)\s*\[([^\]]*)\],\s*device\s+(\d+):\s*[^\[]*\[([^\]]*)\]')
            for line in result.stdout.splitlines():
                m = pattern.search(line)
                if m:
                    card, _cid, card_name, dev, dev_name = m.groups()
                    devices.append((f"{card_name} - {dev_name}",
                                    f'alsa/plughw:{card},{dev}'))
        except Exception:
            pass
        return devices

    def test_audio_device(self, device: str, timeout: int = 5) -> bool:
        """Testa se um dispositivo ALSA abre, tocando 1s de silêncio (sem barulho)."""
        if not shutil.which('aplay'):
            return False
        try:
            result = subprocess.run(
                ['aplay', '-q', '-D', device.replace('alsa/', ''),
                 '-d', '1', '-f', 'S16_LE', '-r', '48000', '-c', '2', '/dev/zero'],
                capture_output=True, timeout=timeout)
            return result.returncode == 0
        except Exception:
            return False

    def auto_detect_working_audio_device(self) -> Optional[str]:
        """Detecta e testa automaticamente dispositivos de áudio, retorna o primeiro que funciona.

        Testa cada dispositivo ALSA disponível até encontrar um que funcione.
        Retorna a device_string (ex: 'alsa/hw:1') ou None se nenhum funcionar.
        """
        if not IS_LINUX:
            return None

        console.print("[cyan]Detectando dispositivos de áudio...[/cyan]")
        devices = self.detect_audio_devices()

        if not devices:
            if self.detect_pulse_sinks():
                console.print("[green]✓ PipeWire/PulseAudio ativo - o mpv usará --ao=pulse[/green]")
            else:
                console.print("[yellow]Nenhum dispositivo ALSA encontrado[/yellow]")
                console.print("[dim]Instale 'alsa-utils' e confira: aplay -l[/dim]")
            return None

        console.print(f"[dim]Encontrados {len(devices)} dispositivo(s), testando...[/dim]")

        for name, device in devices:
            console.print(f"[dim]Testando: {name} ({device})...[/dim]")
            if self.test_audio_device(device):
                console.print(f"[green]✓ Dispositivo funcionando: {name} ({device})[/green]")
                return device
            else:
                console.print(f"[dim]✗ {name} não respondeu[/dim]")

        console.print("[yellow]Nenhum dispositivo de áudio respondeu ao teste[/yellow]")
        return None

    def ensure_audio_device_configured(self) -> str:
        """Garante que há um dispositivo de áudio configurado e funcionando.

        Ordem de prioridade:
        1. Configuração manual do usuário (config.json)
        2. Auto-detecção do primeiro dispositivo funcionando
        3. Fallback para 'auto' (deixa o mpv decidir)

        Retorna a device_string a ser usada.
        """
        # 1. Verifica configuração manual
        configured = self.config.get('audio_device', '')
        if configured:
            # Testa se o configurado ainda funciona
            if self.test_audio_device(configured):
                return configured
            else:
                console.print(f"[yellow]Dispositivo configurado ({configured}) não responde, tentando auto-detectar...[/yellow]")

        # 2. Auto-detecta
        detected = self.auto_detect_working_audio_device()
        if detected:
            # Salva apenas o dispositivo. O modo 'audio_output' NAO e alterado
            # para 'alsa' aqui: isso sobrescrevia o PipeWire/PulseAudio e
            # mandava o audio para o dispositivo ALSA "cruzado" (ex: HDMI),
            # que nao e o que o usuario escuta (sink padrao).
            self.config.set('audio_device', detected)
            return detected

        # 3. Fallback
        console.print("[yellow]Usando seleção automática do mpv (--ao=auto)[/yellow]")
        return 'auto'

    def try_fallback_players(
        self,
        url: str,
        headers: Dict[str, str] = None,
        cookie_file: Optional[str] = None,
        is_live: bool = False,
    ):
        """Try alternative players with headers and cookies"""
        if headers is None:
            headers = self._build_stream_headers('', self.session_manager.session.cookies.get_dict())

        for player in PLAYERS:
            if player == self.config.get('player'):
                continue
            if player == 'navegador':
                self.open_in_browser(url)
                return
            try:
                cmd = self._build_player_command(player, url, headers, cookie_file=cookie_file, is_live=is_live)
                run_subprocess(cmd, check=True)
                return
            except:
                continue
        console.print("[red]Nenhum player funcionou. Verifique se mpv ou vlc estão instalados.[/red]")

    def _resolve_with_ytdlp(
        self,
        url: str,
        headers: Dict[str, str],
        cookie_file: Optional[str] = None,
    ) -> Optional[str]:
        """Use yt-dlp to extract the real playable URL from a protected HLS stream.

        yt-dlp handles cookies, referer, origin, and signed URLs much better
        than raw mpv/VLC when the server returns 403/400.
        """
        try:
            import yt_dlp  # type: ignore
        except ImportError:
            console.print("[dim]yt-dlp não instalado. Pulando resolução avançada.[/dim]")
            return None

        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'format': 'best',
            'extract_flat': False,
            'http_headers': {
                'User-Agent': headers.get('User-Agent', USER_AGENT),
                'Referer': headers.get('Referer', ''),
                'Origin': headers.get('Origin', ''),
            },
        }
        if cookie_file:
            ydl_opts['cookiefile'] = cookie_file

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if isinstance(info, dict):
                    direct = info.get('url')
                    if direct:
                        return direct
                    formats = info.get('formats', [])
                    if formats:
                        for f in sorted(formats, key=lambda x: (x.get('height') or 0, x.get('tbr') or 0), reverse=True):
                            if f.get('url'):
                                return f['url']
        except Exception as e:
            console.print(f"[dim]yt-dlp não conseguiu resolver: {e}[/dim]")

        return None
    
    def open_in_browser(self, url: str):
        """Open URL in default browser (handles mobile environments)"""
        if IS_TERMUX and shutil.which("termux-open"):
            subprocess.run(["termux-open", url], check=False)
        elif IS_ISH and shutil.which("open"):
            subprocess.run(["open", url], check=False)
        else:
            import webbrowser
            webbrowser.open(url)
    
    def add_to_history(self, video: VideoItem):
        """Add video to watch history"""
        history = self.config.get('watch_history', [])
        # Remove if already exists
        history = [h for h in history if h.get('id') != video.id]
        # Add to front (sem a lista de episodios: infla o config sem necessidade)
        entry = video.to_dict()
        entry['episodes'] = []
        history.insert(0, entry)
        # Keep only last 50
        self.config.set('watch_history', history[:50])
    
    def add_to_favorites(self, video: VideoItem):
        """Add video to favorites"""
        favorites = self.config.get('favorites', [])
        if not any(f.get('id') == video.id for f in favorites):
            # Salva apenas a contagem de episodios (a lista completa e recarregada)
            entry = video.to_dict()
            entry['episodes'] = []
            favorites.append(entry)
            self.config.set('favorites', favorites)
            console.print("[green]✓ Adicionado aos favoritos[/green]")
        else:
            console.print("[yellow]Já está nos favoritos[/yellow]")
    
    def remove_from_favorites(self, video_id: str):
        """Remove video from favorites"""
        favorites = self.config.get('favorites', [])
        favorites = [f for f in favorites if f.get('id') != video_id]
        self.config.set('favorites', favorites)
        console.print("[green]✓ Removido dos favoritos[/green]")
    
    def get_favorites(self) -> List[VideoItem]:
        """Get favorite videos"""
        favorites = self.config.get('favorites', [])
        return [VideoItem.from_dict(f) for f in favorites]
    
    def get_history(self) -> List[VideoItem]:
        """Get watch history"""
        history = self.config.get('watch_history', [])
        return [VideoItem.from_dict(h) for h in history]
    
    def search(self, query: str) -> List[VideoItem]:
        """Search for videos"""
        url = f"{BASE_URL}/search.php?keywords={quote_plus(query)}"
        return self.fetch_videos(url)
    
    def search_channels(self, query: str) -> List[TVChannel]:
        """Search for channels"""
        all_channels = self.fetch_channels()
        query_lower = query.lower()
        return [ch for ch in all_channels if query_lower in ch.name.lower() or query_lower in ch.category.lower()]
    
    def handle_login(self):
        """Handle login flow"""
        console.print(Panel.fit("[bold cyan]LOGIN[/bold cyan]", border_style="cyan"))
        username = Prompt.ask("Usuário ou E-mail")
        password = getpass.getpass("Senha: ")
        
        with Progress(SpinnerColumn(), TextColumn("Fazendo login..."), console=console, transient=True) as progress:
            task = progress.add_task("", total=None)
            success = self.session_manager.login(username, password)
        
        if success:
            console.print("[green]✓ Login realizado com sucesso![/green]")
        else:
            console.print("[red]✗ Falha no login. Verifique suas credenciais.[/red]")
    
    def handle_settings(self, option: str):
        """Handle settings changes"""
        if option == "player":
            player = self.menu.show_player_selection()
            self.config.set('player', player)
            console.print(f"[green]Player definido para: {player}[/green]")
        elif option == "quality":
            qualities = ["4K", "1080p", "720p", "480p", "Auto"]
            console.print("Qualidades: " + ", ".join(f"[bold]{i+1}.[/bold] {q}" for i, q in enumerate(qualities)))
            choice = Prompt.ask("Escolha", choices=[str(i) for i in range(1, len(qualities)+1)], default="5")
            self.config.set('quality_preference', qualities[int(choice)-1])
        elif option == "per_page":
            try:
                val = int(Prompt.ask("Itens por página", default=str(self.config.get('items_per_page'))))
                if 5 <= val <= 100:
                    self.config.set('items_per_page', val)
            except ValueError:
                console.print("[red]Valor inválido[/red]")
        elif option == "autoplay":
            self.config.set('auto_play', not self.config.get('auto_play'))
            console.print(f"[green]Auto-play: {'Ativado' if self.config.get('auto_play') else 'Desativado'}[/green]")
        elif option == "thumbs":
            self.config.set('show_thumbnails', not self.config.get('show_thumbnails'))
            console.print(f"[green]Thumbnails: {'Ativado' if self.config.get('show_thumbnails') else 'Desativado'}[/green]")
        elif option == "language":
            langs = ["pt-BR", "en-US", "es-ES"]
            choice = Prompt.ask("Idioma", choices=[str(i) for i in range(1, len(langs)+1)], default="1")
            self.config.set('language', langs[int(choice)-1])
        elif option == "audio_detect":
            self.handle_audio_detection()
        elif option == "video_output":
            self.handle_video_output_selection()
    
    def handle_video_output_selection(self):
        """Permite escolher a saida de video do mpv (--vo)."""
        console.print(Panel.fit("[bold cyan]SAÍDA DE VÍDEO[/bold cyan]", border_style="cyan"))
        console.print("[dim]Saída de vídeo do mpv. 'auto' escolhe a melhor opção para o sistema.[/dim]\n")

        opcoes = [
            ("auto (recomendado)", "auto"),
            ("x11 (X server, mais compatível)", "x11"),
            ("gpu (aceleração via DRI3/EGL)", "gpu"),
            ("gpu-next (moderno, requer DRI3)", "gpu-next"),
        ]

        for i, (label, _) in enumerate(opcoes, 1):
            console.print(f"  [bold]{i}.[/bold] {label}")

        if self.prefer_x11_video_output():
            console.print("\n[green]✓ Este sistema funciona melhor com 'x11' (DRI3 indisponível).[/green]")

        choice = Prompt.ask("Saída de vídeo",
                             choices=[str(i) for i in range(1, len(opcoes) + 1)],
                             default="1")
        self.config.set('video_output', opcoes[int(choice) - 1][1])
        console.print("[green]✓ Salvo.[/green]")

    def handle_audio_detection(self):
        """Handle automatic audio device detection and configuration"""
        console.print(Panel.fit("[bold cyan]DETECÇÃO AUTOMÁTICA DE ÁUDIO[/bold cyan]", border_style="cyan"))
        console.print("[dim]Isso testará cada dispositivo de áudio ALSA até encontrar um que funcione.[/dim]\n")
        
        if not IS_LINUX:
            console.print("[yellow]Detecção automática disponível apenas no Linux[/yellow]")
            return
        
        console.print("[cyan]Iniciando detecção...[/cyan]")
        if self.detect_pulse_sinks():
            default_sink = self.detect_default_sink()
            console.print("\n[green]✓ PipeWire/PulseAudio detectado: o mpv usará --ao=pulse automaticamente.[/green]")
            if default_sink:
                console.print(f"[dim]Sink padrão do sistema: {default_sink}[/dim]")
            console.print("[dim]O PipeWire/PulseAudio roteia o áudio para o dispositivo que você já usa.[/dim]")
            self.config.set('audio_output', 'auto')
            return
        device = self.auto_detect_working_audio_device()
        
        if device:
            console.print(f"\n[green]✓ Dispositivo detectado e configurado: {device}[/green]")
            console.print("[dim]A configuração foi salva e será usada automaticamente.[/dim]")
        else:
            console.print("\n[yellow]Nenhum dispositivo funcionando foi encontrado.[/yellow]")
            console.print("[dim]Verifique se os drivers de áudio estão carregados e tente novamente.[/dim]")
    
    def run_movies_flow(self):
        """Handle movies/series browsing"""
        while True:
            action = self.menu.show_movies_menu()
            
            if action == "back":
                break
            elif action == "new":
                self.current_videos = self.fetch_videos(f"{BASE_URL}/newvideos.html")
                self.last_url = f"{BASE_URL}/newvideos.html"
            elif action == "popular":
                self.current_videos = self.fetch_videos(f"{BASE_URL}/topvideos.html")
                self.last_url = f"{BASE_URL}/topvideos.html"
            elif action == "movies":
                self.current_videos = self.fetch_videos(f"{BASE_URL}/browse-filmes-videos-1-date.html")
                self.last_url = f"{BASE_URL}/browse-filmes-videos-1-date.html"
            elif action == "series":
                self.current_videos = self.fetch_videos(f"{BASE_URL}/browse-series-videos-1-date.html")
                self.last_url = f"{BASE_URL}/browse-series-videos-1-date.html"
            elif action == "category":
                if not self.current_categories:
                    # Fetch home to get categories
                    html = self.fetch_page(BASE_URL)
                    if html:
                        self.current_categories = self.parser.parse_categories(html)
                
                url = self.menu.show_category_selector(self.current_categories, "CATEGORIAS DE FILMES/SÉRIES")
                if url:
                    self.current_videos = self.fetch_videos(url)
                    self.last_url = url
                continue
            elif action == "search":
                query = self.menu.get_search_query()
                if query:
                    self.current_videos = self.search(query)
                    self.current_page = 1
                
            self.current_page = 1
            self.browse_videos()
    
    def run_channels_flow(self):
        """Handle TV channels browsing"""
        while True:
            action = self.menu.show_channels_menu()
            
            if action == "back":
                break
            elif action == "all":
                self.current_channels = self.fetch_channels()
            elif action == "category":
                # Fetch channels page to get categories
                html = self.fetch_page(f"{BASE_URL}/canais-de-tv/")
                if html:
                    self.current_categories = self.parser.parse_categories(html)
                
                url = self.menu.show_category_selector(self.current_categories, "CATEGORIAS DE CANAIS")
                if url:
                    self.current_channels = self.fetch_channels(url)
                continue
            elif action == "search":
                query = self.menu.get_search_query()
                if query:
                    self.current_channels = self.search_channels(query)
                continue
            elif action == "favorites":
                # TODO: Implement channel favorites
                console.print("[yellow]Favoritos de canais não implementado ainda[/yellow]")
                continue
            
            self.browse_channels()
    
    def browse_videos(self):
        """Browse video list with pagination"""
        while self.current_videos:
            result = self.menu.show_video_list(self.current_videos, "FILMES & SÉRIES")
            
            if result is None:
                break
            elif result == "next":
                self.current_page += 1
                self.current_videos = self.fetch_videos(self.last_url, self.current_page)
            elif result == "prev":
                if self.current_page > 1:
                    self.current_page -= 1
                    self.current_videos = self.fetch_videos(self.last_url, self.current_page)
            elif result == "search":
                query = self.menu.get_search_query()
                if query:
                    self.current_videos = self.search(query)
                    self.current_page = 1
            elif isinstance(result, VideoItem):
                # Show video options
                self.handle_video_selection(result)
    
    def browse_channels(self):
        """Browse channel list"""
        while self.current_channels:
            result = self.menu.show_channel_list(self.current_channels, "CANAIS DE TV")
            
            if result is None:
                break
            elif result == "next":
                console.print("[yellow]Paginação de canais não implementada[/yellow]")
            elif result == "prev":
                console.print("[yellow]Paginação de canais não implementada[/yellow]")
            elif result == "search":
                query = self.menu.get_search_query()
                if query:
                    self.current_channels = self.search_channels(query)
            elif isinstance(result, TVChannel):
                self.play_channel(result)
    
    def handle_video_selection(self, video: VideoItem):
        """Handle actions for selected video"""
        # Carrega os episodios se for uma serie (para exibir a contagem)
        if video.is_series and not video.episodes:
            with console.status("[dim]Carregando episódios...[/dim]", spinner="dots"):
                self.load_series_episodes(video)

        is_series = video.is_series and bool(video.episodes)

        while True:
            console.print(Panel.fit(f"[bold]{video.title}[/bold]", border_style="cyan"))
            if is_series:
                total = video.episode_count
                seasons = len(video.episodes)
                console.print(f"  [dim]📺 {seasons} temporada(s) · {total} episódios[/dim]")
            console.print(f"  [bold]1.[/bold] ▶ Assistir")
            console.print(f"  [bold]2.[/bold] ⭐ Adicionar aos favoritos")
            console.print(f"  [bold]3.[/bold] 🌐 Abrir no navegador")
            console.print(f"  [bold]4.[/bold] 📋 Copiar link")
            console.print(f"  [bold]5.[/bold] 🔙 Voltar")
            
            choice = Prompt.ask("Ação", choices=["1", "2", "3", "4", "5"], default="1")
            
            if choice == "1":
                if is_series:
                    self.play_series(video)
                else:
                    self.play_video(video)
            elif choice == "2":
                self.add_to_favorites(video)
            elif choice == "3":
                self.open_in_browser(video.url)
            elif choice == "4":
                try:
                    import pyperclip
                    pyperclip.copy(video.url)
                    console.print("[green]Link copiado para a área de transferência[/green]")
                except Exception:
                    console.print(f"[dim]Link: {video.url}[/dim]")
            elif choice == "5":
                break
    
    def run_search_flow(self):
        """Handle search"""
        query = self.menu.get_search_query()
        if not query:
            return
        
        self.current_videos = self.search(query)
        self.current_page = 1
        self.browse_videos()
    
    def run_favorites_flow(self):
        """Show favorites"""
        favorites = self.get_favorites()
        if not favorites:
            console.print("[yellow]Nenhum favorito salvo[/yellow]")
            return
        
        self.current_videos = favorites
        self.browse_videos()
    
    def run_history_flow(self):
        """Show watch history"""
        history = self.get_history()
        if not history:
            console.print("[yellow]Histórico vazio[/yellow]")
            return
        
        self.current_videos = history
        self.browse_videos()
    
    def run_categories_flow(self):
        """Browse by categories"""
        html = self.fetch_page(BASE_URL)
        if html:
            self.current_categories = self.parser.parse_categories(html)
        
        url = self.menu.show_category_selector(self.current_categories, "TODAS AS CATEGORIAS")
        if url:
            self.current_videos = self.fetch_videos(url)
            self.last_url = url
            self.current_page = 1
            self.browse_videos()
    
    def run_account_flow(self):
        """Handle account management"""
        while True:
            action = self.menu.show_account_menu()
            
            if action == "back":
                break
            elif action == "login":
                self.handle_login()
            elif action == "register":
                console.print("[yellow]O cadastro é feito pelo site. Abrindo no navegador...[/yellow]")
                self.open_in_browser(BASE_URL)
            elif action == "logout":
                self.session_manager.logout()
                console.print("[green]Logout realizado[/green]")
            elif action == "profile":
                console.print(Panel.fit(
                    f"[bold]Usuário:[/bold] {self.session_manager.username}\n"
                    f"[bold]Status:[/bold] {'Logado' if self.session_manager.logged_in else 'Deslogado'}",
                    title="Perfil", border_style="cyan"
                ))
            elif action == "favorites":
                self.run_favorites_flow()
            elif action == "history":
                self.run_history_flow()
    
    def run_settings_flow(self):
        """Handle settings"""
        while True:
            action = self.menu.show_settings_menu()
            
            if action == "back":
                break
            self.handle_settings(action)
    
    def run(self):
        """Main application loop"""
        # Show banner
        console.clear()
        Banner.show()
        
        # Check for updates/notifications
        if not self.session_manager.logged_in:
            console.print("[dim]Dica: Faça login para acessar favoritos e histórico[/dim]\n")
        
        while self.running:
            try:
                action = self.menu.show_main_menu()
                
                if action == "exit":
                    console.print("[cyan]Obrigado por usar o RedeCanais CLI! 👋[/cyan]")
                    self.running = False
                elif action == "movies":
                    self.run_movies_flow()
                elif action == "channels":
                    self.run_channels_flow()
                elif action == "search":
                    self.run_search_flow()
                elif action == "favorites":
                    self.run_favorites_flow()
                elif action == "history":
                    self.run_history_flow()
                elif action == "categories":
                    self.run_categories_flow()
                elif action == "account":
                    self.run_account_flow()
                elif action == "settings":
                    self.run_settings_flow()
                elif action == "clear_cache":
                    self.cache.clear()
                    console.print("[green]Cache limpo[/green]")
                
                if self.running:
                    console.print()
                    Prompt.ask("[dim]Pressione Enter para continuar[/dim]", default="")
                    console.clear()
                    Banner.show()
                    
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrompido pelo usuário[/yellow]")
                if Confirm.ask("Sair do programa?"):
                    self.running = False
            except Exception as e:
                console.print(f"[red]Erro inesperado: {e}[/red]")
                import traceback
                console.print(traceback.format_exc())


def main():
    """Entry point"""
    # Simple CLI args
    if "--version" in sys.argv:
        print("RedeCanais CLI v2.1 | https://redecanaisby.icu | Linux/macOS/Windows")
        sys.exit(0)
    if "--help" in sys.argv or "-h" in sys.argv:
        print("RedeCanais CLI - cliente de terminal para RedeCanais")
        print("Uso: python3 redecanais_cli.py [--version] [--help]")
        print(f"SO detectado: {SYSTEM} | config em: {CONFIG_DIR}")
        sys.exit(0)

    # Check dependencies
    try:
        import requests
        from bs4 import BeautifulSoup
        from rich.console import Console
    except ImportError as e:
        print(f"Dependência faltando: {e}")
        print("Instale com: pip install -r requirements.txt  (ou rode install.py)")
        sys.exit(1)

    # Se estiver como root, recupera a sessão gráfica/áudio do usuário real
    if setup_root_session_env():
        console.print("[dim]Ambiente gráfico recuperado para execução como root[/dim]\n")

    # Check for players (cross-platform via shutil.which)
    found_players = [p for p in ["mpv", "vlc", "celluloid"] if shutil.which(p)]
    if not found_players:
        console.print("[yellow]Aviso: Nenhum player de vídeo encontrado (mpv, vlc, celluloid)[/yellow]")
        console.print("[yellow]Vídeos serão abertos no navegador (opção 'navegador')[/yellow]\n")
    else:
        console.print(f"[dim]Players disponíveis: {', '.join(found_players)}[/dim]\n")

    app = RedeCanaisApp()
    app.run()


if __name__ == "__main__":
    main()
