from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.core.security import hash_password, verify_password
from app.core.errors import AuthenticationError, ValidationError
from app.infrastructure.models import (
    User, Role, Course, Lesson, Enrollment, UserProgress, Quiz, Question, QuizAttempt
)


class AuthService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def register(self, full_name: str, username: str, password: str) -> User:
        full_name = full_name.strip()
        username = username.strip().lower()
        if not full_name:
            raise ValidationError("Введите имя.")
        if len(username) < 3:
            raise ValidationError("Логин должен содержать не менее 3 символов.")
        if len(password) < 8:
            raise ValidationError("Пароль должен содержать не менее 8 символов.")
        with self.session_factory() as session:
            if session.scalar(select(User).where(User.username == username)):
                raise ValidationError("Пользователь с таким логином уже существует.")
            role = session.scalar(select(Role).where(Role.name == "student"))
            if role is None:
                role = Role(name="student")
                session.add(role)
                session.flush()
            user = User(full_name=full_name, username=username,
                        password_hash=hash_password(password), role_id=role.id)
            session.add(user)
            session.commit()
            session.refresh(user)
            return user

    def login(self, username: str, password: str) -> User:
        with self.session_factory() as session:
            user = session.scalar(select(User).where(User.username == username.strip().lower()))
            if user is None or not verify_password(password, user.password_hash):
                raise AuthenticationError("Неверный логин или пароль.")
            return user


