import re
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

job_id = 4385078417
url = f"https://www.linkedin.com/jobs/view/{job_id}/"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(3000)

    title = page.locator(".top-card-layout__title, .topcard__title").first.inner_text(timeout=5000)
    company = page.locator(".topcard__org-name-link, .top-card-layout__company-name").first.inner_text(timeout=5000)
    desc_el = page.locator(".description__text, .show-more-less-html__markup").first
    desc = desc_el.inner_text(timeout=5000) if desc_el.count() else ""

    apply_url = None
    apply_btn = page.get_by_role("link", name=re.compile(r"Apply", re.I))
    if not apply_btn.count():
        apply_btn = page.locator("a.jobs-apply-button, a[data-tracking-control-name*='apply']")
    if apply_btn.count():
        href = apply_btn.first.get_attribute("href")
        print("apply href attr:", href)
        apply_btn.first.click()
        page.wait_for_timeout(2000)
        print("after click url:", page.url)
        apply_url = page.url

    html = page.content()
    for m in re.finditer(r"https://www\.linkedin\.com/redir/redirect\?url=([^&\"']+)", html):
        print("redir", unquote(m.group(1))[:200])

    print("title:", title)
    print("company:", company)
    print("desc len:", len(desc))
    print("desc preview:", desc[:400])
    browser.close()