import pytest

from tests.isolation import NotATestDatabase, require_test_database


@pytest.mark.parametrize("name", ["turaq", "postgres", "turaq_prod", "test_turaq", ""])
def test_a_database_that_is_not_a_test_database_is_refused(name: str) -> None:
    with pytest.raises(NotATestDatabase):
        require_test_database(f"postgresql+psycopg://turaq:x@localhost:5432/{name}")


@pytest.mark.parametrize("name", ["turaq_test", "turaq_ci_test"])
def test_a_test_database_is_accepted(name: str) -> None:
    require_test_database(f"postgresql+psycopg://turaq:x@localhost:5432/{name}")


def test_the_database_this_run_uses_is_a_test_database() -> None:
    from app.config import get_settings

    require_test_database(get_settings().database_url)
