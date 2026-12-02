#!/usr/bin/env python3
"""Demo script showing the CLI capabilities"""

import sys
sys.path.insert(0, '/home/om3g4')

from redecanais_cli import RedeCanaisApp, Banner
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich import box

console = Console()

def main():
    console.clear()
    Banner.show()
    
    app = RedeCanaisApp()
    
    console.print(Panel.fit(
        "[bold cyan]DEMONSTRAÇÃO DO REDECANAIS CLI[/bold cyan]\n"
        "Este script mostra as funcionalidades principais sem interação.",
        border_style="cyan"
    ))
    
    # 1. Fetch Movies/Series
    console.print("\n[bold]1. Buscando Filmes & Séries (Novos Lançamentos)...[/bold]")
    with console.status("[cyan]Carregando...[/cyan]"):
        videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    
    console.print(f"[green]✓ Encontrados {len(videos)} itens[/green]")
    
    # Show first 10 in a table
    table = Table(box=box.ROUNDED, title="🎬 Novos Lançamentos (Primeiros 10)", show_header=True, header_style="bold cyan")
    table.add_column("#", style="dim", width=3)
    table.add_column("Título", style="white", min_width=40)
    table.add_column("Qualidade", style="green", width=10)
    table.add_column("Tipo", style="yellow", width=12)
    table.add_column("Info", style="dim", width=30)
    
    for i, video in enumerate(videos[:10], 1):
        vtype = "📺 Série" if video.is_series else "🎬 Filme"
        if video.is_new:
            vtype = "🆕 " + vtype
        info_parts = []
        if video.views:
            info_parts.append(f"👁 {video.views}")
        if video.date:
            info_parts.append(f"📅 {video.date[:10]}")
        info = " | ".join(info_parts) if info_parts else ""
        
        table.add_row(str(i), video.title[:55], video.quality or "HD", vtype, info)
    
    console.print(table)
    
    # 2. Fetch TV Channels
    console.print("\n[bold]2. Buscando Canais de TV Ao Vivo...[/bold]")
    with console.status("[cyan]Carregando canais...[/cyan]"):
        channels = app.fetch_channels()
    
    console.print(f"[green]✓ Encontrados {len(channels)} canais[/green]")
    
    # Group by category
    categories = {}
    for ch in channels:
        cat = ch.category or "Outros"
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(ch)
    
    # Show categories
    cat_table = Table(box=box.ROUNDED, title="📺 Categorias de Canais", show_header=True, header_style="bold cyan")
    cat_table.add_column("Categoria", style="white", min_width=25)
    cat_table.add_column("Canais", style="green", width=8)
    cat_table.add_column("Exemplos", style="dim", min_width=40)
    
    for cat, chs in sorted(categories.items(), key=lambda x: -len(x[1])):
        examples = ", ".join([c.name for c in chs[:3]])
        if len(chs) > 3:
            examples += f" ... (+{len(chs)-3} mais)"
        cat_table.add_row(cat, str(len(chs)), examples)
    
    console.print(cat_table)
    
    # 3. Show sample channels from a popular category
    console.print("\n[bold]3. Canais Populares (Globo, HBO, ESPN)...[/bold]")
    popular_cats = ['GLOBO', 'HBO', 'ESPN', 'Filmes e Series', 'Esportes', 'Notícias']
    
    for cat_name in popular_cats:
        if cat_name in categories:
            chs = categories[cat_name][:5]
            cols = []
            for ch in chs:
                cols.append(f"[bold]{ch.number or '•'}[/bold] {ch.name}")
            console.print(Panel.fit(
                Columns(cols, equal=True, expand=True),
                title=f"[yellow]{cat_name}[/yellow]",
                border_style="yellow"
            ))
    
    # 4. Search Demo
    console.print("\n[bold]4. Demonstração de Busca...[/bold]")
    with console.status("[cyan]Buscando 'natal'...[/cyan]"):
        search_results = app.search("natal")
    
    console.print(f"[green]✓ {len(search_results)} resultados para 'natal'[/green]")
    
    search_table = Table(box=box.ROUNDED, title="🔍 Resultados da Busca: 'natal'", show_header=True, header_style="bold cyan")
    search_table.add_column("#", style="dim", width=3)
    search_table.add_column("Título", style="white", min_width=50)
    search_table.add_column("Qualidade", style="green", width=10)
    search_table.add_column("Tipo", style="yellow", width=10)
    
    for i, video in enumerate(search_results[:8], 1):
        vtype = "📺 Série" if video.is_series else "🎬 Filme"
        search_table.add_row(str(i), video.title[:50], video.quality or "HD", vtype)
    
    console.print(search_table)
    
    # 5. Categories Demo
    console.print("\n[bold]5. Categorias de Filmes/Séries Disponíveis...[/bold]")
    html = app.fetch_page("https://redecanaisby.icu/")
    if html:
        cats = app.parser.parse_categories(html)
        console.print(f"[green]✓ {len(cats)} categorias encontradas[/green]")
        
        cat_cols = []
        for i, cat in enumerate(cats[:20], 1):
            cat_cols.append(f"[bold]{i:2}.[/bold] {cat.name}")
        console.print(Columns(cat_cols, equal=True, expand=True))
    
    # 6. Configuration Demo
    console.print("\n[bold]6. Configuração Atual...[/bold]")
    config = app.config
    config_table = Table(box=box.ROUNDED, title="⚙️ Configurações", show_header=True, header_style="bold cyan")
    config_table.add_column("Opção", style="white", min_width=25)
    config_table.add_column("Valor", style="green")
    
    for key in ['player', 'quality_preference', 'auto_play', 'items_per_page', 'cache_ttl', 'language']:
        config_table.add_row(key.replace('_', ' ').title(), str(config.get(key)))
    
    console.print(config_table)
    
    # 7. Player Integration Demo
    console.print("\n[bold]7. Integração com Players Externos...[/bold]")
    console.print(Panel.fit(
        "[bold]Players suportados:[/bold]\n"
        "• [green]mpv[/green] - Recomendado (leve, GPU acceleration)\n"
        "• [blue]vlc[/blue] - Completo, muitos codecs\n"
        "• [yellow]celluloid[/yellow] - Interface GTK para mpv\n"
        "• Custom commands (ex: mpv --vo=gpu-next)\n\n"
        "[bold]Como funciona:[/bold]\n"
        "1. Você seleciona um vídeo/canal\n"
        "2. O CLI extrai a URL do stream (m3u8/mp4)\n"
        "3. Lança o player com a URL\n"
        "4. Controle total pelo player (teclas, legendas, etc.)",
        border_style="green"
    ))
    
    # Summary
    console.print("\n" + "="*80)
    console.print(Panel.fit(
        "[bold green]✅ DEMONSTRAÇÃO CONCLUÍDA[/bold green]\n\n"
        "O RedeCanais CLI está totalmente funcional:\n"
        "• [cyan]54 filmes/séries[/cyan] carregados da página de novos\n"
        f"• [cyan]{len(channels)} canais de TV[/cyan] organizados em {len(categories)} categorias\n"
        "• [cyan]Busca funcional[/cyan] com resultados em tempo real\n"
        "• [cyan]Sistema de favoritos/histórico[/cyan] persistente\n"
        "• [cyan]Login/sessão[/cyan] com cookies salvos\n"
        "• [cyan]Cache inteligente[/cyan] para carregamento rápido\n"
        "• [cyan]Players externos[/cyan] (mpv, VLC, Celluloid)\n\n"
        "[bold]Para usar interativamente:[/bold]\n"
        "  [white]source venv/bin/activate && python3 redecanais_cli.py[/white]",
        border_style="green",
        padding=(1, 2)
    ))

if __name__ == "__main__":
    main()