class LearningService:
    PASS_PERCENT = 70

    def __init__(self, session_factory):
        self.session_factory = session_factory

    def list_courses(self):
        with self.session_factory() as session:
            return list(session.scalars(
                select(Course).where(Course.is_published.is_(True)).options(
                    selectinload(Course.lessons)
                ).order_by(Course.title)
            ).all())

    def get_course(self, course_id: int):
        with self.session_factory() as session:
            statement = (select(Course).where(Course.id == course_id).options(
                selectinload(Course.lessons).selectinload(Lesson.quiz)
                .selectinload(Quiz.questions).selectinload(Question.answers)))
            return session.scalar(statement)

    def is_enrolled(self, user_id: int, course_id: int) -> bool:
        with self.session_factory() as session:
            return session.scalar(select(Enrollment.id).where(
                Enrollment.user_id == user_id, Enrollment.course_id == course_id)) is not None

    def enroll(self, user_id: int, course_id: int):
        with self.session_factory() as session:
            if session.get(Course, course_id) is None:
                raise ValidationError("Курс не найден.")
            existing = session.scalar(select(Enrollment).where(
                Enrollment.user_id == user_id, Enrollment.course_id == course_id))
            if existing:
                return False
            session.add(Enrollment(user_id=user_id, course_id=course_id))
            session.commit()
            return True

    def enrolled_courses(self, user_id: int):
        with self.session_factory() as session:
            courses = session.scalars(select(Course).join(Enrollment).where(
                Enrollment.user_id == user_id).order_by(Course.title)).all()
            result = []
            for course in courses:
                total = session.scalar(select(func.count(Lesson.id)).where(
                    Lesson.course_id == course.id)) or 0
                done = session.scalar(select(func.count(UserProgress.id)).join(Lesson).where(
                    UserProgress.user_id == user_id, Lesson.course_id == course.id)) or 0
                result.append({"id": course.id, "title": course.title,
                               "description": course.description, "level": course.level,
                               "progress": round(done / total * 100) if total else 0,
                               "completed": bool(total and done >= total)})
            return result

    def complete_lesson(self, user_id: int, lesson_id: int):
        with self.session_factory() as session:
            if session.scalar(select(UserProgress.id).where(
                UserProgress.user_id == user_id, UserProgress.lesson_id == lesson_id)):
                return False
            session.add(UserProgress(user_id=user_id, lesson_id=lesson_id))
            session.commit()
            return True

    def lesson_completed(self, user_id: int, lesson_id: int) -> bool:
        with self.session_factory() as session:
            return session.scalar(select(UserProgress.id).where(
                UserProgress.user_id == user_id, UserProgress.lesson_id == lesson_id)) is not None

    def course_progress(self, user_id: int, course_id: int):
        with self.session_factory() as session:
            total = session.scalar(select(func.count(Lesson.id)).where(
                Lesson.course_id == course_id)) or 0
            if not total:
                return 0
            done = session.scalar(select(func.count(UserProgress.id)).join(Lesson).where(
                UserProgress.user_id == user_id, Lesson.course_id == course_id)) or 0
            return round(done / total * 100)

    def quiz_passed(self, user_id: int, quiz_id: int) -> bool:
        with self.session_factory() as session:
            attempts = session.scalars(select(QuizAttempt).where(
                QuizAttempt.user_id == user_id, QuizAttempt.quiz_id == quiz_id)
                .order_by(QuizAttempt.completed_at.desc())).all()
            return any(a.total > 0 and a.score / a.total * 100 >= self.PASS_PERCENT for a in attempts)

    def quiz_answer_review(self, quiz_id: int, selected_answer_ids: list[int]):
        """Return the selected and correct answer for each question."""
        with self.session_factory() as session:
            quiz = session.scalar(select(Quiz).where(Quiz.id == quiz_id).options(
                selectinload(Quiz.questions).selectinload(Question.answers)))
            if quiz is None:
                raise ValidationError("Тест не найден.")
            selected_ids = set(selected_answer_ids)
            answer_to_question = {a.id: q.id for q in quiz.questions for a in q.answers}
            if any(answer_id not in answer_to_question for answer_id in selected_ids):
                raise ValidationError("Обнаружен некорректный вариант ответа.")
            selected_by_question = {}
            for answer_id in selected_ids:
                question_id = answer_to_question[answer_id]
                if question_id in selected_by_question:
                    raise ValidationError("Выберите только один ответ на каждый вопрос.")
                selected_by_question[question_id] = answer_id
            review = []
            for question in quiz.questions:
                chosen_id = selected_by_question.get(question.id)
                chosen = next((a for a in question.answers if a.id == chosen_id), None)
                correct = next((a for a in question.answers if a.is_correct), None)
                review.append({
                    "question": question.text,
                    "selected": chosen.text if chosen else "Ответ не выбран",
                    "correct": correct.text if correct else "Правильный ответ не задан",
                    "is_correct": bool(chosen and correct and chosen.id == correct.id),
                })
            return review

    def quiz_history(self, user_id: int):
        with self.session_factory() as session:
            rows = session.execute(select(QuizAttempt, Quiz.title).join(
                Quiz, Quiz.id == QuizAttempt.quiz_id).where(
                QuizAttempt.user_id == user_id).order_by(
                QuizAttempt.completed_at.desc())).all()
            return [{"title": title, "score": attempt.score, "total": attempt.total,
                     "passed": attempt.total > 0 and attempt.score / attempt.total * 100 >= self.PASS_PERCENT,
                     "date": attempt.completed_at.strftime("%d.%m.%Y %H:%M")}
                    for attempt, title in rows]

    def submit_quiz(self, user_id: int, quiz_id: int, selected_answer_ids: list[int]):
        with self.session_factory() as session:
            quiz = session.scalar(select(Quiz).where(Quiz.id == quiz_id).options(
                selectinload(Quiz.questions).selectinload(Question.answers)))
            if quiz is None:
                raise ValidationError("Тест не найден.")
            questions = quiz.questions
            if not questions:
                raise ValidationError("В тесте пока нет вопросов.")
            selected = set(selected_answer_ids)
            if len(selected) != len(questions):
                raise ValidationError("Ответьте на каждый вопрос перед завершением теста.")
            correct_ids = {q.id: {a.id for a in q.answers if a.is_correct} for q in questions}
            answer_to_question = {a.id: q.id for q in questions for a in q.answers}
            if any(answer_id not in answer_to_question for answer_id in selected):
                raise ValidationError("Обнаружен некорректный вариант ответа.")
            selected_by_question = {}
            for answer_id in selected:
                qid = answer_to_question[answer_id]
                if qid in selected_by_question:
                    raise ValidationError("Выберите только один ответ на каждый вопрос.")
                selected_by_question[qid] = answer_id
            score = sum(1 for qid, correct in correct_ids.items()
                        if selected_by_question.get(qid) in correct)
            total = len(questions)
            passed = score / total * 100 >= self.PASS_PERCENT
            session.add(QuizAttempt(user_id=user_id, quiz_id=quiz_id, score=score, total=total))
            if passed:
                lesson_id = quiz.lesson_id
                exists = session.scalar(select(UserProgress.id).where(
                    UserProgress.user_id == user_id, UserProgress.lesson_id == lesson_id))
                if not exists:
                    session.add(UserProgress(user_id=user_id, lesson_id=lesson_id))
            session.commit()
            return score, total, passed

    def dashboard_stats(self, user_id: int):
        with self.session_factory() as session:
            enrolled = session.scalar(select(func.count(Enrollment.id)).where(
                Enrollment.user_id == user_id)) or 0
            completed = session.scalar(select(func.count(UserProgress.id)).where(
                UserProgress.user_id == user_id)) or 0
            attempts = session.scalar(select(func.count(QuizAttempt.id)).where(
                QuizAttempt.user_id == user_id)) or 0
            passed = session.scalar(select(func.count(QuizAttempt.id)).where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.score * 100 >= QuizAttempt.total * self.PASS_PERCENT)) or 0
            return {"enrolled": enrolled, "completed_lessons": completed,
                    "attempts": attempts, "passed_tests": passed}
