import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import g, has_request_context


class Database:
    def __init__(self, path):
        self.path = Path(path)

    def init_app(self, app):
        @app.teardown_request
        def close_connection(error):
            connection = g.pop("db_connection", None)
            if connection is not None:
                connection.close()

    def open_connection(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def connect(self):
        if has_request_context():
            connection = g.get("db_connection")
            if connection is None:
                connection = self.open_connection()
                g.db_connection = connection
            with connection:
                yield connection
            return

        connection = self.open_connection()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def init_db(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        schema = (Path(__file__).resolve().parent / "sql" / "schema.sql").read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.executescript(schema)
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(videos)")}

            if "moderation_status" not in columns:
                connection.execute(
                    """ALTER TABLE videos 
                        ADD COLUMN moderation_status TEXT NOT NULL
                        DEFAULT 'unrestricted'
                        CHECK (moderation_status IN ('unrestricted', 'violation', 'banned'))"""
                )

    def fetch_one(self, query, params=()):
        with self.connect() as connection:
            row = connection.execute(query, params).fetchone()
            return dict(row) if row else None

    def fetch_all(self, query, params=()):
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def insert_row(self, query, params):
        with self.connect() as connection:
            return connection.execute(query, params).lastrowid

    def get_user_id(self, user_id):
        return self.fetch_one(
            """SELECT id, nickname, email, role
               FROM users
               WHERE id = ?""",
            (user_id,),
        )

    def get_user_nickname(self, nickname):
        return self.fetch_one(
            """SELECT id
               FROM users
               WHERE nickname = ?""",
            (nickname,),
        )

    def get_user_email(self, email):
        return self.fetch_one(
            """SELECT *
               FROM users
               WHERE email = ?""",
            (email,),
        )

    def get_public_user(self, user_id):
        return self.fetch_one(
            """SELECT id, nickname, created_at
               FROM users
               WHERE id = ?""",
            (user_id,),
        )

    def create_user(self, nickname, email, password_hash):
        return self.insert_row(
            """INSERT INTO users (nickname, email, password_hash, role)
               VALUES (?, ?, ?, 'user')""",
            (nickname, email, password_hash),
        )

    def create_admin(self, nickname, email, password_hash):
        return self.insert_row(
            """INSERT INTO users (nickname, email, password_hash, role)
               VALUES (?, ?, ?, 'admin')""",
            (nickname, email, password_hash),
        )

    def get_categories(self):
        return self.fetch_all(
            """
                SELECT id, name
                FROM categories
                ORDER BY id
            """
        )

    def get_category_id(self, category_id):
        return self.fetch_one(
            """SELECT id
               FROM categories
               WHERE id = ?""",
            (category_id,),
        )

    def create_video(self, user_id, category_id, title, filename, description=""):
        return self.insert_row(
            """INSERT INTO videos (user_id, category_id, title, filename, description)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, category_id, title, filename, description),
        )

    VIDEO_CARD_QUERY = """
        SELECT v.id, v.user_id, v.title, v.created_at, v.moderation_status,
               u.nickname AS author_name
        FROM videos AS v
        JOIN users AS u ON u.id = v.user_id
    """

    VIDEO_DETAIL_QUERY = """
        SELECT v.*, u.nickname AS author_name, c.name AS category_name
        FROM videos AS v
        JOIN users AS u ON u.id = v.user_id
        JOIN categories AS c ON c.id = v.category_id
    """

    def count_public_videos(self):
        return self.fetch_one(
            "SELECT COUNT(*) AS total FROM videos WHERE moderation_status = 'unrestricted'"
        )["total"]

    def get_latest_videos(self, limit, offset):
        return self.fetch_all(
            self.VIDEO_CARD_QUERY + """
                WHERE v.moderation_status = 'unrestricted'
                ORDER BY v.created_at DESC, v.id DESC
                LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )

    def get_user_videos(self, user_id, viewer_id=None, is_admin=False):
        if is_admin:
            visibility = ""
        elif viewer_id == user_id:
            visibility = "AND v.moderation_status IN ('unrestricted', 'violation')"
        else:
            visibility = "AND v.moderation_status = 'unrestricted'"

        return self.fetch_all(
            self.VIDEO_CARD_QUERY + f"""
                WHERE v.user_id = ?
                {visibility}
                ORDER BY v.created_at DESC, v.id DESC
            """,
            (user_id,),
        )

    def get_video_id(self, video_id):
        return self.fetch_one(
            self.VIDEO_DETAIL_QUERY + """
                WHERE v.id = ?
            """,
            (video_id,),
        )

    def get_media_video_id(self, video_id):
        return self.fetch_one(
            """SELECT filename, moderation_status, user_id
               FROM videos
               WHERE id = ?""",
            (video_id,),
        )

    def get_video_comments(self, video_id):
        return self.fetch_all(
            """SELECT c.id, c.body, c.created_at, u.id AS user_id, u.nickname
               FROM comments AS c
               JOIN users AS u ON u.id = c.user_id
               WHERE c.video_id = ?
               ORDER BY c.created_at DESC, c.id DESC""",
            (video_id,),
        )

    def create_comment(self, video_id, user_id, body):
        return self.insert_row(
            "INSERT INTO comments (video_id, user_id, body) VALUES (?, ?, ?)",
            (video_id, user_id, body),
        )

    def get_reaction_counts(self, video_id):
        rows = self.fetch_all(
            """SELECT reaction, COUNT(*) AS total
               FROM reactions
               WHERE video_id = ?
               GROUP BY reaction""",
            (video_id,),
        )
        counts = {"like": 0, "dislike": 0}

        for row in rows:
            counts[row["reaction"]] = row["total"]

        return counts

    def get_user_reaction(self, video_id, user_id):
        row = self.fetch_one(
            "SELECT reaction FROM reactions WHERE video_id = ? AND user_id = ?",
            (video_id, user_id),
        )

        return row["reaction"] if row else None

    def toggle_reaction(self, video_id, user_id, reaction):
        with self.connect() as connection:
            current = connection.execute(
                "SELECT reaction FROM reactions WHERE video_id = ? AND user_id = ?",
                (video_id, user_id),
            ).fetchone()

            if current and current["reaction"] == reaction:
                connection.execute(
                    "DELETE FROM reactions WHERE video_id = ? AND user_id = ?",
                    (video_id, user_id),
                )
            else:
                connection.execute(
                    """INSERT INTO reactions (video_id, user_id, reaction)
                       VALUES (?, ?, ?)
                       ON CONFLICT(video_id, user_id)
                       DO UPDATE SET reaction = excluded.reaction""",
                    (video_id, user_id, reaction),
                )

    def get_admin_videos(self):
        return self.fetch_all(
            self.VIDEO_CARD_QUERY + """
                ORDER BY v.created_at DESC, v.id DESC
            """
        )

    def set_video_status(self, video_id, status):
        with self.connect() as connection:
            result = connection.execute(
                "UPDATE videos SET moderation_status = ? WHERE id = ?",
                (status, video_id),
            )

            return result.rowcount