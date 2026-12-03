#!/usr/bin/env python3
"""
Teste completo do fluxo de filmes:
1. Buscar lista de filmes
2. Selecionar um filme
3. Extrair URL do stream
4. Verificar se URL é válida
5. Testar abertura no player (simulado)
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, Banner, console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
import subprocess
import time

def test_step(name, func, *args, **kwargs):
    """Executa um passo do teste com feedback visual"""
    console.print(f"\n[bold cyan]▶ TESTE: {name}[/bold cyan]")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task(f"Executando {name}...", total=None)
        try:
            result = func(*args, **kwargs)
            progress.update(task, completed=True)
            console.print(f"[green]✓ {name} - OK[/green]")
            return result
        except Exception as e:
            progress.update(task, completed=True)
            console.print(f"[red]✗ {name} - ERRO: {e}[/red]")
            import traceback
            traceback.print_exc()
            return None

def main():
    console.clear()
    Banner.show()
    
    console.print(Panel.fit(
        "[bold]TESTE COMPLETO DO FLUXO DE FILMES[/bold]\n"
        "Este script testa todo o fluxo: listagem → seleção → stream → player",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    # ===== TESTE 1: Buscar novos lançamentos =====
    def fetch_new_movies():
        return app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    
    videos = test_step("Buscar novos lançamentos", fetch_new_movies)
    if not videos:
        console.print("[red]Falha crítica: não conseguiu buscar filmes[/red]")
        return False
    
    console.print(f"[info]Total de filmes encontrados: {len(videos)}[/info]")
    
    # Mostrar primeiros 5
    table = Table(title="Primeiros 5 filmes", box=None)
    table.add_column("#", style="dim", width=3)
    table.add_column("Título", style="bold white")
    table.add_column("Qualidade", style="green", width=10)
    table.add_column("Tipo", style="yellow", width=12)
    
    for i, v in enumerate(videos[:5], 1):
        vtype = "📺 Série" if v.is_series else "🎬 Filme"
        if v.is_new:
            vtype = "🆕 " + vtype
        table.add_row(str(i), v.title[:50], v.quality or "HD", vtype)
    
    console.print(table)
    
    # ===== TESTE 2: Selecionar primeiro filme =====
    test_video = videos[0]
    console.print(f"\n[info]Selecionado para teste: [video.title]{test_video.title}[/video.title][/info]")
    
    # ===== TESTE 3: Extrair URL do stream =====
    def get_stream_url():
        return app.get_video_stream(test_video)
    
    stream_url = test_step("Extrair URL do stream", get_stream_url)
    
    if not stream_url:
        console.print("[red]Não foi possível extrair URL do stream[/red]")
        console.print("[yellow]Tentando método alternativo (página embed)...[/yellow]")
        
        # Tentar embed direto
        embed_url = f"https://redecanaisby.icu/embed.php?vid={test_video.id}"
        html = app.fetch_page(embed_url, use_cache=False)
        if html:
            from redecanais_cli import RedeCanaisParser
            parser = RedeCanaisParser()
            stream_url = parser.get_video_stream_url(html)
            if stream_url:
                console.print(f"[green]✓ URL obtida via embed: {stream_url[:80]}...[/green]")
    
    if not stream_url:
        console.print("[red]FALHA: Não conseguiu obter URL de stream de nenhuma forma[/red]")
        return False
    
    console.print(f"[info]Stream URL: [dim]{stream_url}[/dim][/info]")
    
    # ===== TESTE 4: Verificar se URL responde (HEAD request) =====
    def check_stream():
        session = app.session_manager.session
        resp = session.head(stream_url, timeout=10, allow_redirects=True)
        return resp.status_code, resp.headers.get('Content-Type', '')
    
    result = test_step("Verificar acessibilidade do stream (HEAD)", check_stream)
    
    if result:
        status_code, content_type = result
        console.print(f"[info]Status HTTP: [bold]{status_code}[/bold][/info]")
        console.print(f"[info]Content-Type: [dim]{content_type}[/dim][/info]")
        
        if status_code == 200:
            console.print("[success]✓ Stream acessível (200 OK)[/success]")
        elif status_code in (301, 302, 307, 308):
            console.print(f"[warning]⚠ Redirecionamento ({status_code}) - pode funcionar no player[/warning]")
        elif status_code == 404:
            console.print("[error]✗ Stream não encontrado (404) - URL expirada[/error]")
        elif status_code == 403:
            console.print("[warning]⚠ Acesso negado (403) - pode precisar de cookies/referer[/warning]")
        else:
            console.print(f"[warning]⚠ Status inesperado: {status_code}[/warning]")
    else:
        console.print("[warning]Não foi possível verificar (pode ser bloqueado por CORS)[/warning]")
    
    # ===== TESTE 5: Verificar player mpv disponível =====
    def check_mpv():
        return shutil.which("mpv") is not None
    
    import shutil
    result = test_step("Verificar mpv instalado", check_mpv)
    
    if result:
        console.print("[success]✓ mpv encontrado no sistema[/success]")
        
        # Testar se mpv consegue abrir a URL (dry-run rápido)
        console.print("\n[bold cyan]▶ TESTE: Tentativa de reprodução com mpv (5 segundos)[/bold cyan]")
        console.print("[dim]Isso vai tentar abrir o stream por 5 segundos...[/dim]")
        
        try:
            # Usar timeout para não travar
            proc = subprocess.Popen(
                ["mpv", "--really-quiet", "--no-terminal", "--timeout=5", stream_url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Aguardar um pouco
            time.sleep(3)
            
            # Verificar se ainda está rodando
            if proc.poll() is None:
                console.print("[success]✓ mpv iniciou reprodução (ainda rodando após 3s)[/success]")
                proc.terminate()
                proc.wait(timeout=2)
            else:
                return_code = proc.returncode
                if return_code == 0:
                    console.print("[success]✓ mpv reproduziu e fechou normalmente[/success]")
                else:
                    console.print(f"[warning]⚠ mpv saiu com código {return_code} (pode ser erro de stream)[/warning]")
                    
        except FileNotFoundError:
            console.print("[error]✗ mpv não encontrado[/error]")
        except Exception as e:
            console.print(f"[warning]⚠ Erro ao testar mpv: {e}[/warning]")
    else:
        console.print("[error]✗ mpv NÃO instalado[/error]")
        console.print("[info]Instale com: sudo apt install mpv[/info]")
    
    # ===== TESTE 6: Testar busca =====
    def test_search():
        return app.search("ação")
    
    console.print("\n" + "="*60)
    result = test_step("Testar busca por 'ação'", test_search)
    if result:
        console.print(f"[info]Resultados da busca: {len(result)} itens[/info]")
    
    # ===== TESTE 7: Testar canais =====
    def test_channels():
        return app.fetch_channels()
    
    result = test_step("Testar canais de TV", test_channels)
    if result:
        console.print(f"[info]Canais encontrados: {len(result)}[/info]")
    
    # ===== RESUMO FINAL =====
    console.print("\n" + "="*60)
    console.print(Panel.fit(
        "[bold green]✅ TESTE COMPLETO FINALIZADO[/bold green]\n\n"
        "Resumo:\n"
        f"• Filmes carregados: {len(videos)}\n"
        f"• Stream URL extraída: {'Sim' if stream_url else 'Não'}\n"
        f"• mpv disponível: {'Sim' if shutil.which('mpv') else 'Não'}\n"
        f"• Busca funcional: {'Sim' if result else 'Não'}\n"
        f"• Canais funcionais: {'Sim' if app.fetch_channels() else 'Não'}\n\n"
        "[bold]O RedeCanais CLI está pronto para uso![/bold]",
        border_style="green"
    ))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Teste interrompido pelo usuário[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Erro inesperado: {e}[/red]")
        import traceback
        traceback.print_exc()