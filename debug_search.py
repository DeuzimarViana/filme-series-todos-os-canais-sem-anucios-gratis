#!/usr/bin/env python3
"""Debug search functionality"""

import sys
sys.path.insert(0, '/home/om3g4')

from redecanais_cli import RedeCanaisApp
from urllib.parse import quote_plus

app = RedeCanaisApp()

# Test search URL
query = "natal"
url = f"https://redecanaisby.icu/search.php?keywords={quote_plus(query)}"
print(f"Search URL: {url}")

html = app.fetch_page(url, use_cache=False)
if html:
    print(f"HTML length: {len(html)}")
    
    # Check if results are in the page
    if "Nenhum resultado" in html or "nenhum resultado" in html.lower():
        print("Page says no results")
    elif "resultados" in html.lower() or "videos" in html.lower():
        print("Page seems to have results")
    
    # Save for inspection
    with open('/tmp/search_result.html', 'w') as f:
        f.write(html)
    print("Saved to /tmp/search_result.html")
    
    # Try parsing
    videos = app.parser.parse_video_list(html)
    print(f"Parsed videos: {len(videos)}")
    for v in videos[:5]:
        print(f"  - {v.title}")
else:
    print("Failed to fetch")
