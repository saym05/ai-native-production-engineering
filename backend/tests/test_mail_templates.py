import re
from email import message_from_bytes

import pytest

from app.config import Settings, mail_problems
from app.mail_templates import WORDS, minutes, reset_mail

LINK = "https://turaq.kz/reset-password#token=abc_DEF-123"


@pytest.mark.parametrize("lang", ["ru", "kk", "en"])
def test_every_language_has_a_branded_html_mail_and_a_text_twin(lang: str) -> None:
    subject, text, html = reset_mail(lang, LINK, 30, "https://turaq.kz")
    assert subject == WORDS[lang].subject
    assert LINK in text and html.count(f'href="{LINK}"') == 2
    assert f'<html lang="{lang}">' in html and "TURAQ" in html
    assert "30" in text and "30" in html
    assert "<img" not in html and "http://" not in html  # nothing is fetched on opening


def test_a_link_is_escaped_in_the_html() -> None:
    _, _, html = reset_mail(
        "en", 'https://x.example/"><script>alert(1)</script>', 5, "https://x.example"
    )
    assert "<script>" not in html


def test_an_unknown_language_falls_back_to_english() -> None:
    assert reset_mail("de", LINK, 30, "https://turaq.kz")[0] == WORDS["en"].subject


@pytest.mark.parametrize(
    ("lang", "n", "words"),
    [
        ("ru", 1, "1 минуту"),
        ("ru", 2, "2 минуты"),
        ("ru", 11, "11 минут"),
        ("ru", 30, "30 минут"),
        ("ru", 21, "21 минуту"),
        ("kk", 30, "30 минут"),
        ("en", 1, "1 minute"),
        ("en", 30, "30 minutes"),
    ],
)
def test_minutes_agree_with_the_number(lang: str, n: int, words: str) -> None:
    assert minutes(lang, n) == words


def test_the_sent_message_is_multipart_with_both_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.integrations import mail

    sent: list[bytes] = []
    settings = Settings(smtp_host="smtp.provider.example", mail_from="Turaq <no-reply@turaq.kz>")
    monkeypatch.setattr(mail, "get_settings", lambda: settings)
    monkeypatch.setattr(mail, "_deliver", lambda message: sent.append(message.as_bytes()))
    subject, text, html = reset_mail("ru", LINK, 30, "https://turaq.kz")
    mail.send("reader@example.com", subject, text, html)
    parsed = message_from_bytes(sent[0])
    assert parsed.get_content_type() == "multipart/alternative"
    assert [p.get_content_type() for p in parsed.get_payload()] == ["text/plain", "text/html"]
    assert parsed["Date"] and re.search(r"@turaq\.kz>$", parsed["Message-ID"])


def test_a_production_setup_that_cannot_deliver_is_named() -> None:
    assert len(mail_problems(Settings())) == 3  # no host, .invalid sender, local public url
    local = Settings(
        smtp_host="mailpit",
        smtp_security="none",
        mail_from="Turaq <no-reply@turaq.kz>",
        public_url="https://turaq.kz",
    )
    assert any("local test inbox" in p for p in mail_problems(local))
    ready = Settings(
        smtp_host="smtp.provider.example",
        mail_from="Turaq <no-reply@turaq.kz>",
        public_url="https://turaq.kz",
    )
    assert mail_problems(ready) == []
