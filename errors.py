class LivroAzulError(Exception):
    pass


class ValidationError(LivroAzulError):
    pass


class DuplicateEmailError(ValidationError):
    pass


class ScheduleConflictError(ValidationError):
    pass


class AuthenticationError(LivroAzulError):
    pass


class RateLimitError(AuthenticationError):
    pass


class NotFoundError(LivroAzulError):
    pass


class StorageError(LivroAzulError):
    pass


class TimerStateError(LivroAzulError):
    pass


class DeepFocusLockedError(TimerStateError):
    pass
