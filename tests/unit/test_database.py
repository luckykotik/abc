from sqlalchemy import text
from app.core.database import Database


def test_database_connection(tmp_path):
    db = Database(tmp_path / "test.sqlite3")
    with db.engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1
    db.close()
