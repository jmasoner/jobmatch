from playwright.sync_api import sync_playwright

url = "https://job-boards.greenhouse.io/cobaltio/jobs/8628845002"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(2000)

    loc = page.locator("#candidate-location")
    loc.click()
    for text in ["Milton", "Milton, FL", "Pensacola", "Florida"]:
        loc.fill(text)
        page.wait_for_timeout(1200)
        opts = page.locator("[class*='select__menu'] [class*='select__option']")
        print(text, "->", opts.count(), [opts.nth(i).inner_text() for i in range(min(opts.count(), 5))])

    browser.close()