#!/usr/bin/env python3
"""
Teste avançado de extração de stream direto (m3u8/mp4)
Tenta múltiplos métodos para obter o link real do vídeo
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console, BASE_URL
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from bs4 import BeautifulSoup
import re
import json

def extract_stream_from_player_page(html: str, base_url: str):
    """Tenta extrair stream direto da página do player"""
    soup = BeautifulSoup(html, 'html.parser')
    
    streams = []
    
    # Método 1: Procurar tags video/source
    for video in soup.find_all('video'):
        for source in video.find_all('source'):
            src = source.get('src', '')
            if src and ('.m3u8' in src or '.mp4' in src or '.mkv' in src):
                streams.append(('video/source', src))
        src = video.get('src', '')
        if src and ('.m3u8' in src or '.mp4' in src or '.mkv' in src):
            streams.append(('video@src', src))
    
    # Método 2: Procurar iframes de player
    for iframe in soup.find_all('iframe'):
        src = iframe.get('src', '')
        if src and ('player' in src or 'embed' in src):
            streams.append(('iframe', src))
    
    # Método 3: Procurar URLs m3u8/mp4 em scripts
    for script in soup.find_all('script'):
        if script.string:
            # Padrões comuns de stream
            patterns = [
                r'["\'](https?://[^"\']+\.m3u8[^"\']*)["\']',
                r'["\'](https?://[^"\']+\.mp4[^"\']*)["\']',
                r'["\'](https?://[^"\']+\.mkv[^"\']*)["\']',
                r'["\'](https?://[^"\']+/master\.m3u8[^"\']*)["\']',
                r'["\'](https?://[^"\']+/index\.m3u8[^"\']*)["\']',
                r'file\s*:\s*["\'](https?://[^"\']+)["\']',
                r'source\s*:\s*["\'](https?://[^"\']+)["\']',
                r'url\s*:\s*["\'](https?://[^"\']+)["\']',
            ]
            for pattern in patterns:
                matches = re.findall(pattern, script.string, re.IGNORECASE)
                for m in matches:
                    if any(ext in m for ext in ['.m3u8', '.mp4', '.mkv', 'master.m3u8', 'index.m3u8']):
                        streams.append(('script regex', m))
    
    # Método 4: Procurar em variáveis JavaScript comuns
    js_vars = ['video_url', 'stream_url', 'player_url', 'media_url', 'hls_url', 'dash_url']
    for script in soup.find_all('script'):
        if script.string:
            for var in js_vars:
                pattern = rf'{var}\s*[=:]\s*["\']([^"\']+)["\']'
                matches = re.findall(pattern, script.string, re.IGNORECASE)
                for m in matches:
                    if any(ext in m for ext in ['.m3u8', '.mp4', '.mkv', 'm3u8', 'mp4']):
                        streams.append((f'js var {var}', m))
    
    return streams

def main():
    console.clear()
    console.print(Panel.fit(
        "[bold]TESTE AVANÇADO DE EXTRAÇÃO DE STREAM[/bold]\n"
        "Tentando múltiplos métodos para obter link direto (m3u8/mp4)",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    # Buscar filmes
    console.print("\n[info]Buscando filmes...[/info]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"[success]✓ {len(videos)} filmes encontrados[/success]")
    
    # Testar primeiros 3 filmes
    for idx, video in enumerate(videos[:3]):
        console.print(f"\n{'='*60}")
        console.print(f"[bold]TESTE {idx+1}: {video.title}[/bold]")
        console.print(f"[dim]ID: {video.id} | URL: {video.url}[/dim]")
        
        all_streams = []
        
        # Método 1: Página do vídeo
        console.print("\n[cyan]Método 1: Página do vídeo[/cyan]")
        html = app.fetch_page(video.url, use_cache=False)
        if html:
            streams = extract_stream_from_player_page(html, BASE_URL)
            if streams:
                console.print(f"[success]✓ {len(streams)} streams encontrados[/success]")
                for source, url in streams:
                    console.print(f"  [green]{source}[/green]: [dim]{url[:100]}[/dim]")
                    all_streams.append((f"página-{source}", url))
            else:
                console.print("[warning]Nenhum stream direto na página do vídeo[/warning]")
        
        # Método 2: Página embed
        console.print("\n[cyan]Método 2: Página embed[/cyan]")
        embed_url = f"https://redecanaisby.icu/embed.php?vid={video.id}"
        html = app.fetch_page(embed_url, use_cache=False)
        if html:
            streams = extract_stream_from_player_page(html, BASE_URL)
            if streams:
                console.print(f"[success]✓ {len(streams)} streams encontrados[/success]")
                for source, url in streams:
                    console.print(f"  [green]{source}[/green]: [dim]{url[:100]}[/dim]")
                    all_streams.append((f"embed-{source}", url))
            else:
                console.print("[warning]Nenhum stream direto na página embed[/warning]")
        
        # Método 3: Player server.php (iframe)
        console.print("\n[cyan]Método 3: Player server.php[/cyan]")
        # A página do vídeo tem iframe para server.php
        soup = BeautifulSoup(html or app.fetch_page(video.url, use_cache=False), 'html.parser')
        iframe = soup.find('iframe', {'name': 'Player'}) or soup.find('iframe', src=re.compile(r'player|server'))
        if iframe and iframe.get('src'):
            player_url = iframe['src']
            if not player_url.startswith('http'):
                from urllib.parse import urljoin
                player_url = urljoin(BASE_URL, player_url)
            console.print(f"  Player URL: [dim]{player_url}[/dim]")
            
            player_html = app.fetch_page(player_url, use_cache=False)
            if player_html:
                streams = extract_stream_from_player_page(player_html, BASE_URL)
                if streams:
                    console.print(f"[success]✓ {len(streams)} streams no player[/success]")
                    for source, url in streams:
                        console.print(f"  [green]{source}[/green]: [dim]{url[:100]}[/dim]")
                        all_streams.append((f"player-{source}", url))
                else:
                    console.print("[warning]Nenhum stream direto no player[/warning]")
        
        # Filtrar streams válidos (m3u8/mp4)
        valid_streams = [(s, u) for s, u in all_streams if any(ext in u for ext in ['.m3u8', '.mp4', '.mkv'])]
        
        if valid_streams:
            console.print(f"\n[bold green]🎯 STREAMS VÁLIDOS ENCONTRADOS: {len(valid_streams)}[/bold green]")
            for source, url in valid_streams:
                console.print(f"  [green]{source}[/green]: [bold]{url}[/bold]")
        else:
            console.print("\n[red]Nenhum stream direto (m3u8/mp4) encontrado[/red]")
            console.print("[yellow]O site usa player intermediário - stream carregado via JavaScript[/yellow]")
    
    console.print("\n" + "="*60)
    console.print(Panel.fit(
        "[bold]CONCLUSÃO[/bold]\n\n"
        "O RedeCanais usa player intermediário (server.php) que carrega\n"
        "o stream via JavaScript. O link direto (m3u8/mp4) não está\n"
        "no HTML estático.\n\n"
        "[bold]Soluções:[/bold]\n"
        "1. Usar yt-dlp (suporta este site nativamente)\n"
        "2. Abrir no navegador e copiar URL do stream (DevTools)\n"
        "3. Usar Selenium/Playwright para renderizar JS\n"
        "4. O player mpv/VLC pode abrir a URL do player diretamente\n"
        "   se passar headers corretos (Referer, User-Agent)",
        border_style="yellow"
    ))

if __name__ == "__main__":
    main()