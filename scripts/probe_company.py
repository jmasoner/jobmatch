import re

import httpx
from bs4 import BeautifulSoup

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

for url in (
    "https://www.linkedin.com/company/tenex-ai",
    "https://jobs.ashbyhq.com/tenex",
):
    r = httpx.get(url, headers=headers, timeout=30, follow_redirects=True)
    print("\n===", url, r.status_code, "===")
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.find_all("a", href=True):
        text = a.get_text(" ", strip=True)
        href = a["href"]
        if any(k in href.lower() or k in text.lower() for k in ("enterprise", "ashby", "apply", "sales director")):
            print(text[:70], "->", href[:120])
    for dom in ("ashbyhq.com", "greenhouse.io", "lever.co"):
        for m in re.finditer(rf"https?://[^\s\"']+{re.escape(dom)}[^\s\"']*", r.text):
            print("found", m.group(0)[:180])