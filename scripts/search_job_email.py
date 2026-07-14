import email
import imaplib
import json
from datetime import datetime, timedelta
from pathlib import Path

cfg = json.loads(Path("data/email_config.json").read_text(encoding="utf-8"))
pw = cfg["app_password"].replace(" ", "")
mail = imaplib.IMAP4_SSL("imap.gmail.com")
mail.login(cfg["email"], pw)
mail.select("INBOX")
since = (datetime.now() - timedelta(days=45)).strftime("%d-%b-%Y")

for term in ["greenhouse", "cobalt", "verification code", "thank you for applying"]:
    status, data = mail.uid("search", None, f'(SINCE {since} TEXT "{term}")')
    ids = data[0].split() if data and data[0] else []
    print(f"\n=== {term} ({len(ids)}) ===")
    for uid in ids[-5:]:
        st, msg_data = mail.uid("fetch", uid, "(RFC822)")
        msg = email.message_from_bytes(msg_data[0][1])
        print("Subject:", msg.get("Subject", ""))
        print("From:", msg.get("From", ""))
        print("Date:", msg.get("Date", ""))
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode(errors="replace")
                    if "code" in body.lower() or "cobalt" in body.lower():
                        print("Body snip:", body[:300].replace("\n", " "))
                    break

mail.logout()