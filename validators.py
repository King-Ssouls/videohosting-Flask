from email_validator import EmailNotValidError, validate_email


class Validator:
    def __init__(self, db):
        self.db = db
        #служебные методы для упрощения функции валидированяия
    #проверка никнейма
    def _check_nickname(self, nickname):
        nickname = nickname.strip()

        if not nickname:
            return nickname, "Введите никнейм"
        if len(nickname) > 50:
            return nickname, "Никнейм не должен превышать 50 символов"
        if self.db.get_user_nickname(nickname):
            return nickname, "Никнейм уже занят"

        return nickname, None
    # проверка почты
    def _check_email(self, email):
        email = email.strip().lower()

        if not email:
            return email, "Введите email"

        try:
            email = validate_email(email, check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            return email, "Введите корректный email"

        if len(email) > 100:
            return email, "Email не должен превышать 100 символов"
        if self.db.get_user_email(email):
            return email, "Этот email уже используется"

        return email, None

    # проверка пароля
    def _check_password(self, password):
        if not password:
            return "Введите пароль"
        if len(password) < 8:
            return "Пароль должен содержать не менее 8 символов"
        if len(password) > 128:
            return "Пароль не должен превышать 128 символов"

        return None

    def _check_password_repeat(self, password, password_repeat):
        if not password_repeat:
            return "Повторите пароль"
        if password_repeat != password:
            return "Пароли не совпадают"

        return None

    def validate_registration(self, form):
        nickname, nickname_error = self._check_nickname(form.get("nickname", ""))
        email, email_error = self._check_email(form.get("email", ""))
        password = form.get("password", "")
        password_repeat = form.get("password_repeat", "")

        data = {
            "nickname": nickname,
            "email": email,
            "password": password,
        }
        errors = {}

        if nickname_error:
            errors["nickname"] = nickname_error
        if email_error:
            errors["email"] = email_error

        password_error = self._check_password(password)
        if password_error:
            errors["password"] = password_error

        password_repeat_error = self._check_password_repeat(password, password_repeat)
        if password_repeat_error:
            errors["password_repeat"] = password_repeat_error

        return data, errors
