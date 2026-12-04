import hmac
import secrets
import sqlite3

from flask import Flask, abort, flash, g, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from create_admin import CreateAdmin
from db import Database
from permissions import login_required, admin_required
from uploads import Upload
from validators import Validator


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db = Database(app.config["DATABASE"])
    db.init_db()
    validator = Validator(db)
    uploader = Upload(app.config["UPLOAD_FOLDER"])

    @app.before_request
    def load_user_and_check_csrf():
        user_id = session.get("user_id")
        g.user = db.get_user_id(user_id) if user_id else None
        if user_id and g.user is None:
            session.clear()

        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
                abort(400, description="Неверный токен формы. Обновите страницу")

    @app.context_processor
    def template_context():
        def csrf_token():
            if "csrf_token" not in session:
                session["csrf_token"] = secrets.token_hex(32)

            return session["csrf_token"]

        return {"csrf_token": csrf_token}

    @app.get("/")
    def index():
        return render_template("index.html", videos=db.get_latest_videos())

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("index"))

        errors, form_data = {}, {"nickname": "", "email": ""}
        if request.method == "POST":
            data, errors = validator.validate_registration(request.form)
            form_data = {"nickname": data["nickname"], "email": data["email"]}
            if not errors:
                try:
                    user_id = db.create_user(data["nickname"], data["email"], generate_password_hash(data["password"]))
                except sqlite3.IntegrityError:
                    errors["form"] = "Никнейм или email уже занят"
                else:
                    session.clear()
                    session["user_id"] = user_id
                    flash("Аккаунт создан")
                    return redirect(url_for("index"))

        return render_template("register.html", errors=errors, form_data=form_data)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("index"))

        error = None
        email = ""
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = db.get_user_email(email)
            if not user or not check_password_hash(user["password_hash"], password):
                error = "Неверный email или пароль"
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash("Вы вошли в аккаунт")
                return redirect(url_for("index"))

        return render_template("login.html", error=error, email=email)

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/upload", methods=["GET", "POST"])
    @login_required
    def upload():
        categories = db.get_categories()
        errors = {}
        form_data = {"title": "", "description": "", "category_id": ""}
        if request.method == "POST":
            form_data = {key: request.form.get(key, "").strip() for key in form_data}
            title = form_data["title"]
            description = form_data["description"]
            try:
                category_id = int(form_data["category_id"])
            except ValueError:
                category_id = None

            if not title or len(title) > 200:
                errors["title"] = "Введите название до 200 символов"

            if len(description) > 2000:
                errors["description"] = "Описание не должно превышать 2000 символов"

            if not category_id or not db.get_category_id(category_id):
                errors["category_id"] = "Выберите категорию"

            video_file = request.files.get("video")
            file_error = uploader.validate(video_file)
            if file_error:
                errors["video"] = file_error

            if not errors:
                filename = uploader.save(video_file)
                try:
                    video_id = db.create_video(g.user["id"], category_id, title, filename, description)
                except Exception:
                    uploader.delete(filename)
                    raise

                flash("Видео загружено")
                return redirect(url_for("video", video_id=video_id))

        return render_template("upload.html", categories=categories, errors=errors, form_data=form_data)

    @app.get("/my-videos")
    @login_required
    def my_videos():
        return render_template("my_videos.html", videos=db.get_user_videos(g.user["id"]))

    @app.get("/video/<int:video_id>")
    def video(video_id):
        item = db.get_video_id(video_id)
        if item is None:
            abort(404)

        return render_template("video.html", video=item)

    @app.get("/channel/<int:user_id>")
    def channel(user_id):
        user = db.get_public_user(user_id)
        if user is None:
            abort(404)

        return render_template("channel.html", channel_user=user, videos=db.get_user_videos(user_id))

    @app.get("/media/<int:video_id>")
    def media(video_id):
        item = db.get_video_id(video_id)
        if item is None:
            abort(404)

        return send_from_directory(app.config["UPLOAD_FOLDER"], item["filename"])

    @app.get("/admin")
    @admin_required
    def admin():
        return render_template("admin.html", videos=db.get_admin_videos())

    @app.cli.command("create-admin")
    def create_admin_command():
        import click
        nickname = click.prompt("Никнейм")
        email = click.prompt("Email")
        password = click.prompt("Пароль", hide_input=True, confirmation_prompt=True)
        try:
            CreateAdmin(db, validator).create(nickname, email, password)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc

        click.echo("Администратор создан")

    @app.errorhandler(413)
    def too_large(_error):
        return "Файл слишком большой (максимум 100 МБ)", 413

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
