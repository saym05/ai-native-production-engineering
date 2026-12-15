"""Send one message through the configured mail server and say plainly what happened.

    uv run python -m scripts.send_test_mail you@your-domain.example [ru|kk|en]

Unlike the password-reset route, which must never reveal whether an address has an account, this
command shows every error, so it is the way to find out whether real delivery works. It sends the
real recovery mail with a link that does not work. Nothing secret is printed.
"""

import smtplib
import sys
from email.message import EmailMessage

from app.config import get_settings, mail_problems
from app.integrations.mail import _deliver
from app.mail_templates import reset_mail


def main(argv: list[str]) -> int:
    if len(argv) < 2 or "@" not in argv[1]:
        print(__doc__)
        return 2
    to, lang = argv[1], argv[2] if len(argv) > 2 else "en"
    s = get_settings()
    print(
        f"server    {s.smtp_host or '(none)'}:{s.smtp_port} {s.smtp_security}, "
        f"login {'yes' if s.smtp_username else 'no'}"
    )
    print(f"sender    {s.mail_from}")
    print(f"link base {s.public_url}")
    for problem in mail_problems(s):
        print(f"PROBLEM   {problem}")
    if not s.smtp_host:
        return 1
    site = s.public_url.rstrip("/")
    subject, text, html = reset_mail(
        lang,
        f"{site}/reset-password#token=this-test-link-does-not-work",
        s.password_reset_minutes,
        site,
    )
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = s.mail_from, to, f"[test] {subject}"
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    try:
        _deliver(message)
    except (OSError, smtplib.SMTPException) as exc:
        print(f"FAILED    {type(exc).__name__}: {exc}")
        return 1
    if any("local test inbox" in p for p in mail_problems(s)):
        print("ACCEPTED  by a local test inbox. This proves nothing about real delivery.")
        return 1
    print(f"ACCEPTED  the server took the message for {to}. Now check that it is in the inbox.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
