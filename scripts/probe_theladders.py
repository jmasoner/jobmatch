import httpx

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.theladders.com/",
}

for url in (
    "https://www.theladders.com/search?keywords=Director%2C%20channel%20sales&location=32570",
    "https://www.theladders.com/jobs/director-customer-success-naya-therapeutics-inc-pensacola-fl_123",
):
    try:
        r = httpx.get(url, headers=headers, timeout=30, follow_redirects=True)
        print(url, "->", r.status_code, len(r.text), r.url)
    except Exception as e:
        print(url, "ERR", e)