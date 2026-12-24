from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import database_path


class Base(DeclarativeBase):
    pass


class Database:
    def __init__(self, path=None):
        path = path or database_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        database_url = URL.create(
            drivername="sqlite",
            database=str(path),
        )
        self.engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            future=True,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(dbapi_connection, _):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

    def create_tables(self):
        # Compatibility migration: the previous project version used users.email.
        # Rename it so existing local accounts remain available as login names.
        from sqlalchemy import inspect, text
        inspector = inspect(self.engine)
        if "users" in inspector.get_table_names():
            columns = {column["name"] for column in inspector.get_columns("users")}
            if "email" in columns and "username" not in columns:
                with self.engine.begin() as connection:
                    connection.execute(
                        text("ALTER TABLE users RENAME COLUMN email TO username")
                    )

        from app.infrastructure.models import (  # noqa: F401
            User, Role, Category, Course, Lesson, Enrollment,
            Quiz, Question, Answer, QuizAttempt, UserProgress
        )
        Base.metadata.create_all(self.engine)

    def close(self):
        self.engine.dispose()
