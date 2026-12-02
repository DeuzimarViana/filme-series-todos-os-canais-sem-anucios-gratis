#!/usr/bin/env python3
"""
Teste com yt-dlp para extrair stream direto do RedeCanais
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
import subprocess
import json

def test_ytdlp():
    console.clear()
    console.print(Panel.fit(
        "[bold]TESTE: yt-dlp para RedeCanais[/bold]\n"
        "yt-dlp suporta nativamente centenas de sites, incluindo players genéricos",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    console.print("\n[info]Buscando filmes...[/info]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"[success]✓ {len(videos)} filmes[/success]")
    
    # Testar primeiros 3
    for idx, video in enumerate(videos[:3]):
        console.print(f"\n{'='*60}")
        console.print(f"[bold]TESTE {idx+1}: {video.title}[/bold]")
        console.print(f"[dim]URL: {video.url}[/dim]")
        
        # Tentar com yt-dlp
        console.print("[cyan]Executando yt-dlp --dump-json...[/cyan]")
        
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True
            ) as progress:
                task = progress.add_task("Extraindo info com yt-dlp...", total=None)
                
                cmd = [
                    "yt-dlp",
                    "--dump-json",
                    "--no-warnings",
                    "--ignore-errors",
                    video.url
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                progress.update(task, completed=True)
            
            if result.returncode == 0 and result.stdout.strip():
                try:
                    info = json.loads(result.stdout.strip())
                    
                    console.print(f"[success]✓ yt-dlp extraiu info com sucesso![/success]")
                    console.print(f"  [info]Título: {info.get('title', 'N/A')}[/info]")
                    console.print(f"  [info]Duração: {info.get('duration', 'N/A')}s[/info]")
                    console.print(f"  [info]Formatos disponíveis: {len(info.get('formats', []))}[/info]")
                    
                    # Mostrar melhores formatos
                    formats = info.get('formats', [])
                    video_formats = [f for f in formats if f.get('vcodec') != 'none'][:5]
                    
                    if video_formats:
                        console.print("\n[bold]Melhores formatos de vídeo:[/bold]")
                        for fmt in video_formats:
                            height = fmt.get('height', '?')
                            ext = fmt.get('ext', '?')
                            vcodec = fmt.get('vcodec', '?')
                            acodec = fmt.get('acodec', '?')
                            tbr = fmt.get('tbr', '?')
                            url = fmt.get('url', '')[:80]
                            console.print(f"  [green]{height}p[/green] {ext} | v:{vcodec} a:{acodec} | {tbr}kbps")
                            console.print(f"    [dim]URL: {url}...[/dim]")
                    
                    # Testar download de um segmento (primeiros 5 segundos)
                    console.print("\n[cyan]Testando download rápido (5s)...[/cyan]")
                    best_format = info.get('format_id', 'best')
                    
                    test_cmd = [
                        "yt-dlp",
                        "-f", "best",
                        "--external-downloader", "ffmpeg",
                        "--external-downloader-args", "ffmpeg:-t 5 -c copy",
                        "-o", "/tmp/test_%(title)s.%(ext)s",
                        video.url
                    ]
                    
                    test_result = subprocess.run(test_cmd, capture_output=True, text=True, timeout=30)
                    
                    if test_result.returncode == 0:
                        console.print("[success]✓ Download de teste funcionou![/success]")
                        # Verificar arquivo
                        import glob
                        test_files = glob.glob("/tmp/test_*")
                        for f in test_files:
                            import os
                            size = os.path.getsize(f)
                            console.print(f"  [info]Arquivo: {f} ({size/1024:.1f} KB)[/info]")
                            os.remove(f)
                    else:
                        console.print(f"[warning]Download de teste falhou: {test_result.stderr[:200]}[/warning]")
                        
                except json.JSONDecodeError:
                    console.print("[error]Erro ao parsear JSON do yt-dlp[/error]")
                    console.print(f"[dim]Output: {result.stdout[:200]}[/dim]")
            else:
                console.print(f"[error]yt-dlp falhou (código {result.returncode})[/error]")
                if result.stderr:
                    console.print(f"[dim]stderr: {result.stderr[:300]}[/dim]")
                    
        except subprocess.TimeoutExpired:
            console.print("[error]Timeout no yt-dlp[/error]")
        except FileNotFoundError:
            console.print("[error]yt-dlp não encontrado[/error]")
            break
        except Exception as e:
            console.print(f"[error]Erro: {e}[/error]")

if __name__ == "__main__":
    try:
        test_ytdlp()
        console.print("\n[bold green]✅ Teste yt-dlp finalizado[/bold green]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompido[/yellow]")