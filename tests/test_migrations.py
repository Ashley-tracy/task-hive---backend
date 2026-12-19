from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.config import settings

ROOT = Path(__file__).resolve().parent.parent
FIRST_REVISION = "92809d1cd5d0"


def alembic_config() -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    return cfg


def test_migrations_run_on_an_empty_database(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    command.upgrade(alembic_config(), "head")
    with create_engine(url).connect() as conn:
        tables = {row[0] for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
    assert {"users", "tasks"} <= tables


def test_auth_provider_migration_works_when_users_already_exist(tmp_path, monkeypatch):
    """Regression: adding a NOT NULL column without a default failed on a database with users."""
    url = f"sqlite:///{tmp_path / 'existing.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    cfg = alembic_config()
    command.upgrade(cfg, FIRST_REVISION)

    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO users (name, email, password_hash) VALUES ('Old User', 'old@example.com', 'x')")
        )

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT auth_provider FROM users")).scalar() == "local"
