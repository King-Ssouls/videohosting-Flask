import re
from pathlib import Path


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

    def validate_video_form(self, form):
        data = {
            "title": form.get("title", "").strip(),
            "description": form.get("description", "").strip(),
            "category_id": form.get("category_id", "").strip()
        }
        errors = {}

        category_id = None
        if data["category_id"].isdecimal():
            category = self.db.get_category_id(data["category_id"])
            if category:
                category_id = category["id"]

        if not data["title"] or len(data["title"]) > 200:
            errors["title"] = "Введите название до 200 символов"

        if len(data["description"]) > 2000:
            errors["description"] = "Описание не должно превышать 2000 символов"

        if category_id is None:
            errors["category_id"] = "Выберите категорию"

        return data, category_id, errors

    def validate_video_file(self, file):
        if not file or not file.filename:
            return "Выберите видеофайл"

        if Path(file.filename).suffix.lower() != ".mp4":
            return "Поддерживается только MP4"

        return None

    def validate_comment(self, form):
        body = form.get("comment", "").strip()
        if not body or len(body) > 500:
            return body, "Введите комментарий до 500 символов"

        return body, None

    def validate_reaction(self, form):
        reaction = form.get("reaction")
        if reaction in {"like", "dislike"}:
            return reaction

        return None

    def validate_moderation_status(self, form):
        status = form.get("status")
        if status in {"unrestricted", "violation", "banned"}:
            return status

        return None