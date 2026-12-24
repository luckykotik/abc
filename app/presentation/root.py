from kivy.uix.screenmanager import ScreenManager, FadeTransition
from app.application.services import AuthService, LearningService
from app.presentation.screens import (
    LoginScreen, RegisterScreen, HomeScreen, CoursesScreen, MyCoursesScreen,
    CourseDetailScreen, LessonScreen, QuizScreen, ProfileScreen,
    AchievementsScreen, QuizHistoryScreen
)


class EduAppRoot(ScreenManager):
    def __init__(self, session_factory, **kwargs):
        super().__init__(transition=FadeTransition(), **kwargs)
        self.auth_service = AuthService(session_factory)
        self.learning_service = LearningService(session_factory)
        self.current_user = None
        self.selected_course_id = None
        self.selected_lesson_id = None
        self.selected_quiz_id = None
        screens = [
            LoginScreen(name="login", root=self), RegisterScreen(name="register", root=self),
            HomeScreen(name="home", root=self), CoursesScreen(name="courses", root=self),
            MyCoursesScreen(name="my_courses", root=self),
            CourseDetailScreen(name="course_detail", root=self),
            LessonScreen(name="lesson", root=self), QuizScreen(name="quiz", root=self),
            ProfileScreen(name="profile", root=self),
            AchievementsScreen(name="achievements", root=self),
            QuizHistoryScreen(name="quiz_history", root=self),
        ]
        for screen in screens:
            self.add_widget(screen)
        self.current = "login"

    def login_user(self, user):
        self.current_user = user
        self.current = "home"

    def logout(self):
        self.current_user = None
        self.current = "login"
