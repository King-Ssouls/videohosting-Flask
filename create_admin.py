import sqlite3

from werkzeug.security import generate_password_hash


class CreateAdmin:
    def __init__(self, db, validator):
        self.db = db
        self.validator = validator

    def create(self, nickname, email, password):
        data, errors = self.validator.validate_registration({
            "nickname": nickname,
            "email": email,
            "password": password,
            "password_repeat": password,
        })

        if errors:
            raise ValueError(" ".join(errors.values()))

        try:
            return self.db.create_admin(data["nickname"], data["email"], generate_password_hash(password))
        except sqlite3.IntegrityError as exc:
            raise ValueError("Никнейм или email уже занят") from exc
