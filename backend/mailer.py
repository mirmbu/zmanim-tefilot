"""שליחת מייל. אם לא הוגדר SMTP - הקישור מודפס לטרמינל (מצב פיתוח).

משתני סביבה: SMTP_HOST, SMTP_PORT (587), SMTP_USER, SMTP_PASSWORD, SMTP_FROM
"""
import os
import smtplib
from email.message import EmailMessage


def send_email(to, subject, body):
    """שולח מייל דרך SMTP (לפי משתני הסביבה). אם SMTP_HOST לא מוגדר - מדפיס את המייל לטרמינל
    במקום לשלוח (מצב פיתוח), ומחזיר False. מחזיר True אחרי שליחה אמיתית.
    """
    host = os.environ.get("SMTP_HOST")
    if not host:
        print("\n===== מייל (SMTP לא מוגדר - מוצג כאן במקום להישלח) =====")
        print(f"אל: {to}\nנושא: {subject}\n\n{body}\n=====================================================\n")
        return False
    msg = EmailMessage()
    msg["To"], msg["Subject"] = to, subject
    msg["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USER", "noreply@localhost"))
    msg.set_content(body)
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=20) as s:
        s.starttls()
        if os.environ.get("SMTP_USER"):
            s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        s.send_message(msg)
    return True
