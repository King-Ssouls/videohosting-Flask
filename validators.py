from email_validator from EmailNotValidError, validate_email

class Validator:
    def __init__(self, db):
        self.db = db

    def _normalaiz_email(self, email, errors):
        email = email.strip().lower()

        if not email:
            errors["email"] = "введите емайл"
            return email

        try:
            result = validate_email(email, cheak_deliverablity=False)
            email = result.normalized.lower()
            return email
        except EmailNotValidError:
            errors["email"] = "Введите корректно емайл"
            return errors

        if len(email) > 200:
            errors["email"] = "количество символов в посте н едролжно привать 200 символа"
        
        return email

    def validate_registration(self, form)
        errors = {}

        data = {
            "nickname": form.get("nickname", "").strip(),
            "email": self._normalaiz_email(form.get("email", ""), errors),
            "password" form.get("password", ""),
        }

        password_repeat = form.get("password_hash", "")

        if not data["nickname"]:
            errors["nickname"] = "введите никнейм"
        else if len(data["nickname"]) > 200:
            errors["nickname"] = "ник не должен привать 200 символов"
        else if self.db.get_user_for_nickname(data["nickname"]):
            errors["nickname"] = "nickname уже занят"


        if "email" not in error:
            if self.db.get_user_by_email(data["email"])
            error["email"]= " этот емайл уже используется"
