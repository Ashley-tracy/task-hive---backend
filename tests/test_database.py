import pytest

from app.database import get_db


def test_get_db_yields_and_closes_session(monkeypatch):
    closed = {"called": False}

    class DummySession:
        def close(self):
            closed["called"] = True

    monkeypatch.setattr("app.database.SessionLocal", lambda: DummySession())

    gen = get_db()
    session = next(gen)
    assert isinstance(session, DummySession)

    with pytest.raises(StopIteration):
        next(gen)

    assert closed["called"] is True
