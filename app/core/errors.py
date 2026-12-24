class EduAppError(Exception):
    """Базовая ошибка приложения."""


class AuthenticationError(EduAppError):
    pass


class ValidationError(EduAppError):
    pass
