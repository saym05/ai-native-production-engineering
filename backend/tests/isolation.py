"""The suite empties every table after each test, so it must only ever run on the test database."""

from sqlalchemy.engine import make_url


class NotATestDatabase(RuntimeError):
    pass


def require_test_database(url: str) -> None:
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise NotATestDatabase(
            f"Refusing to run the tests on database {name!r}: the suite truncates every table. "
            "Point TURAQ_DATABASE_URL at a database whose name ends in _test (turaq_test)."
        )
