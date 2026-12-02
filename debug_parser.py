#!/usr/bin/env python3
"""Debug parser to find correct selectors"""

import sys
sys.path.insert(0, '/home/om3g4')

from redecanais_cli import RedeCanaisApp
from bs4 import BeautifulSoup

app = RedeCanaisApp()
html = app.fetch_page("https://redecanaisby.icu/newvideos.html")

if html:
    soup = BeautifulSoup(html, 'html.parser')
    
    # Try different selectors
    selectors = [
        'ul.pm-ul-browse-videos li',
        'ul.pm-ul-carousel-videos li',
        '.pm-video-item',
        '.video-item',
        'li.col-xs-6.col-sm-6.col-md-4',
        'div.thumbnail',
        'li[class*="col-"]',
        'div.caption',
    ]
    
    print("=== Selector Testing ===\n")
    for sel in selectors:
        try:
            found = soup.select(sel)
            print(f"{sel}: {len(found)} elements")
            if found and len(found) > 0:
                # Show first element structure
                first = found[0]
                links = first.find_all('a', href=True)
                imgs = first.find_all('img')
                print(f"  Links: {len(links)}, Images: {len(imgs)}")
                for link in links[:2]:
                    href = link.get('href', '')
                    title = link.get('title', '') or link.text.strip()[:50]
                    print(f"    -> {href} | {title}")
                for img in imgs[:1]:
                    src = img.get('src', '') or img.get('data-src', '')
                    print(f"    IMG: {src[:80]}")
                print()
        except Exception as e:
            print(f"{sel}: ERROR - {e}\n")
    
    # Also check for the actual video container structure
    print("\n=== Looking for video patterns ===")
    all_links = soup.find_all('a', href=True)
    video_links = [l for l in all_links if '.html' in l.get('href', '') and '_' in l.get('href', '')]
    print(f"Total links with .html and _: {len(video_links)}")
    for link in video_links[:10]:
        href = link.get('href', '')
        title = link.get('title', '') or link.text.strip()[:60]
        print(f"  {href} | {title}")
