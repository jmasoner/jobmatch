"""Debug post-submit state."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))

from greenhouse_apply import main
from playwright.sync_api import sync_playwright
from greenhouse_apply import load_profile, find_resume, pick_select, CYBER_ORGS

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
    loc = page.locator("#candidate-location")
    loc.click()
    loc.fill("Milton, FL")
    page.wait_for_timeout(1000)
    page.locator("[class*='select__menu']").last.get_by_text("Milton, Florida, United States", exact=True).click()
    page.locator("input[type='file']").first.set_input_files(str(resume.resolve()))
    page.wait_for_timeout(1500)
    page.locator("#question_37265715002").fill("https://www.linkedin.com/in/john-masoner")
    page.locator("#question_37265717002").fill("Job board / online search")
    pick_select(page, "Cybersecurity Sales", "Yes")
    page.locator("#question_37265719002").fill(CYBER_ORGS)
    pick_select(page, "San Francisco", "No")
    pick_select(page, "Where are located", "Florida")
    page.locator("#question_37265722002").fill("$325,000")
    pick_select(page, "work authorization", "No")
    pick_select(page, "falsifying", "I acknowledge")

    page.get_by_role("button", name="Submit application").click()
    page.wait_for_timeout(10000)
    print("URL:", page.url)
    body = page.inner_text("body")
    print("BODY SNIP:", body[-1500:])
    print("submit visible", page.get_by_role("button", name="Submit application").is_visible())
    page.screenshot(path="exports/debug_submit.png", full_page=True)
    browser.close()