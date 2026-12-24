from app.core.database import Database
from app.infrastructure.seed import seed_database
from app.application.services import AuthService, LearningService


def test_register_login_and_course_progress(tmp_path):
    db = Database(tmp_path / "test.sqlite3")
    db.create_tables()
    seed_database(db.session_factory)

    auth = AuthService(db.session_factory)
    user = auth.register("Тестовый Пользователь", "testuser", "strong-pass-123")
    assert auth.login("testuser", "strong-pass-123").id == user.id

    learning = LearningService(db.session_factory)
    courses = learning.list_courses()
    assert courses

    course = courses[0]
    assert learning.course_progress(user.id, course.id) == 0
    learning.complete_lesson(user.id, course.lessons[0].id)
    assert learning.course_progress(user.id, course.id) > 0
    db.close()


def test_quiz_pass_marks_lesson_complete(tmp_path):
    from sqlalchemy import select
    from app.infrastructure.models import Course, Lesson, Quiz, Answer

    db = Database(tmp_path / "quiz.sqlite3")
    db.create_tables()
    seed_database(db.session_factory)
    user = AuthService(db.session_factory).register("Тест", "quizuser", "strong-pass-123")
    learning = LearningService(db.session_factory)

    with db.session_factory() as session:
        course = session.scalar(select(Course))
        lesson = session.scalar(select(Lesson).where(Lesson.course_id == course.id))
        quiz = session.scalar(select(Quiz).where(Quiz.lesson_id == lesson.id))
        # Seed course has one question and one correct answer.
        correct = session.scalar(select(Answer).where(Answer.is_correct.is_(True)))
        quiz_id, lesson_id, answer_id, course_id = quiz.id, lesson.id, correct.id, course.id

    learning.enroll(user.id, course_id)
    score, total, passed = learning.submit_quiz(user.id, quiz_id, [answer_id])
    assert (score, total, passed) == (1, 1, True)
    assert learning.lesson_completed(user.id, lesson_id)
    assert learning.course_progress(user.id, course_id) > 0
    assert learning.quiz_passed(user.id, quiz_id)
    db.close()


def test_quiz_review_shows_selected_and_correct_answers(tmp_path):
    from sqlalchemy import select
    from app.infrastructure.models import Course, Lesson, Quiz, Answer

    db = Database(tmp_path / "review.sqlite3")
    db.create_tables()
    seed_database(db.session_factory)
    user = AuthService(db.session_factory).register("Тест", "reviewuser", "strong-pass-123")
    learning = LearningService(db.session_factory)

    with db.session_factory() as session:
        course = session.scalar(select(Course))
        lesson = session.scalar(select(Lesson).where(Lesson.course_id == course.id))
        quiz = session.scalar(select(Quiz).where(Quiz.lesson_id == lesson.id))
        answers = session.scalars(select(Answer).where(Answer.question_id == quiz.questions[0].id)).all()
        correct = next(answer for answer in answers if answer.is_correct)
        wrong = next(answer for answer in answers if not answer.is_correct)
        quiz_id, correct_id, wrong_id = quiz.id, correct.id, wrong.id

    review = learning.quiz_answer_review(quiz_id, [wrong_id])
    assert len(review) == 1
    assert review[0]["selected"]
    assert review[0]["correct"]
    assert review[0]["is_correct"] is False

    review = learning.quiz_answer_review(quiz_id, [correct_id])
    assert review[0]["is_correct"] is True
    db.close()
