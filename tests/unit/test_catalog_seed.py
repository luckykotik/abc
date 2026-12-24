from sqlalchemy import func, select

from app.core.database import Database
from app.infrastructure.models import Course, Lesson, Quiz
from app.infrastructure.seed import seed_database


def test_seed_creates_learning_content(tmp_path):
    db = Database(tmp_path / "catalog.sqlite3")
    db.create_tables()
    seed_database(db.session_factory)

    with db.session_factory() as session:
        course_count = session.scalar(select(func.count(Course.id)))
        lesson_count = session.scalar(select(func.count(Lesson.id)))
        quiz_count = session.scalar(select(func.count(Quiz.id)))

    assert course_count >= 1
    assert lesson_count >= 1
    assert quiz_count >= 1
    db.close()
