from functools import wraps

from flask import abort, g, redirect, url_for


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"))

        if g.user["role"] != "admin":
            abort(403)

        return view(*args, **kwargs)

    return wrapped


def can_view_video(video, user):
    if video["moderation_status"] == "unrestricted":
        return True

    if user is None:
        return False

    if user["role"] == "admin":
        return True

    return video["moderation_status"] == "violation" and video["user_id"] == user["id"]
