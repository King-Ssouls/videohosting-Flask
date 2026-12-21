from functools import wraps

from flask import abort, g, redirect, url_for


class Permissions:
    def __init__(self, get_current_user=None):
        self.get_current_user = get_current_user

    def login_required(self, view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if self.get_current_user() is None:
                return redirect(url_for("login"))

            return view(*args, **kwargs)

        return wrapped

    def admin_required(self, view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = self.get_current_user()
            if user is None:
                return redirect(url_for("login"))

            if user["role"] != "admin":
                abort(403)

            return view(*args, **kwargs)

        return wrapped

    def can_view_video(self, video, user):
        if video["moderation_status"] == "unrestricted":
            return True

        if user is None:
            return False

        if user["role"] == "admin":
            return True

        return video["moderation_status"] == "violation" and video["user_id"] == user["id"]