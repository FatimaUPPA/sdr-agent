def send_email(to_address, subject, body):
    from pathlib import Path
    from datetime import datetime
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path("emails_sent") / f"{ts}_{to_address.replace('@','_at_')}.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text(f"To: {to_address}\nSubject: {subject}\n\n{body}")
    print(f"[MOCK] Email archived to {out}")
    return True
