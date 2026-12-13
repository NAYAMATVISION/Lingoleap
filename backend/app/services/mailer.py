"""Send a plain-text email over SMTP. With no SMTP_HOST (local dev) the message is only written to the log."""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

log = logging.getLogger("lingoleap.mail")


def send(to: str, subject: str, body: str) -> bool:
    if not settings.smtp_host:
        log.warning("SMTP not configured. Email to %s | %s\n%s", to, subject, body)
        return False
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.mail_from, to, subject
    msg.set_content(body)
    try:
        ssl = settings.smtp_port == 465                      # 465 = TLS from the start, 587 = upgrade with STARTTLS
        with (smtplib.SMTP_SSL if ssl else smtplib.SMTP)(settings.smtp_host, settings.smtp_port, timeout=10) as s:
            if not ssl:
                s.starttls()
            if settings.smtp_user:
                s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)
        return True
    except Exception:  # never break the request because mail is down; the user can ask again
        log.exception("Could not send email to %s", to)
        return False
