import smtplib
from email.message import EmailMessage
from typing import Any

import pytest

from app.config import Settings
from app.integrations import mail


class FakeSmtp:
    log: list[str] = []
    failures = 0

    def __init__(self, host: str, port: int, timeout: float, **kwargs: Any) -> None:
        assert timeout > 0
        FakeSmtp.log.append(f"connect {host}:{port}")
        if FakeSmtp.failures:
            FakeSmtp.failures -= 1
            raise ConnectionRefusedError

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *args: object) -> None:
        pass

    def starttls(self, **kwargs: object) -> None:
        FakeSmtp.log.append("starttls")

    def login(self, user: str, password: str) -> None:
        FakeSmtp.log.append("login")

    def send_message(self, message: EmailMessage) -> None:
        FakeSmtp.log.append(f"send {message['Subject']}")


@pytest.fixture(autouse=True)
def fake(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeSmtp.log, FakeSmtp.failures = [], 0
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    monkeypatch.setattr(mail, "breaker", mail.CircuitBreaker())
    monkeypatch.setattr(mail, "sleep", lambda _: None)


def configure(monkeypatch: pytest.MonkeyPatch, **values: Any) -> None:
    settings = Settings(**values)
    monkeypatch.setattr(mail, "get_settings", lambda: settings)


def test_sends_over_starttls_with_login(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, smtp_host="mail.test", smtp_username="u", smtp_password="p")
    mail.send("a@example.com", "Hi", "Body")
    assert FakeSmtp.log == ["connect mail.test:587", "starttls", "login", "send Hi"]


def test_retries_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, smtp_host="mail.test", smtp_security="none")
    FakeSmtp.failures = 2
    mail.send("a@example.com", "Hi", "Body")
    assert FakeSmtp.log[-1] == "send Hi"


def test_opens_the_breaker_after_repeated_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, smtp_host="mail.test", smtp_security="none")
    FakeSmtp.failures = 100
    for _ in range(mail.breaker.failure_threshold):
        with pytest.raises(mail.MailUnavailable):
            mail.send("a@example.com", "Hi", "Body")
    before = len(FakeSmtp.log)
    with pytest.raises(mail.MailUnavailable):
        mail.send("a@example.com", "Hi", "Body")
    assert len(FakeSmtp.log) == before


def test_says_so_when_no_server_is_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, smtp_host="")
    with pytest.raises(mail.MailUnavailable, match="not configured"):
        mail.send("a@example.com", "Hi", "Body")
    assert FakeSmtp.log == []
