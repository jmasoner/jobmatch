import email
import imaplib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

cfg = json.loads(Path("data/email_config.json").read_text(encoding="utf-8"))
pw = cfg["app_password"].replace(" ", "")
mail = imaplib.IMAP4_SSL("imap.gmail.com")
mail.login(cfg["email"], pw)
mail.select("INBOX")
since = (datetime.now() - timedelta(days=14)).strftime("%d-%b-%Y")
status, data = mail.uid("search", None, f'(SINCE {since} FROM "greenhouse" SUBJECT "Cobalt")')
ids = data[0].split() if data and data[0] else []
for uid in reversed(ids):
    st, msg_data = mail.uid("fetch", uid, "(RFC822)")
    msg = email.message_from_bytes(msg_data[0][1])
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() in ("text/plain", "text/html"):
                payload = part.get_payload(decode=True)
                if payload:
                    body += payload.decode(errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body = payload.decode(errors="replace")
    codes = re.findall(r"\b[A-Za-z0-9]{8}\b", body)
    print("Subject:", msg.get("Subject"))
    print("Date:", msg.get("Date"))
    print("Codes found:", codes[:5])
    print("Body snip:", re.sub(r"\s+", " ", body)[:500])
mail.logout()