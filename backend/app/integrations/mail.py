"""Outgoing mail over SMTP, which every mail provider speaks.

The same rules as the HTTP clients: a timeout, retries with backoff and a circuit breaker.
"""

import logging
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

from app.config import get_settings
from app.integrations.resilience import CircuitBreaker, ExternalUnavailable, RetryPolicy

log = logging.getLogger("turaq.integrations")

TIMEOUT_S = 10.0
retry = RetryPolicy()
breaker = CircuitBreaker()
sleep = time.sleep


class MailUnavailable(ExternalUnavailable):
    """No mail server is configured, or it cannot be reached."""


def _deliver(message: EmailMessage) -> None:
    s = get_settings()
    context = ssl.create_default_context()
    if s.smtp_security == "tls":
        server: smtplib.SMTP = smtplib.SMTP_SSL(
            s.smtp_host, s.smtp_port, timeout=TIMEOUT_S, context=context
        )
    else:
        server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=TIMEOUT_S)
    with server:
        if s.smtp_security == "starttls":
            server.starttls(context=context)
        if s.smtp_username:
            server.login(s.smtp_username, s.smtp_password)
        server.send_message(message)


def send(to: str, subject: str, body: str, html: str | None = None) -> None:
    """Send one message: plain text, and an HTML twin when `html` is given."""
    s = get_settings()
    if not s.smtp_host:
        raise MailUnavailable("smtp: not configured")
    if not breaker.allow():
        raise MailUnavailable("smtp: circuit open")
    message = EmailMessage()
    message["From"] = s.mail_from
    message["To"] = to
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=False)
    # A message id on the sender's own domain, which spam filters like better than a random host.
    message["Message-ID"] = make_msgid(domain=parseaddr(s.mail_from)[1].rpartition("@")[2] or None)
    message.set_content(body)
    if html is not None:
        message.add_alternative(html, subtype="html")
    for attempt in range(retry.attempts):
        try:
            _deliver(message)
        except (OSError, smtplib.SMTPException) as exc:
            # The exception text can quote the address, so only its type is logged.
            log.warning("smtp attempt %d failed: %s", attempt + 1, type(exc).__name__)
            last = type(exc).__name__
            if attempt + 1 < retry.attempts:
                sleep(retry.delay(attempt))
        else:
            breaker.record_success()
            return
    breaker.record_failure()
    raise MailUnavailable(f"smtp: {last}")
