"""
Greenhouse application automation — personal use for John Masoner / JobMatch.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
PROFILE_PATH = BASE / "data" / "master_profile.json"
EXPORTS = BASE / "exports"

CYBER_ORGS = (
    "Abundant IOT, Teksetra (BLM Technologies), BullsEye Telecom, Four G Networks, "
    "AI Kinetic Business Response, EarthLink Internet, Network Services Inc."
)


def load_profile() -> dict:
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return json.load(f)


def find_resume(explicit: str | None = None) -> Path:
    if explicit:
        path = Path(explicit)
        if path.exists():
            return path
        raise FileNotFoundError(f"Resume not found: {explicit}")

    for pattern in [
        "*Cobalt*cobaltio*.pdf",
        "*Cobalt*.pdf",
        "*Cobalt*cobaltio*.docx",
        "*Cobalt*.docx",
        "*.pdf",
        "*.docx",
    ]:
        hits = sorted(EXPORTS.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        hits = [h for h in hits if "Cover_Letter" not in h.name and "application" not in h.name.lower()]
        if hits:
            return hits[0]
    raise FileNotFoundError("No resume in exports/")


def open_select(page, label_fragment: str) -> None:
    label = page.locator("label", has_text=label_fragment).first
    field = label.locator("xpath=ancestor::div[contains(@class,'field')][1]")
    field.locator("[class*='select__control']").first.click()


def pick_select(page, label_fragment: str, option: str) -> None:
    open_select(page, label_fragment)
    page.wait_for_timeout(500)
    menu = page.locator("[class*='select__menu']").last
    menu.get_by_text(option, exact=True).click()
    page.wait_for_timeout(300)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--submit", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--linkedin", default="https://www.linkedin.com/in/john-masoner")
    parser.add_argument("--ote", default="$325,000")
    parser.add_argument("--verification-code", default="", help="8-char code from Greenhouse email")
    parser.add_argument("--resume", default="", help="Path to resume PDF/DOCX (defaults to latest export)")
    args = parser.parse_args()

    profile = load_profile()
    contact = profile["contact"]
    resume = find_resume(args.resume or None)
    first, *rest = contact["name"]["value"].split(" ", 1)
    last = rest[0] if rest else ""

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=args.headless, slow_mo=80)
        page = browser.new_page()
        page.set_default_timeout(30000)

        print(f"Opening {args.url}")
        page.goto(args.url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(2500)

        page.get_by_text("Apply for this job").first.scroll_into_view_if_needed()

        page.locator("#first_name").fill(first)
        page.locator("#last_name").fill(last)
        page.locator("#email").fill(contact["email"]["value"])

        country = page.locator("#country")
        country.scroll_into_view_if_needed()
        country.click()
        country.fill("United States")
        page.wait_for_timeout(600)
        page.locator("[class*='select__menu']").last.get_by_text("United States +1", exact=True).click()
        page.wait_for_timeout(400)

        phone = page.locator("#phone")
        phone.scroll_into_view_if_needed()
        try:
            page.locator(".iti__selected-country").click(timeout=5000)
            page.locator(".iti__country-list .iti__country", has_text="United States").first.click()
        except Exception:
            pass
        phone.fill("3605134238")

        loc = page.locator("#candidate-location")
        loc.scroll_into_view_if_needed()
        loc.click()
        loc.fill("Milton, FL")
        page.wait_for_timeout(1000)
        page.locator("[class*='select__menu']").last.get_by_text(
            "Milton, Florida, United States", exact=True
        ).click()

        # Resume
        page.locator("input[type='file']").first.set_input_files(str(resume.resolve()))
        print(f"Attached: {resume.name}")
        page.wait_for_timeout(1500)

        page.locator("#question_37265715002").fill(args.linkedin)
        page.locator("#question_37265717002").fill("Job board / online search")
        pick_select(page, "Cybersecurity Sales", "Yes")
        page.locator("#question_37265719002").fill(CYBER_ORGS)
        pick_select(page, "San Francisco", "No")
        pick_select(page, "Where are located", "Florida")
        page.locator("#question_37265722002").fill(args.ote)
        pick_select(page, "work authorization", "No")
        pick_select(page, "falsifying", "I acknowledge")

        # Voluntary EEO — skip if not required (not marked with *)

        shot = EXPORTS / "cobalt_apply_filled.png"
        page.screenshot(path=str(shot), full_page=True)
        print(f"Screenshot: {shot}")

        if args.submit:
            btn = page.get_by_role("button", name="Submit application")
            btn.scroll_into_view_if_needed()
            btn.click()
            page.wait_for_timeout(5000)

            if page.get_by_text("verification code was sent", exact=False).count():
                if not args.verification_code:
                    print(
                        "EMAIL VERIFICATION REQUIRED: Greenhouse sent an 8-character code to "
                        f"{contact['email']['value']}. Re-run with --verification-code XXXXXXXX"
                    )
                    (EXPORTS / "cobalt_pending_verification.txt").write_text(
                        f"pending=true\nemail={contact['email']['value']}\nurl={args.url}\n",
                        encoding="utf-8",
                    )
                    page.screenshot(path=str(EXPORTS / "cobalt_apply_needs_code.png"), full_page=True)
                    browser.close()
                    return 2

                code_input = page.locator("input").filter(
                    has=page.locator("xpath=ancestor::*[contains(.,'Security code')]")
                )
                if not code_input.count():
                    code_input = page.get_by_label("Security code")
                if not code_input.count():
                    code_input = page.locator("input[placeholder*='code' i], input[name*='code' i]")
                code_input.first.fill(args.verification_code.strip())
                page.wait_for_timeout(500)
                page.get_by_role("button", name="Submit application").click()
                page.wait_for_timeout(8000)

            page.wait_for_timeout(2000)
            page.screenshot(path=str(EXPORTS / "cobalt_apply_submitted.png"), full_page=True)
            body = page.inner_text("body").lower()
            err_els = page.locator("[class*='field-error'], [class*='error-message'], .helper-text--error")
            errors = err_els.count()
            if errors:
                for i in range(min(errors, 10)):
                    try:
                        print("VALIDATION:", err_els.nth(i).inner_text())
                    except Exception:
                        pass
            success_phrases = (
                "thank you for applying",
                "thank you for your application",
                "application has been received",
                "your application has been submitted",
            )
            if any(p in body for p in success_phrases):
                print("SUCCESS: Greenhouse confirmation detected.")
                (EXPORTS / "cobalt_application_status.txt").write_text(
                    "status=submitted\nurl=" + args.url + "\n", encoding="utf-8"
                )
            elif errors:
                print(f"FAILED: Form validation errors detected ({errors}). See cobalt_apply_submitted.png")
                return 1
            elif btn.is_visible():
                print("FAILED: Submit button still visible — application likely not submitted.")
                return 1
            else:
                print("UNCERTAIN: No confirmation text — check cobalt_apply_submitted.png and your email.")
        else:
            print("Filled (not submitted). Re-run with --submit to submit.")

        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())