#!/usr/bin/env python3
"""
Teste final de reprodução com NOVA implementação (API resolve)
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console
from rich.panel import Panel
import subprocess
import time

def test_playback():
    console.clear()
    console.print(Panel.fit(
        "[bold]TESTE FINAL: Reprodução com API Resolve[/bold]\n"
        "Testando mpv com stream URL real (m3u8/mp4) obtido via API resolve",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    console.print("\n[info]Buscando filmes...[/info]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"[success]✓ {len(videos)} filmes[/success]")
    
    # Testar primeiros 3 filmes
    for idx, video in enumerate(videos[:3]):
        console.print(f"\n{'='*60}")
        console.print(f"[bold]TESTE {idx+1}: {video.title}[/bold]")
        
        # Obter stream URL REAL via nova implementação
        stream_url = app.get_video_stream(video)
        if not stream_url:
            console.print("[red]Stream URL não obtido[/red]")
            continue
        
        console.print(f"[info]Stream URL: [dim]{stream_url}[/dim][/info]")
        
        # Verificar se é stream direto (m3u8/mp4)
        is_direct = any(ext in stream_url for ext in ['.m3u8', '.mp4', '.mkv', 'master.m3u8', 'index.m3u8'])
        if is_direct:
            console.print("[success]✓ Stream direto detectado![/success]")
        else:
            console.print("[warning]⚠ URL não parece ser stream direto (pode ser player)[/warning]")
        
        # Obter headers
        headers = app.get_stream_headers()
        
        # Construir comando mpv
        player = 'mpv'
        cmd = app._build_player_command(player, stream_url, headers)
        console.print(f"\n[cyan]Comando mpv:[/cyan]")
        console.print(f"[dim]{' '.join(cmd)}[/dim]")
        
        # Testar reprodução
        console.print("\n[yellow]Iniciando reprodução (15 segundos)...[/yellow]")
        console.print("[dim]Pressione Ctrl+C para pular para o próximo[/dim]")
        
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            time.sleep(12)
            
            if proc.poll() is None:
                console.print("[success]✓ mpv está reproduzindo! (ainda rodando após 12s)[/success]")
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except:
                    proc.kill()
                console.print("[success]✅ REPRODUÇÃO FUNCIONANDO![/success]")
                return True
            else:
                stdout, stderr = proc.communicate(timeout=5)
                stderr_text = stderr.decode('utf-8', errors='ignore')
                return_code = proc.returncode
                
                console.print(f"[warning]mpv saiu com código {return_code}[/warning]")
                
                if "404" in stderr_text:
                    console.print("[error]Erro 404[/error]")
                elif "403" in stderr_text:
                    console.print("[error]Erro 403[/error]")
                elif "Could not open" in stderr_text or "No playable" in stderr_text:
                    console.print("[error]Formato não suportado[/error]")
                else:
                    for line in stderr_text.split('\n')[:5]:
                        if line.strip() and ('error' in line.lower() or 'fail' in line.lower()):
                            console.print(f"[dim]{line}[/dim]")
                
        except FileNotFoundError:
            console.print("[error]mpv não instalado[/error]")
            break
        except KeyboardInterrupt:
            console.print("\n[yellow]Pulado[/yellow]")
            if 'proc' in locals() and proc.poll() is None:
                proc.terminate()
            continue
        except Exception as e:
            console.print(f"[error]Erro: {e}[/error]")
    
    return False

if __name__ == "__main__":
    try:
        success = test_playback()
        if success:
            console.print("\n[bold green]🎉 SUCESSO TOTAL![/bold green]")
        else:
            console.print("\n[bold red]❌ Falhou[/bold red]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompido[/yellow]")