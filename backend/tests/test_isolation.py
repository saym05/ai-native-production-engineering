"""The bootstrap probes never use the application engine or a live database."""

import os
import runpy
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from tests.isolation import check_connect, check_identity, recheck, require_target


def test_exported_development_url_is_rejected_before_app_start(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in list(os.environ):
        if key.upper().startswith(("TURAQ_", "PG")):
            monkeypatch.delenv(key)
    monkeypatch.setenv("TURAQ_DATABASE_URL", "postgresql+psycopg://turaq@localhost:55432/turaq")

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("The database must not be opened during unsafe bootstrap")

    monkeypatch.setattr("sqlalchemy.create_engine", forbidden)
    monkeypatch.setattr("psycopg.connect", forbidden)
    monkeypatch.setattr("alembic.command.upgrade", forbidden)
    with pytest.raises(pytest.UsageError, match="TURAQ_TEST_DATABASE_URL"):
        runpy.run_path(str(Path(__file__).with_name("conftest.py")))


_VALID = "postgresql+psycopg://turaq:dummy@127.0.0.1:55433/turaq_test"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "invalid",
        _VALID.replace("turaq_test", "turaq"),
        _VALID.replace("turaq_test", "production_test"),
        _VALID.replace("turaq_test", "turaq_test/other"),
        _VALID.replace("turaq_test", "turaq%5Ftest"),
        _VALID.replace("psycopg", "asyncpg"),
        _VALID.replace("turaq:", "postgres:"),
        _VALID.replace(":dummy", ""),
        _VALID.replace("dummy", "%00"),
        _VALID.replace("dummy", "ambiguous@host"),
        _VALID.replace("127.0.0.1", "production.invalid"),
        _VALID.replace("127.0.0.1", "localhost,production.invalid"),
        _VALID.replace(":55433", ""),
        _VALID.replace("55433", "invalid"),
        _VALID.replace("55433", "6432"),
        _VALID + "?host=production.invalid",
        _VALID + "?dbname=turaq",
        _VALID + "#fragment",
        _VALID + "\n",
    ],
)
def test_unsafe_url_fails_without_disclosing_input(raw: str) -> None:
    with pytest.raises(pytest.UsageError) as exc:
        require_target({"TURAQ_TEST_DATABASE_URL": raw})
    assert "dummy" not in str(exc.value)
    assert "://" not in str(exc.value)


@pytest.mark.parametrize(
    "extra",
    [
        {"TURAQ_DATABASE_URL": _VALID.removesuffix("_test")},
        {"TURAQ_DATABASE_URL": ""},
        {"turaq_database_url": "conflicting"},
        {"TURAQ_ENV": "prod"},
        {"PGHOSTADDR": "192.0.2.1"},
        {"PGSERVICE": "other"},
        {"PGDATABASE": "turaq"},
        {"PGOPTIONS": "-c search_path=other"},
    ],
)
def test_overrides_are_rejected(extra: dict[str, str]) -> None:
    with pytest.raises(pytest.UsageError):
        require_target({"TURAQ_TEST_DATABASE_URL": _VALID, **extra})


@pytest.mark.parametrize("authority", ["localhost:5432", "127.0.0.1:55432", "turaq-sbx-pg:5432"])
def test_explicit_targets(authority: str) -> None:
    raw = _VALID.replace("127.0.0.1:55433", authority)
    target = require_target({"TURAQ_TEST_DATABASE_URL": raw, "TURAQ_DATABASE_URL": raw})
    assert target.database == "turaq_test"


def test_no_implicit_target() -> None:
    with pytest.raises(pytest.UsageError):
        require_target({})


@pytest.mark.parametrize("override", [{"dbname": "turaq"}, {"hostaddr": "192.0.2.1"}])
def test_driver_overrides_are_rejected(override: dict[str, str]) -> None:
    target = require_target({"TURAQ_TEST_DATABASE_URL": _VALID})
    params = target.translate_connect_args(username="user", database="dbname")
    with pytest.raises(pytest.UsageError):
        check_connect(target, [], {**params, **override})


@pytest.mark.parametrize("identity", [("turaq", "turaq"), ("turaq_test", "other"), None])
def test_wrong_server_identity_blocks_checkout(identity: tuple[str, str] | None) -> None:
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = identity
    with pytest.raises(pytest.UsageError):
        check_identity(conn)
    cursor.execute.assert_called_once_with("SELECT current_database(), session_user")
    conn.rollback.assert_called_once()


def test_cleanup_rejects_a_changed_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TURAQ_TEST_DATABASE_URL", _VALID)
    monkeypatch.setenv("TURAQ_DATABASE_URL", _VALID)
    target = require_target(os.environ)
    engine = MagicMock(url=target.set(database="turaq"))
    with pytest.raises(pytest.UsageError):
        recheck(target, engine)
    engine.begin.assert_not_called()


def test_changed_environment_blocks_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    target = require_target({"TURAQ_TEST_DATABASE_URL": _VALID})
    monkeypatch.setenv("TURAQ_TEST_DATABASE_URL", _VALID)
    monkeypatch.setenv("TURAQ_DATABASE_URL", _VALID.removesuffix("_test"))
    with pytest.raises(pytest.UsageError):
        recheck(target, MagicMock(url=target))


def test_guard_is_wired_before_the_driver_and_disables_external_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Exercise the registered hooks without touching a database or polluting other tests.
    with patch.dict(
        os.environ,
        {"TURAQ_TEST_DATABASE_URL": _VALID, "TURAQ_EXTERNAL_APIS_ENABLED": "true"},
        clear=True,
    ):
        listeners = MagicMock()
        monkeypatch.setattr("tests.isolation.event.listen", listeners)
        runpy.run_path(str(Path(__file__).with_name("conftest.py")))
        assert os.environ["TURAQ_EXTERNAL_APIS_ENABLED"] == "false"
        assert os.environ["TURAQ_DATABASE_URL"] == _VALID
        hooks = {call.args[1]: call.args[2] for call in listeners.call_args_list}
        assert hooks["checkout"] is check_identity
        with pytest.raises(pytest.UsageError):
            hooks["do_connect"](None, None, [], {"dbname": "turaq"})
