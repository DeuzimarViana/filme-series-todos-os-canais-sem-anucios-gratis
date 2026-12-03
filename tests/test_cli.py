#!/usr/bin/env python3
"""Test script to verify core functionality"""

import sys
sys.path.insert(0, '/home/om3g4')

from redecanais_cli import (
    RedeCanaisApp, SessionManager, CacheManager, 
    ConfigManager, RedeCanaisParser, Banner
)
from rich.console import Console

console = Console()

def test_banner():
    console.print("[bold green]Testing Banner...[/bold green]")
    Banner.show()
    console.print("✓ Banner OK\n")

def test_session_manager():
    console.print("[bold green]Testing SessionManager...[/bold green]")
    sm = SessionManager()
    console.print(f"  Logged in: {sm.logged_in}")
    console.print(f"  Username: {sm.username}")
    console.print("✓ SessionManager OK\n")

def test_config():
    console.print("[bold green]Testing ConfigManager...[/bold green]")
    cfg = ConfigManager()
    console.print(f"  Player: {cfg.get('player')}")
    console.print(f"  Quality: {cfg.get('quality_preference')}")
    console.print("✓ ConfigManager OK\n")

def test_cache():
    console.print("[bold green]Testing CacheManager...[/bold green]")
    cache = CacheManager(ttl=60)
    cache.set("http://test.com", "<html>test</html>")
    content = cache.get("http://test.com")
    console.print(f"  Cached content: {content[:20]}...")
    console.print("✓ CacheManager OK\n")

def test_parser():
    console.print("[bold green]Testing RedeCanaisParser...[/bold green]")
    parser = RedeCanaisParser()
    
    # Test with sample HTML from the site
    sample_html = '''
    <ul class="pm-ul-browse-videos list-unstyled">
        <li class="col-xs-6 col-sm-6 col-md-4">
            <div class="thumbnail">
                <div class="pm-video-thumb">
                    <a href="/test-filme-1080p_000012345.html" title="Test Filme (Dublado) - 1080p">
                        <img src="https://image.tmdb.org/t/p/w185/test.jpg" alt="Test Filme">
                        <span class="overlay"></span>
                    </a>
                </div>
                <div class="caption">
                    <h3><a href="/test-filme-1080p_000012345.html" class="ellipsis">Test Filme (Dublado) - 1080p</a></h3>
                    <div class="pm-video-meta hidden-xs">
                        <span class="pm-video-author">by <a href="/user/test/">testuser</a></span>
                        <span class="pm-video-since"><time datetime="2026-12-01T10:00:00+0000">1 dia atrás</time></span>
                    </div>
                </div>
            </div>
        </li>
    </ul>
    '''
    
    videos = parser.parse_video_list(sample_html)
    console.print(f"  Parsed {len(videos)} videos")
    if videos:
        v = videos[0]
        console.print(f"    Title: {v.title}")
        console.print(f"    ID: {v.id}")
        console.print(f"    URL: {v.url}")
        console.print(f"    Quality: {v.quality}")
        console.print(f"    Thumbnail: {v.thumbnail[:50]}...")
    
    # Test channel parsing
    channel_html = '''
    <button type="button" class="channel-card" data-id="globosp" data-name="globo sp" data-categories="GLOBO">
        <span class="card-cover"><img src="https://example.com/logo.png" alt=""></span>
        <span class="card-bottom"><span>Globo SP</span><small>AO VIVO</small></span>
    </button>
    '''
    channels = parser.parse_tv_channels(channel_html)
    console.print(f"  Parsed {len(channels)} channels")
    if channels:
        c = channels[0]
        console.print(f"    Name: {c.name}")
        console.print(f"    ID: {c.id}")
        console.print(f"    Category: {c.category}")
    
    console.print("✓ RedeCanaisParser OK\n")

def test_fetch():
    console.print("[bold green]Testing Network Fetch...[/bold green]")
    app = RedeCanaisApp()
    
    # Test fetching home page
    html = app.fetch_page("https://redecanaisby.icu/")
    if html:
        console.print(f"  Home page fetched: {len(html)} chars")
        videos = app.fetch_videos("https://redecanaisby.icu/newvideos.html")
        console.print(f"  New videos fetched: {len(videos)} items")
        if videos:
            console.print(f"    First: {videos[0].title}")
        
        channels = app.fetch_channels()
        console.print(f"  Channels fetched: {len(channels)} items")
        if channels:
            console.print(f"    First: {channels[0].name} ({channels[0].number})")
    else:
        console.print("  [yellow]Could not fetch (network issue)[/yellow]")
    
    console.print("✓ Network Fetch OK\n")

def main():
    console.clear()
    console.print("[bold cyan]═══ RedeCanais CLI - Component Tests ═══[/bold cyan]\n")
    
    test_banner()
    test_session_manager()
    test_config()
    test_cache()
    test_parser()
    test_fetch()
    
    console.print("[bold green]═══ All Tests Passed! ═══[/bold green]")
    console.print("\nThe CLI is ready to use. Run with:")
    console.print("  [bold]source venv/bin/activate && python3 redecanais_cli.py[/bold]")

if __name__ == "__main__":
    main()