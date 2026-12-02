#!/usr/bin/env python3
"""
Teste direto: mpv consegue abrir a URL do player server.php?
"""

import sys
sys.path.insert(0, '/home/om3g4/redecanais-cli')

from redecanais_cli import RedeCanaisApp, console
from rich.panel import Panel
import subprocess
import time

def test_mpv_with_player_url():
    console.clear()
    console.print(Panel.fit(
        "[bold]TESTE: mpv abrindo URL do player server.php[/bold]\n"
        "Testando se mpv consegue reproduzir direto da URL do player",
        border_style="cyan"
    ))
    
    app = RedeCanaisApp()
    
    # Buscar filmes
    console.print("\n[info]Buscando filmes...[/info]")
    videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
    console.print(f"[success]✓ {len(videos)} filmes[/success]")
    
    # Testar primeiros 3
    for idx, video in enumerate(videos[:3]):
        console.print(f"\n{'='*60}")
        console.print(f"[bold]TESTE {idx+1}: {video.title}[/bold]")
        
        # Obter URL do player (iframe)
        html = app.fetch_page(video.url, use_cache=False)
        if not html:
            console.print("[red]Falha ao buscar página[/red]")
            continue
            
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        iframe = soup.find('iframe', {'name': 'Player'}) or soup.find('iframe', src=True)
        
        if not iframe or not iframe.get('src'):
            console.print("[red]Iframe do player não encontrado[/red]")
            continue
            
        player_url = iframe['src']
        if not player_url.startswith('http'):
            from urllib.parse import urljoin
            player_url = f"https://redecanaisby.icu{player_url}" if player_url.startswith('/') else f"https://redecanaisby.icu/{player_url}"
        
        console.print(f"[info]Player URL: [dim]{player_url}[/dim][/info]")
        
        # Testar com mpv
        console.print("[cyan]Tentando reproduzir com mpv (10 segundos)...[/cyan]")
        console.print("[dim]Pressione Ctrl+C para pular para o próximo[/dim]")
        
        try:
            # mpv com headers necessários
            cmd = [
                "mpv",
                "--really-quiet",
                "--no-terminal",
                "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                f"--referrer=https://redecanaisby.icu/",
                "--timeout=15",
                player_url
            ]
            
            console.print(f"[dim]Comando: {' '.join(cmd)}[/dim]")
            
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Aguardar reprodução
            time.sleep(8)
            
            if proc.poll() is None:
                console.print("[success]✓ mpv está reproduzindo! (ainda rodando)[/success]")
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except:
                    proc.kill()
            else:
                stdout, stderr = proc.communicate(timeout=5)
                stderr_text = stderr.decode('utf-8', errors='ignore')
                return_code = proc.returncode
                
                if return_code == 0:
                    console.print("[success]✓ mpv reproduziu e fechou normalmente[/success]")
                else:
                    console.print(f"[warning]⚠ mpv saiu com código {return_code}[/warning]")
                    # Mostrar erro relevante
                    if "404" in stderr_text:
                        console.print("[error]Erro 404 - Stream não encontrado[/error]")
                    elif "403" in stderr_text:
                        console.print("[error]Erro 403 - Acesso negado[/error]")
                    elif "No playable" in stderr_text or "Could not open" in stderr_text:
                        console.print("[error]mpv não conseguiu abrir o formato[/error]")
                    elif "timeout" in stderr_text.lower():
                        console.print("[warning]Timeout - stream muito lento[/warning]")
                    else:
                        # Mostrar primeiras linhas do erro
                        for line in stderr_text.split('\n')[:5]:
                            if line.strip():
                                console.print(f"[dim]{line}[/dim]")
        
        except FileNotFoundError:
            console.print("[error]mpv não instalado[/error]")
            break
        except subprocess.TimeoutExpired:
            console.print("[warning]Timeout no teste[/warning]")
        except KeyboardInterrupt:
            console.print("\n[yellow]Pulado pelo usuário[/yellow]")
            if 'proc' in locals() and proc.poll() is None:
                proc.terminate()
            continue
        except Exception as e:
            console.print(f"[error]Erro: {e}[/error]")

if __name__ == "__main__":
    try:
        test_mpv_with_player_url()
        console.print("\n[bold green]✅ Teste de reprodução finalizado[/bold green]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompido[/yellow]")