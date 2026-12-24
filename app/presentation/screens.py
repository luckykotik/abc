from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.infrastructure.models import Quiz, Question

BG = (0.95, 0.97, 0.99, 1)
NAVY = (0.07, 0.15, 0.27, 1)
BLUE = (0.12, 0.36, 0.62, 1)
GREEN = (0.12, 0.48, 0.32, 1)
TEXT = (0.12, 0.17, 0.24, 1)
MUTED = (0.38, 0.44, 0.52, 1)


def notify(message, title="Учебный центр"):
    content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
    content.add_widget(Label(text=message, color=TEXT))
    close = Button(text="Закрыть", size_hint_y=None, height=dp(42))
    popup = Popup(title=title, content=content, size_hint=(0.82, 0.38))
    close.bind(on_release=popup.dismiss)
    content.add_widget(close)
    popup.open()


def make_button(text, callback, height=46, color=BLUE):
    button = Button(text=text, size_hint_y=None, height=dp(height),
                    background_normal="", background_down="",
                    background_color=color, color=(1, 1, 1, 1),
                    font_size="14sp", bold=True)
    button.bind(on_release=callback)
    return button


def make_input(hint, password=False):
    return TextInput(hint_text=hint, password=password, multiline=False,
                     size_hint_y=None, height=dp(46), padding=(dp(12), dp(12)))


class BaseScreen(Screen):
    def __init__(self, root, **kwargs):
        super().__init__(**kwargs)
        self.root_app = root
        with self.canvas.before:
            Color(*BG)
            self._background = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_background, size=self._update_background)
        self.body = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10))
        self.add_widget(self.body)

    def _update_background(self, *_):
        self._background.pos, self._background.size = self.pos, self.size

    def clear_body(self):
        self.body.clear_widgets()
        self.body.add_widget(Label(text="Учебный центр", font_size="26sp", bold=True,
                                   size_hint_y=None, height=dp(46), color=NAVY))

    def add_title(self, title, subtitle=None):
        self.body.add_widget(Label(text=title, font_size="21sp", bold=True,
                                   size_hint_y=None, height=dp(42), color=NAVY))
        if subtitle:
            self.body.add_widget(Label(text=subtitle, font_size="12sp",
                                       size_hint_y=None, height=dp(30), color=MUTED))

    def add_scroll_items(self):
        scroll = ScrollView(do_scroll_x=False)
        self.items = GridLayout(cols=1, spacing=dp(9), size_hint_y=None,
                                padding=(0, dp(4)))
        self.items.bind(minimum_height=self.items.setter("height"))
        scroll.add_widget(self.items)
        self.body.add_widget(scroll)
        return self.items

    def add_nav(self, active=None):
        nav = GridLayout(cols=3, size_hint_y=None, height=dp(94), spacing=dp(5))
        entries = [("Главная", "home"), ("Каталог", "courses"),
                   ("Моё обучение", "my_courses"), ("Достижения", "achievements"),
                   ("Тесты", "quiz_history"), ("Профиль", "profile")]
        for label, screen in entries:
            nav.add_widget(make_button(label,
                                       lambda _, target=screen: setattr(self.root_app, "current", target),
                                       height=42, color=GREEN if screen == active else BLUE))
        self.body.add_widget(nav)

    def add_card(self, title, detail, action_text, callback, status="", title_color=NAVY, detail_color=MUTED):
        card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(132),
                         padding=dp(10), spacing=dp(4))
        with card.canvas.before:
            Color(1, 1, 1, 1)
            card.surface = RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(12)])
        card.bind(pos=lambda w, v: setattr(w.surface, "pos", v),
                  size=lambda w, v: setattr(w.surface, "size", v))
        card.add_widget(Label(text=title + (f"   {status}" if status else ""),
                              color=title_color, bold=True, font_size="16sp",
                              size_hint_y=None, height=dp(32), halign="left"))
        card.add_widget(Label(text=detail, color=detail_color, font_size="12sp",
                              size_hint_y=None, height=dp(28), halign="left"))
        if callback is not None:
            card.add_widget(make_button(action_text, callback, height=34))
        else:
            card.height = dp(88)
        self.items.add_widget(card)


class LoginScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); self.add_title("Вход в учебный центр", "Продолжите обучение")
        self.username = make_input("Логин"); self.password = make_input("Пароль", True)
        self.body.add_widget(self.username); self.body.add_widget(self.password)
        self.body.add_widget(make_button("Войти", self.login))
        self.body.add_widget(make_button("Создать аккаунт", lambda *_: setattr(self.root_app, "current", "register")))

    def login(self, *_):
        try: self.root_app.login_user(self.root_app.auth_service.login(self.username.text, self.password.text))
        except Exception as exc: notify(str(exc), "Ошибка входа")


class RegisterScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); self.add_title("Регистрация", "Создайте учебный профиль")
        self.name_input = make_input("Имя и фамилия"); self.username = make_input("Логин")
        self.password = make_input("Пароль (не менее 8 символов)", True)
        for item in (self.name_input, self.username, self.password): self.body.add_widget(item)
        self.body.add_widget(make_button("Зарегистрироваться", self.register))
        self.body.add_widget(make_button("Назад ко входу", lambda *_: setattr(self.root_app, "current", "login")))

    def register(self, *_):
        try:
            user = self.root_app.auth_service.register(self.name_input.text, self.username.text, self.password.text)
            self.root_app.login_user(user)
        except Exception as exc: notify(str(exc), "Ошибка регистрации")


class HomeScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); user = self.root_app.current_user
        stats = self.root_app.learning_service.dashboard_stats(user.id)
        self.add_title(f"Привет, {user.full_name}!", "Твой учебный центр")
        self.body.add_widget(Label(text=(f"Курсов: {stats['enrolled']}     Завершено уроков: {stats['completed_lessons']}\n"
                                         f"Попыток тестов: {stats['attempts']}     Сдано тестов: {stats['passed_tests']}"),
                                   color=TEXT, size_hint_y=None, height=dp(68), font_size="15sp"))
        self.body.add_widget(make_button("Продолжить обучение", lambda *_: setattr(self.root_app, "current", "my_courses")))
        self.body.add_widget(make_button("Найти новый курс", lambda *_: setattr(self.root_app, "current", "courses")))
        self.body.add_widget(make_button("История тестов", lambda *_: setattr(self.root_app, "current", "quiz_history")))
        self.add_nav("home")


class CoursesScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); self.add_title("Каталог курсов", "Выберите направление и начните учиться")
        self.add_scroll_items(); user_id = self.root_app.current_user.id
        for course in self.root_app.learning_service.list_courses():
            enrolled = self.root_app.learning_service.is_enrolled(user_id, course.id)
            progress = self.root_app.learning_service.course_progress(user_id, course.id) if enrolled else 0
            self.add_card(course.title, f"{course.level}. {course.description[:85]}",
                          "Открыть курс", lambda _, cid=course.id: self.open_course(cid),
                          "Завершён" if enrolled and progress >= 100 else ("Записан" if enrolled else (f"{progress}%" if progress else "")),
                          title_color=GREEN if enrolled and progress >= 100 else NAVY,
                          detail_color=GREEN if enrolled and progress >= 100 else MUTED)
        self.add_nav("courses")

    def open_course(self, course_id):
        self.root_app.selected_course_id = course_id; self.root_app.current = "course_detail"


class MyCoursesScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); self.add_title("Моё обучение", "Курсы, на которые вы записались")
        self.add_scroll_items(); courses = self.root_app.learning_service.enrolled_courses(self.root_app.current_user.id)
        if not courses:
            self.items.add_widget(Label(text="Вы пока не записаны на курсы. Откройте каталог и выберите первый курс.",
                                        color=MUTED, size_hint_y=None, height=dp(90)))
        for course in courses:
            status = "Завершён" if course["completed"] else f"{course['progress']}%"
            self.add_card(course["title"], f"{course['level']}. Прогресс: {course['progress']}%",
                          None if course["completed"] else "Продолжить",
                          None if course["completed"] else (lambda _, cid=course["id"]: self.open_course(cid)), status,
                          title_color=GREEN if course["completed"] else NAVY,
                          detail_color=GREEN if course["completed"] else MUTED)
        self.add_nav("my_courses")

    def open_course(self, cid):
        self.root_app.selected_course_id = cid; self.root_app.current = "course_detail"


class CourseDetailScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); user_id = self.root_app.current_user.id
        course = self.root_app.learning_service.get_course(self.root_app.selected_course_id)
        if not course:
            notify("Курс не найден."); self.root_app.current = "courses"; return
        enrolled = self.root_app.learning_service.is_enrolled(user_id, course.id)
        progress = self.root_app.learning_service.course_progress(user_id, course.id)
        self.add_title(course.title, f"{course.level}. Прогресс курса: {progress}%")
        if progress >= 100:
            self.body.children[-1].color = GREEN
        self.body.add_widget(Label(text=course.description, color=TEXT,
                                   size_hint_y=None, height=dp(62), halign="left"))
        if not enrolled:
            self.body.add_widget(make_button("Записаться на курс", lambda *_: self.enroll(course.id), color=GREEN))
        self.add_scroll_items()
        for lesson in course.lessons:
            done = self.root_app.learning_service.lesson_completed(user_id, lesson.id)
            test_status = ""
            if lesson.quiz and self.root_app.learning_service.quiz_passed(user_id, lesson.quiz.id):
                test_status = ". Тест сдан"
            status = "Завершён" if done else "Не пройден"
            self.add_card(f"Урок {lesson.position}: {lesson.title}", status + test_status,
                          "Открыть урок", lambda _, lid=lesson.id: self.open_lesson(lid),
                          title_color=GREEN if done else NAVY,
                          detail_color=GREEN if done else MUTED)
        if not course.lessons:
            self.items.add_widget(Label(text="Уроки пока не добавлены.", color=MUTED, size_hint_y=None, height=dp(50)))
        self.add_nav("my_courses" if enrolled else "courses")

    def enroll(self, cid):
        try:
            created = self.root_app.learning_service.enroll(self.root_app.current_user.id, cid)
            notify("Вы записаны на курс." if created else "Вы уже записаны на этот курс.")
            self.on_pre_enter()
        except Exception as exc: notify(str(exc), "Ошибка")

    def open_lesson(self, lid):
        self.root_app.selected_lesson_id = lid; self.root_app.current = "lesson"


class LessonScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); course = self.root_app.learning_service.get_course(self.root_app.selected_course_id)
        lesson = next((x for x in course.lessons if x.id == self.root_app.selected_lesson_id), None) if course else None
        if not lesson:
            notify("Урок не найден."); self.root_app.current = "course_detail"; return
        user_id = self.root_app.current_user.id
        done = self.root_app.learning_service.lesson_completed(user_id, lesson.id)
        self.add_title(lesson.title, "Урок завершён" if done else "Изучите материал и выполните задание")
        scroll = ScrollView(do_scroll_x=False)
        content = Label(text=lesson.content, size_hint_y=None, halign="left", valign="top", color=TEXT)
        content.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
                     texture_size=lambda w, v: setattr(w, "height", v[1] + dp(24)))
        scroll.add_widget(content); self.body.add_widget(scroll)
        if lesson.quiz:
            passed = self.root_app.learning_service.quiz_passed(user_id, lesson.quiz.id)
            if passed:
                self.body.add_widget(Label(text="Тест завершён", color=GREEN,
                                           size_hint_y=None, height=dp(42), bold=True))
            else:
                self.body.add_widget(make_button("Пройти тест",
                                                 lambda *_: self.open_quiz(lesson.quiz.id), color=BLUE))
                self.body.add_widget(make_button("Отметить урок изученным без теста", lambda *_: self.complete(lesson.id)))
        else:
            self.body.add_widget(make_button("Урок завершён" if done else "Отметить урок завершённым",
                                             lambda *_: self.complete(lesson.id), color=GREEN if done else BLUE))
        self.body.add_widget(make_button("Назад к курсу", lambda *_: setattr(self.root_app, "current", "course_detail")))

    def complete(self, lid):
        self.root_app.learning_service.complete_lesson(self.root_app.current_user.id, lid)
        notify("Урок отмечен как завершённый."); self.on_pre_enter()

    def open_quiz(self, qid):
        self.root_app.selected_quiz_id = qid; self.root_app.current = "quiz"


class QuizScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.load_quiz()

    def load_quiz(self):
        self.clear_body()
        with self.root_app.auth_service.session_factory() as session:
            quiz = session.scalar(
                select(Quiz).where(Quiz.id == self.root_app.selected_quiz_id)
                .options(selectinload(Quiz.questions).selectinload(Question.answers))
            )
            if not quiz:
                notify("Тест не найден."); self.root_app.current = "lesson"; return
            self.quiz_title = quiz.title
            self.questions = [(q.id, q.text, [(a.id, a.text) for a in q.answers]) for q in quiz.questions]
        self.selected = {}
        self.answer_buttons = {}
        self.add_title(self.quiz_title, "Для сдачи необходимо набрать 70 процентов правильных ответов")
        self.add_scroll_items()
        for qid, question, answers in self.questions:
            self.items.add_widget(Label(text=question, color=NAVY, bold=True,
                                        size_hint_y=None, height=dp(52), halign="left"))
            self.answer_buttons[qid] = {}
            for aid, answer in answers:
                button = make_button(answer, lambda _, q=qid, a=aid: self.choose(q, a),
                                     height=40, color=(0.35, 0.42, 0.52, 1))
                self.answer_buttons[qid][aid] = button
                self.items.add_widget(button)
        self.body.add_widget(make_button("Завершить тест", self.submit, color=GREEN))
        self.body.add_widget(make_button("Назад к уроку", lambda *_: setattr(self.root_app, "current", "lesson")))

    def choose(self, qid, aid):
        self.selected[qid] = aid
        for answer_id, button in self.answer_buttons[qid].items():
            button.background_color = GREEN if answer_id == aid else (0.35, 0.42, 0.52, 1)

    def show_review(self, review, score, total, passed):
        self.clear_body()
        percent = round(score / total * 100) if total else 0
        self.add_title("Результат теста", f"{score} из {total}. Результат: {percent} процентов")
        self.add_scroll_items()
        for number, item in enumerate(review, 1):
            color = GREEN if item["is_correct"] else (0.68, 0.20, 0.18, 1)
            verdict = "Правильно" if item["is_correct"] else "Неправильно"
            self.items.add_widget(Label(
                text=f"Вопрос {number}. {item['question']}\nВаш ответ: {item['selected']}\nПравильный ответ: {item['correct']}\n{verdict}",
                color=color, size_hint_y=None, height=dp(112), halign="left", valign="middle"))
        if passed:
            self.body.add_widget(Label(text="Тест пройден. Он больше не будет отображаться в уроке.",
                                       color=GREEN, size_hint_y=None, height=dp(48), bold=True))
            self.body.add_widget(make_button("Вернуться к уроку", lambda *_: setattr(self.root_app, "current", "lesson"), color=GREEN))
        else:
            self.body.add_widget(Label(text="Тест не пройден. Исправьте ошибки и начните заново.",
                                       color=(0.68, 0.20, 0.18, 1), size_hint_y=None, height=dp(48)))
            self.body.add_widget(make_button("Начать тест заново", lambda *_: self.load_quiz(), color=BLUE))
            self.body.add_widget(make_button("Вернуться к уроку", lambda *_: setattr(self.root_app, "current", "lesson")))

    def submit(self, *_):
        try:
            answer_ids = list(self.selected.values())
            review = self.root_app.learning_service.quiz_answer_review(
                self.root_app.selected_quiz_id, answer_ids)
            score, total, passed = self.root_app.learning_service.submit_quiz(
                self.root_app.current_user.id, self.root_app.selected_quiz_id, answer_ids)
            self.show_review(review, score, total, passed)
        except Exception as exc:
            notify(str(exc), "Ошибка тестирования")


class AchievementsScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); stats = self.root_app.learning_service.dashboard_stats(self.root_app.current_user.id)
        self.add_title("Достижения", "Ваши учебные результаты")
        items = [("Первый шаг", "Запишитесь на первый курс", stats["enrolled"] >= 1),
                 ("Любознательный", "Завершите 3 урока", stats["completed_lessons"] >= 3),
                 ("Первая победа", "Сдайте первый тест", stats["passed_tests"] >= 1),
                 ("Практик", "Пройдите 5 тестов", stats["attempts"] >= 5),
                 ("Настойчивость", "Завершите 10 уроков", stats["completed_lessons"] >= 10)]
        self.add_scroll_items()
        for title, description, unlocked in items:
            self.add_card(title, description,
                          "Получено" if unlocked else "В процессе", None,
                          "ОТКРЫТО" if unlocked else "",
                          title_color=GREEN if unlocked else NAVY,
                          detail_color=GREEN if unlocked else MUTED)
        self.add_nav("achievements")


class QuizHistoryScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); self.add_title("История тестов", "Результаты всех ваших попыток")
        self.add_scroll_items(); history = self.root_app.learning_service.quiz_history(self.root_app.current_user.id)
        if not history:
            self.items.add_widget(Label(text="Вы ещё не проходили тесты.", color=MUTED, size_hint_y=None, height=dp(60)))
        for item in history:
            self.add_card(item["title"], f"{item['date']}. Результат: {item['score']}/{item['total']}",
                          "Сдан" if item["passed"] else "Не сдан", None,
                          title_color=GREEN if item["passed"] else NAVY,
                          detail_color=GREEN if item["passed"] else MUTED)
        self.add_nav("quiz_history")


class ProfileScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.clear_body(); user = self.root_app.current_user
        self.add_title("Личный кабинет", "Ваш учебный профиль")
        self.body.add_widget(Label(text=f"Имя: {user.full_name}\nЛогин: {user.username}",
                                   color=TEXT, size_hint_y=None, height=dp(70)))
        self.body.add_widget(make_button("Выйти из аккаунта", lambda *_: self.root_app.logout(), color=(0.65, 0.2, 0.2, 1)))
        self.add_nav("profile")

