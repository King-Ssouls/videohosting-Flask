import hmac
import secrets
import sqlite3
from pathlib import Path

from flask import Flask, abort, g, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from create_admin import CreateAdmin
from db import Database
from permissions import Permissions
from uploads import Upload
from validators import Validator


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db = Database(app.config["DATABASE"])
    db.init_app(app)
    db.init_db()
    validator = Validator(db)
    uploader = Upload(app.config["UPLOAD_FOLDER"])
    permissions = Permissions(lambda: g.user)
    css_file = Path(app.static_folder) / "css" / "style.css"

    @app.after_request
    def cache_css(response):
        if (
            request.endpoint == "static"
            and (request.view_args or {}).get("filename") == "css/style.css"
            and response.status_code in {200, 304}
        ):
            response.headers["Cache-Control"] = "public, max-age=3600"
        return response

    @app.before_request
    def load_user_and_check_csrf():
        if request.endpoint == "static":
            return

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

        return {"csrf_token": csrf_token, "css_version": css_file.stat().st_mtime_ns}

    @app.get("/")
    def index():
        page_size = 12
        page = request.args.get("page", 1, type=int)
        total_videos = db.count_public_videos()
        total_pages = max(1, (total_videos + page_size - 1) // page_size)

        if page < 1 or page > total_pages:
            abort(404)

        videos = db.get_latest_videos(page_size, (page - 1) * page_size)
        return render_template(
            "index.html", videos=videos, page=page, total_pages=total_pages
        )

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
                return redirect(url_for("index"))

        return render_template("login.html", error=error, email=email)

    @app.post("/logout")
    @permissions.login_required
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/upload", methods=["GET", "POST"])
    @permissions.login_required
    def upload():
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

                return redirect(url_for("video", video_id=video_id))

        return render_template(
            "upload.html",
            categories=db.get_categories(),
            errors=errors,
            form_data=form_data
        )

    @app.get("/my-videos")
    @permissions.login_required
    def my_videos():
        return render_template(
            "my_videos.html",
            videos=db.get_user_videos(g.user["id"], viewer_id=g.user["id"]),
        )

    @app.get("/video/<int:video_id>")
    def video(video_id):
        item = db.get_video_id(video_id)
        if item is None or not permissions.can_view_video(item, g.user):
            abort(404)

        return render_video_page(item)

    def render_video_page(item, comment_error=None, draft_comment=""):
        current_reaction = db.get_user_reaction(item["id"], g.user["id"]) if g.user else None

        return render_template(
            "video.html",
            video=item,
            comments=db.get_video_comments(item["id"]),
            reaction_counts=db.get_reaction_counts(item["id"]),
            current_reaction=current_reaction,
            comment_error=comment_error,
            draft_comment=draft_comment,
        )

    @app.post("/video/<int:video_id>/comments")
    @permissions.login_required
    def add_comment(video_id):
        item = db.get_video_id(video_id)
        if item is None or not permissions.can_view_video(item, g.user):
            abort(404)

        body = request.form.get("comment", "").strip()

        if not body or len(body) > 500:
            return render_video_page(item, "Введите комментарий до 500 символов", body), 400

        db.create_comment(video_id, g.user["id"], body)

        return redirect(url_for("video", video_id=video_id) + "#comments")

    @app.post("/video/<int:video_id>/reaction")
    @permissions.login_required
    def react_to_video(video_id):
        item = db.get_video_id(video_id)
        if item is None or not permissions.can_view_video(item, g.user):
            abort(404)

        reaction = request.form.get("reaction")

        if reaction not in {"like", "dislike"}:
            abort(400)

        db.toggle_reaction(video_id, g.user["id"], reaction)

        return redirect(url_for("video", video_id=video_id) + "#reactions")

    @app.get("/channel/<int:user_id>")
    def channel(user_id):
        user = db.get_public_user(user_id)
        if user is None:
            abort(404)

        is_own_channel = g.user is not None and g.user["id"] == user_id
        page_title = "Мои видео" if is_own_channel else f"Канал {user['nickname']}"

        return render_template(
            "channel.html",
            channel_user=user,
            videos=db.get_user_videos(
                user_id,
                viewer_id=g.user["id"] if g.user else None,
                is_admin=g.user is not None and g.user["role"] == "admin",
            ),
            is_own_channel=is_own_channel,
            page_title=page_title,
        )

    @app.get("/media/<int:video_id>")
    def media(video_id):
        item = db.get_media_video_id(video_id)
        if item is None or not permissions.can_view_video(item, g.user):
            abort(404)

        return send_from_directory(app.config["UPLOAD_FOLDER"], item["filename"])

    @app.get("/admin")
    @permissions.admin_required
    def admin():
        return render_template("admin.html", videos=db.get_admin_videos())

    @app.post("/admin/videos/<int:video_id>/status")
    @permissions.admin_required
    def set_video_status(video_id):
        status = request.form.get("status")

        if status not in {"unrestricted", "violation", "banned"}:
            abort(400)

        if not db.set_video_status(video_id, status):
            abort(404)

        return redirect(url_for("admin"))

    @app.cli.command("create-admin")
    def create_admin_command():
        import click

        nickname = click.prompt("Никнейм")
        email = click.prompt("Email")
        password = click.prompt("Пароль", hide_input=True, confirmation_prompt=True)

        try:
            CreateAdmin(db, validator).create(nickname, email, password)
        except ValueError as error:
            click.echo(f"Ошибка: {error}", err=True)
            raise SystemExit(1)

        click.echo("Администратор создан")

    @app.errorhandler(413)
    def too_large(error):
        return "Файл слишком большой (максимум 100 МБ)", 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)