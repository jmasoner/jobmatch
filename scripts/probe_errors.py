from playwright.sync_api import sync_playwright
from greenhouse_apply import CYBER_ORGS, find_resume, load_profile

url = "https://job-boards.greenhouse.io/cobaltio/jobs/8628845002"
profile = load_profile()
contact = profile["contact"]
resume = find_resume()
first, *rest = contact["name"]["value"].split(" ", 1)
last = rest[0] if rest else ""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(2500)

    page.locator("#first_name").fill(first)
    page.locator("#last_name").fill(last)
    page.locator("#email").fill(contact["email"]["value"])
    page.locator("#country").click()
    page.locator("#country").fill("United States")
    page.wait_for_timeout(600)
    page.locator("[class*='select__menu']").last.get_by_text("United States +1", exact=True).click()
    page.locator("#phone").fill("3605134238")
    page.locator("#candidate-location").fill("Milton, Florida")
    page.locator("input[type='file']").first.set_input_files(str(resume.resolve()))
    page.wait_for_timeout(1500)

    page.get_by_role("button", name="Submit application").click()
    page.wait_for_timeout(3000)

    for el in page.locator("[class*='error'], .error, [aria-invalid='true']").all():
        try:
            print("ERR:", el.inner_text()[:120])
        except Exception:
            print("ERR elem", el.evaluate("e => e.outerHTML")[:200])

    labels = page.locator("label").all()
    for lb in labels:
        t = lb.inner_text()
        if "*" in t:
            field = lb.locator("xpath=following::*[self::input or self::textarea][1]")
            if field.count():
                val = field.first.input_value() if field.first.evaluate("e => e.tagName") != "TEXTAREA" else field.first.input_value()
                print("REQ", t[:60], "=>", repr(val)[:80])

    browser.close()