#!/usr/bin/env python3
"""
Encontrar o stream m3u8 real acessando a página do player server.php
e simulando o que o JavaScript faz
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console, BASE_URL
from rich.panel import Panel
from bs4 import BeautifulSoup
import re
import json

def find_real_stream():
    console.clear()
    console.print(Panel.fit(
        "[bold]BUSCA DO STREAM M3U8 REAL[/bold]\n"
        "Acessando player server.php e procurando o link .m3u8 real",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    console.print("\n[info]Buscando filmes...[/info]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"[success]✓ {len(videos)} filmes[/success]")
    
    # Testar primeiros 3
    for idx, video in enumerate(videos[:3]):
        console.print(f"\n{'='*60}")
        console.print(f"[bold]FILME {idx+1}: {video.title}[/bold]")
        console.print(f"[dim]URL: {video.url}[/dim]")
        
        # 1. Obter URL do player
        html = app.fetch_page(video.url, use_cache=False)
        if not html:
            continue
            
        soup = BeautifulSoup(html, 'html.parser')
        iframe = soup.find('iframe', {'name': 'Player'}) or soup.find('iframe', src=re.compile(r'player|server'))
        
        if not iframe or not iframe.get('src'):
            console.print("[red]Iframe não encontrado[/red]")
            continue
            
        player_url = iframe['src']
        if not player_url.startswith('http'):
            player_url = f"https://redecanaisby.icu{player_url}" if player_url.startswith('/') else f"https://redecanaisby.icu/{player_url}"
        
        console.print(f"\n[info]Player URL: [dim]{player_url}[/dim][/info]")
        
        # 2. Acessar página do player COM COOKIES/HEADERS
        session = app.session_manager.session
        player_html = session.get(player_url, timeout=30).text
        
        # Salvar para debug
        with open(f'/tmp/player_{video.id}.html', 'w') as f:
            f.write(player_html)
        
        console.print(f"[info]Player HTML salvo: /tmp/player_{video.id}.html ({len(player_html)} chars)[/info]")
        
        # 3. Procurar stream m3u8/mp4 no HTML do player
        soup = BeautifulSoup(player_html, 'html.parser')
        
        found_streams = []
        
        # Método 1: tag video/source
        for video_tag in soup.find_all('video'):
            for source in video_tag.find_all('source'):
                src = source.get('src', '')
                if src and ('.m3u8' in src or '.mp4' in src):
                    found_streams.append(('video/source', src))
            src = video_tag.get('src', '')
            if src and ('.m3u8' in src or '.mp4' in src):
                found_streams.append(('video@src', src))
        
        # Método 2: scripts com URLs
        for script in soup.find_all('script'):
            if script.string:
                patterns = [
                    r'["\'](https?://[^"\']+\.m3u8[^"\']*)["\']',
                    r'["\'](https?://[^"\']+\.mp4[^"\']*)["\']',
                    r'["\'](https?://[^"\']+/master\.m3u8[^"\']*)["\']',
                    r'["\'](https?://[^"\']+/index\.m3u8[^"\']*)["\']',
                    r'file\s*:\s*["\'](https?://[^"\']+)["\']',
                    r'source\s*:\s*["\'](https?://[^"\']+)["\']',
                    r'url\s*:\s*["\'](https?://[^"\']+)["\']',
                    r'hls\s*:\s*["\'](https?://[^"\']+)["\']',
                    r'stream\s*:\s*["\'](https?://[^"\']+)["\']',
                ]
                for pattern in patterns:
                    matches = re.findall(pattern, script.string, re.IGNORECASE)
                    for m in matches:
                        if any(ext in m for ext in ['.m3u8', '.mp4', 'm3u8', 'mp4']):
                            found_streams.append(('script regex', m))
        
        # Método 3: variáveis JS conhecidas
        js_vars = ['video_url', 'stream_url', 'player_url', 'media_url', 'hls_url', 'dash_url', 'src', 'source']
        for script in soup.find_all('script'):
            if script.string:
                for var in js_vars:
                    pattern = rf'{var}\s*[=:]\s*["\']([^"\']+)["\']'
                    matches = re.findall(pattern, script.string, re.IGNORECASE)
                    for m in matches:
                        if any(ext in m for ext in ['.m3u8', '.mp4', 'm3u8', 'mp4']):
                            found_streams.append((f'js var {var}', m))
        
        # Método 4: JSON-LD ou dados estruturados
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                # Procurar URLs no JSON
                def find_urls(obj):
                    if isinstance(obj, dict):
                        for k, v in obj.items():
                            if isinstance(v, str) and ('.m3u8' in v or '.mp4' in v):
                                found_streams.append(('json-ld', v))
                            else:
                                find_urls(v)
                    elif isinstance(obj, list):
                        for item in obj:
                            find_urls(item)
                find_urls(data)
            except:
                pass
        
        if found_streams:
            console.print(f"\n[success]🎯 {len(found_streams)} STREAMS ENCONTRADOS![/success]")
            for source, url in found_streams:
                console.print(f"  [green]{source}[/green]: [bold]{url}[/bold]")
        else:
            console.print("[warning]Nenhum stream m3u8/mp4 encontrado no HTML do player[/warning]")
            console.print("[info]O stream pode ser carregado via JavaScript/AJAX após carregar a página[/info]")
            
            # Procurar por endpoints de API
            api_patterns = [
                r'["\'](https?://[^"\']+/api/[^"\']+)["\']',
                r'["\'](https?://[^"\']+/player/[^"\']+)["\']',
                r'["\'](https?://[^"\']+/stream/[^"\']+)["\']',
            ]
            for script in soup.find_all('script'):
                if script.string:
                    for pattern in api_patterns:
                        matches = re.findall(pattern, script.string)
                        for m in matches:
                            console.print(f"  [cyan]Possível API endpoint: {m}[/cyan]")

if __name__ == "__main__":
    try:
        find_real_stream()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompido[/yellow]")