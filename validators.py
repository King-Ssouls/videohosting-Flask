import re


class Validator:
    EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

    def __init__(self, db):
        self.db = db

    def validate_registration(self, form):
        nickname = form.get("nickname", "").strip()
        email = form.get("email", "").strip().lower()
        password = form.get("password", "")
        repeat = form.get("password_repeat", "")
        data = {"nickname": nickname, "email": email, "password": password}
        errors = {}

        if not nickname or len(nickname) > 50:
            errors["nickname"] = "Введите никнейм до 50 символов"
        elif self.db.get_user_nickname(nickname):
            errors["nickname"] = "Никнейм уже занят"

        if len(email) > 100 or not self.EMAIL_PATTERN.fullmatch(email):
            errors["email"] = "Введите корректный email до 100 символов"
        elif self.db.get_user_email(email):
            errors["email"] = "Email уже используется"

        if not 8 <= len(password) <= 128:
            errors["password"] = "Пароль должен содержать от 8 до 128 символов"

        if password != repeat:
            errors["password_repeat"] = "Пароли не совпадают"

        return data, errors
