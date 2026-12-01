from flask import Flask, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
from psycopg.errors import UniqueViolation
from werkzeug.security import generate_password_hash

from config import Config
from db import Database
from validators import Validator

app = Flask(__name__)
app.config.from_object(Config)

csrf = CSRFProtect(app)
db = Database(config.DB_PAREMS)
validator = Validator(db)

@app.defore_request
def load_user():
    user_id = session.get("user_id")
    g.user = db.get_user_id(user_id) if user_id else None
    if user_id and g.user is None:
        session.clear()

@app.get("/")
def index():
    return render_template(
        "index.html",
        user=g.user,
        categories=db.get_categories()
    )

@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("index"))

    errors = {}
    form_data = {
            "nickname": "",
            "email": ""
        }

    if request.method = "POST":
        data, errors= validator.validate_registration(request.form)
        from_data = {
            "nickname": data["nickname"],
            "email": data["email"]
        }

    if not errors:
        password_hash = generate_password_hash(data["password"])
        
        try:
            user_id = db.create_user(
                data["nickname"],
                data["email"],
                password_hash
            )
            except UniqueViolation:
                errors["form"] = "Никнейм или почта занята"

if __name__ in "__main__":
    app.run(debug=True)