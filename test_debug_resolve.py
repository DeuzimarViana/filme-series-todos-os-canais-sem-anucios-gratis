#!/usr/bin/env python3
"""
Debug da API resolve
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console, BASE_URL
from rich.panel import Panel
import re

def debug_resolve():
    console.clear()
    console.print(Panel.fit(
        "[bold]DEBUG: API Resolve[/bold]",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    console.print("\n[info]Buscando filmes...[/info]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"[success]✓ {len(videos)} filmes[/success]")
    
    video = videos[0]
    console.print(f"\n[bold]Testando: {video.title}[/bold]")
    
    # 1. Obter HTML da página do vídeo
    html = app.fetch_page(video.url, use_cache=False)
    if not html:
        console.print("[red]Falha ao buscar página[/red]")
        return
    
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    
    # 2. Encontrar iframe
    iframe = soup.find('iframe', {'name': 'Player'}) or soup.find('iframe', src=re.compile(r'player|server'))
    if not iframe or not iframe.get('src'):
        console.print("[red]Iframe não encontrado[/red]")
        return
    
    player_url = iframe['src']
    if not player_url.startswith('http'):
        player_url = f"https://redecanaisby.icu{player_url}" if player_url.startswith('/') else f"https://redecanaisby.icu/{player_url}"
    
    console.print(f"\n[info]Player URL: [dim]{player_url}[/dim][/info]")
    
    # 3. Extrair vid e audio
    vid_match = re.search(r'[?&]vid=([^&]+)', player_url)
    audio_match = re.search(r'[?&]audio=([^&]+)', player_url)
    
    if not vid_match:
        console.print("[red]vid não encontrado na URL do player[/red]")
        return
    
    vid = vid_match.group(1)
    audio = audio_match.group(1) if audio_match else 'dub'
    
    console.print(f"[info]vid: {vid}[/info]")
    console.print(f"[info]audio: {audio}[/info]")
    
    # 4. Chamar API resolve
    resolve_url = f"{BASE_URL}/player3/server.php?action=resolve&vid={vid}&audio={audio}"
    console.print(f"\n[info]Resolve URL: [dim]{resolve_url}[/dim][/info]")
    
    # 5. Fazer requisição
    session = app.session_manager.session
    
    try:
        resp = session.get(
            resolve_url,
            timeout=15,
            headers={
                'Referer': player_url,
                'X-Requested-With': 'XMLHttpRequest',
                'Accept': 'application/json, text/javascript, */*; q=0.01',
            }
        )
        
        console.print(f"\n[info]Status: {resp.status_code}[/info]")
        console.print(f"[info]Content-Type: {resp.headers.get('Content-Type')}[/info]")
        console.print(f"[info]Response: {resp.text[:500]}[/info]")
        
        if resp.status_code == 200:
            try:
                data = resp.json()
                console.print(f"[success]JSON parsed: {data}[/success]")
                if data.get('ok') and data.get('url'):
                    console.print(f"[bold green]✓ STREAM URL: {data['url']}[/bold green]")
            except Exception as e:
                console.print(f"[error]JSON parse error: {e}[/error]")
        else:
            console.print(f"[error]HTTP {resp.status_code}[/error]")
            
    except Exception as e:
        console.print(f"[error]Exception: {e}[/error]")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_resolve()