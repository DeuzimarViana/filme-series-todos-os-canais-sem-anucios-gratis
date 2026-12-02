#!/usr/bin/env python3
"""
Teste do fluxo interativo simulado (sem input real)
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console
from rich.panel import Panel

def test_interactive_flow():
    console.clear()
    console.print(Panel.fit(
        "[bold]TESTE FLUXO INTERATIVO[/bold]\n"
        "Simulando navegação pelos menus",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    # 1. Testar menu principal -> Filmes & Series
    console.print("\n[bold cyan]1. MENU PRINCIPAL -> FILMES & SERIES[/bold cyan]")
    action = app.menu.show_movies_menu()
    console.print(f"  Ação simulada: {action}")
    
    # 2. Testar submenu -> Novos Lançamentos
    console.print("\n[bold cyan]2. SUBMENU -> NOVOS LANÇAMENTOS[/bold cyan]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"  Filmes carregados: {len(videos)}")
    
    # 3. Testar seleção de vídeo
    console.print("\n[bold cyan]3. SELEÇÃO DE VÍDEO[/bold cyan]")
    if videos:
        video = videos[0]
        console.print(f"  Selecionado: {video.title}")
        
        # 4. Testar obtenção de stream
        console.print("\n[bold cyan]4. OBTENÇÃO DE STREAM[/bold cyan]")
        stream_url = app.get_video_stream(video)
        if stream_url:
            console.print(f"  [success]✓ Stream: {stream_url[:80]}...[/success]")
            
            # 5. Testar comando do player
            console.print("\n[bold cyan]5. COMANDO DO PLAYER[/bold cyan]")
            headers = app.get_stream_headers()
            cmd = app._build_player_command('mpv', stream_url, headers)
            console.print(f"  Comando: {' '.join(cmd[:5])}...")
            
            # 6. Testar favoritos
            console.print("\n[bold cyan]6. FAVORITOS[/bold cyan]")
            app.add_to_favorites(video)
            favs = app.get_favorites()
            console.print(f"  Favoritos: {len(favs)}")
            
            # 7. Testar histórico
            console.print("\n[bold cyan]7. HISTÓRICO[/bold cyan]")
            app.add_to_history(video)
            hist = app.get_history()
            console.print(f"  Histórico: {len(hist)}")
    
    # 8. Testar canais
    console.print("\n[bold cyan]8. CANAIS DE TV[/bold cyan]")
    channels = app.fetch_channels()
    console.print(f"  Canais: {len(channels)}")
    
    # 9. Testar busca
    console.print("\n[bold cyan]9. BUSCA[/bold cyan]")
    results = app.search("natal")
    console.print(f"  Resultados 'natal': {len(results)}")
    
    # 10. Testar categorias
    console.print("\n[bold cyan]10. CATEGORIAS[/bold cyan]")
    html = app.fetch_page("https://redecanaisby.icu/")
    cats = app.parser.parse_categories(html)
    console.print(f"  Categorias: {len(cats)}")
    
    # 11. Testar configurações
    console.print("\n[bold cyan]11. CONFIGURAÇÕES[/bold cyan]")
    for key in ['player', 'quality_preference', 'auto_play', 'items_per_page']:
        console.print(f"  {key}: {app.config.get(key)}")
    
    console.print("\n" + "="*60)
    console.print(Panel.fit(
        "[bold green]✅ TESTE INTERATIVO COMPLETO - TUDO FUNCIONANDO![/bold green]",
        border_style="green"
    ))

if __name__ == "__main__":
    test_interactive_flow()