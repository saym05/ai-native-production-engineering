import logging
import re
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.db import get_engine
from app.integrations import mail
from app.mail_templates import WORDS
from app.models import PasswordReset
from app.routers import password
from tests.conftest import auth_headers

REQUEST = "/api/v1/auth/password-reset/request"
CONFIRM = "/api/v1/auth/password-reset/confirm"
EMAIL = "forgetful@example.com"


class Outbox:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []
        self.html: list[str] = []

    def send(self, to: str, subject: str, body: str, html: str | None = None) -> None:
        self.sent.append((to, subject, body))
        self.html.append(html or "")

    def token(self, index: int = -1) -> str:
        match = re.search(r"/reset-password#token=([\w-]+)", self.sent[index][2])
        assert match, "no link in the mail"
        return match.group(1)


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> Outbox:
    box = Outbox()
    monkeypatch.setattr(mail, "send", box.send)
    password.limiter.reset()
    return box


def ask(client: TestClient, email: str = EMAIL, lang: str = "en") -> int:
    r = client.post(REQUEST, json={"email": email, "lang": lang})
    return r.status_code


def confirm(client: TestClient, token: str, new: str = "a-brand-new-password") -> int:
    return client.post(CONFIRM, json={"token": token, "password": new}).status_code


def login(client: TestClient, secret: str) -> int:
    return client.post("/api/v1/auth/login", json={"email": EMAIL, "password": secret}).status_code


def test_reset_changes_the_password_and_ends_old_sessions(
    client: TestClient, outbox: Outbox
) -> None:
    old = auth_headers(client, EMAIL, "renter")
    assert ask(client) == 202
    assert [to for to, _, _ in outbox.sent] == [EMAIL]

    assert confirm(client, outbox.token()) == 204

    assert client.get("/api/v1/me", headers=old).status_code == 401
    assert login(client, "long-enough-pass") == 401
    assert login(client, "a-brand-new-password") == 200
    fresh = client.post(
        "/api/v1/auth/login", json={"email": EMAIL, "password": "a-brand-new-password"}
    ).json()["access_token"]
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {fresh}"})
    assert me.status_code == 200


def test_a_link_works_once_and_an_older_one_dies_with_it(
    client: TestClient, outbox: Outbox
) -> None:
    auth_headers(client, EMAIL, "renter")
    ask(client)
    ask(client)
    first, second = outbox.token(0), outbox.token(1)

    assert confirm(client, second) == 204
    assert confirm(client, second) == 400
    assert confirm(client, first) == 400


def test_an_expired_or_made_up_link_is_refused(client: TestClient, outbox: Outbox) -> None:
    auth_headers(client, EMAIL, "renter")
    ask(client)
    with get_engine().begin() as conn:
        conn.execute(
            text("UPDATE password_resets SET expires_at = :then"),
            {"then": datetime.now(UTC) - timedelta(minutes=1)},
        )
    assert confirm(client, outbox.token()) == 400
    assert confirm(client, "x" * 43) == 400


def test_a_short_password_is_refused_and_the_link_stays_usable(
    client: TestClient, outbox: Outbox
) -> None:
    auth_headers(client, EMAIL, "renter")
    ask(client)
    assert confirm(client, outbox.token(), "short") == 422
    assert confirm(client, outbox.token()) == 204


def test_an_unknown_address_gets_the_same_answer_and_no_mail(
    client: TestClient, outbox: Outbox
) -> None:
    auth_headers(client, EMAIL, "renter")
    known = client.post(REQUEST, json={"email": EMAIL})
    unknown = client.post(REQUEST, json={"email": "nobody@example.com"})
    assert (known.status_code, known.content) == (unknown.status_code, unknown.content)
    assert len(outbox.sent) == 1


def test_only_the_hash_of_a_token_is_stored(client: TestClient, outbox: Outbox) -> None:
    auth_headers(client, EMAIL, "renter")
    ask(client)
    with get_engine().connect() as conn:
        stored = conn.scalar(select(PasswordReset.token_hash))
    assert stored and stored != outbox.token() and len(stored) == 64


def test_one_account_gets_at_most_three_links_an_hour(client: TestClient, outbox: Outbox) -> None:
    auth_headers(client, EMAIL, "renter")
    assert [ask(client) for _ in range(5)] == [202] * 5
    assert len(outbox.sent) == 3


def test_requests_are_limited_for_everyone_together(client: TestClient, outbox: Outbox) -> None:
    codes = [ask(client, f"n{i}@example.com") for i in range(password.limiter.per_minute + 1)]
    assert codes[-1] == 429 and set(codes[:-1]) == {202}


@pytest.mark.parametrize("lang", ["ru", "kk", "en"])
def test_the_mail_is_in_the_readers_language(client: TestClient, outbox: Outbox, lang: str) -> None:
    auth_headers(client, EMAIL, "renter")
    ask(client, lang=lang)
    subject = outbox.sent[0][1]
    assert subject == WORDS[lang].subject
    assert "<html" in outbox.html[0]


def test_a_mail_failure_is_not_shown_and_logs_no_address_or_token(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    password.limiter.reset()
    sent: list[str] = []

    def broken(to: str, subject: str, body: str, html: str | None = None) -> None:
        sent.append(body)
        raise mail.MailUnavailable("smtp: ConnectionRefusedError")

    monkeypatch.setattr(mail, "send", broken)
    auth_headers(client, EMAIL, "renter")
    with caplog.at_level(logging.DEBUG, logger="turaq"):
        assert ask(client) == 202
    assert "not sent" in caplog.text
    assert EMAIL not in caplog.text
    assert sent[0].split("#token=")[1].split()[0] not in caplog.text
