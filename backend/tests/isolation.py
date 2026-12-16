"""Fail closed before importing the app, connecting, migrating or cleaning up."""

import os
import re
from collections.abc import Mapping

import pytest
from psycopg import Connection
from sqlalchemy import event
from sqlalchemy.engine import URL, Engine, make_url

_ERROR = (
    "Refusing destructive tests. Set TURAQ_TEST_DATABASE_URL to an explicit, disposable "
    "local turaq_test database. Remove conflicting application or PostgreSQL settings."
)
# Require a single unambiguous authority. No socket paths, query overrides, service names,
# alternate drivers or implicit ports. Reserved characters in passwords must be percent encoded.
_TARGET = re.compile(
    r"postgresql\+psycopg://turaq:(?:[a-zA-Z0-9._~-]|%[a-fA-F0-9]{2})+@"
    r"(?:(?:localhost|127\.0\.0\.1):(?:5432|55432|55433)|turaq-sbx-pg:5432)/turaq_test"
)
_SETTINGS = {"TURAQ_TEST_DATABASE_URL", "TURAQ_DATABASE_URL", "TURAQ_ENV"}
_OVERRIDES = {
    "PGSERVICE",
    "PGSERVICEFILE",
    "PGHOST",
    "PGHOSTADDR",
    "PGPORT",
    "PGDATABASE",
    "PGUSER",
    "PGOPTIONS",
}


def require_target(env: Mapping[str, str]) -> URL:
    # Pydantic settings are case insensitive, while os.environ on Unix is not.
    if any(k.upper() in _OVERRIDES or (k.upper() in _SETTINGS and k != k.upper()) for k in env):
        raise pytest.UsageError(_ERROR)
    raw = env.get("TURAQ_TEST_DATABASE_URL", "")
    if (
        env.get("TURAQ_ENV", "local") not in {"local", "test"}
        or env.get("TURAQ_DATABASE_URL", raw) != raw
        or not _TARGET.fullmatch(raw)
        or "%00" in raw
    ):
        raise pytest.UsageError(_ERROR)
    return make_url(raw)


def check_connect(target: URL, args: object, params: Mapping[str, object]) -> None:
    """Check the effective driver arguments, including SQLAlchemy connect_args overrides."""
    expected = target.translate_connect_args(username="user", database="dbname")
    if target.host == "localhost":
        expected["hostaddr"] = "127.0.0.1"
    if (
        args
        or params.keys() - expected.keys() - {"context"}
        or any(params.get(k) != v for k, v in expected.items())
        or _OVERRIDES.intersection(os.environ)
    ):
        raise pytest.UsageError(_ERROR)


def check_identity(connection: Connection[tuple[object, ...]], *_: object) -> None:
    """Verify the server's identity on every checkout, including pooled cleanup connections."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database(), session_user")
            if cursor.fetchone() != ("turaq_test", "turaq"):
                raise pytest.UsageError(_ERROR)
    finally:
        connection.rollback()


def install_guard() -> URL:
    target = require_target(os.environ)
    os.environ["TURAQ_DATABASE_URL"] = os.environ["TURAQ_TEST_DATABASE_URL"]

    def before_connect(
        dialect: object, record: object, args: object, params: dict[str, object]
    ) -> None:
        if target.host == "localhost":
            # SQLAlchemy reuses these parameters on subsequent pool connections.
            params.setdefault("hostaddr", "127.0.0.1")
        check_connect(target, args, params)

    # Alembic and the concurrency tests build their own engines.
    event.listen(Engine, "do_connect", before_connect)
    event.listen(Engine, "checkout", check_identity)
    return target


def recheck(target: URL, engine: Engine) -> None:
    if require_target(os.environ) != target or engine.url != target:
        raise pytest.UsageError(_ERROR)
