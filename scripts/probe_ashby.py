import re

import httpx

html = httpx.get("https://jobs.ashbyhq.com/tenex", headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
for m in re.finditer(r'"id":"([a-f0-9-]{36})".*?"title":"((?:\\.|[^"\\])*)"', html):
    title = m.group(2).encode("utf-8").decode("unicode_escape")
    print(m.group(1), "|", title)