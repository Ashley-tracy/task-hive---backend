import pytest
from pydantic import ValidationError

from app.config import Settings


def make(**kwargs):
    kwargs.setdefault("secret_key", "x" * 32)
    return Settings(_env_file=None, **kwargs)


@pytest.mark.parametrize(
    "given",
    ["postgresql://u:p@host:5432/db", "postgres://u:p@host:5432/db", "postgresql+psycopg://u:p@host:5432/db"],
)
def test_postgres_urls_use_the_psycopg_driver(given):
    assert make(database_url=given).database_url == "postgresql+psycopg://u:p@host:5432/db"


def test_sqlite_url_is_left_alone():
    assert make(database_url="sqlite:///./tasky.db").database_url == "sqlite:///./tasky.db"


def test_default_secret_is_rejected_for_postgres():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(_env_file=None, database_url="postgresql://u:p@host/db", secret_key="change-me")


def test_default_secret_is_allowed_for_local_sqlite():
    assert Settings(_env_file=None, database_url="sqlite://", secret_key="change-me").secret_key == "change-me"


def test_cors_origins_are_split_and_trailing_slashes_removed():
    s = make(cors_origins="https://app.vercel.app/, http://localhost:5173 ,")
    assert s.cors_origin_list == ["https://app.vercel.app", "http://localhost:5173"]


def test_cors_defaults_to_any_origin():
    assert make().cors_origin_list == ["*"]


def test_preflight_request_is_allowed(client):
    response = client.options(
        "/tasks",
        headers={
            "Origin": "https://task-hive-frontend-seven.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] in ("*", "https://task-hive-frontend-seven.vercel.app")
