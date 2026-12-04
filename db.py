import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Database:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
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

    def _one(self, query, params=()):
        with self.connect() as connection:
            row = connection.execute(query, params).fetchone()
            return dict(row) if row else None

    def _all(self, query, params=()):
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def _insert(self, query, params):
        with self.connect() as connection:
            return connection.execute(query, params).lastrowid

    def get_user_id(self, user_id):
        return self._one(
            """SELECT id, nickname, email, role
               FROM users
               WHERE id = ?""",
            (user_id,),
        )

    def get_user_nickname(self, nickname):
        return self._one(
            """SELECT id
               FROM users
               WHERE nickname = ? COLLATE NOCASE""",
            (nickname,),
        )

    def get_user_email(self, email):
        return self._one(
            """SELECT *
               FROM users
               WHERE email = ? COLLATE NOCASE""",
            (email,),
        )

    def get_public_user(self, user_id):
        return self._one(
            """SELECT id, nickname, created_at
               FROM users
               WHERE id = ?""",
            (user_id,),
        )

    def create_user(self, nickname, email, password_hash):
        return self._insert(
            """INSERT INTO users (nickname, email, password_hash, role)
               VALUES (?, ?, ?, 'user')""",
            (nickname, email, password_hash),
        )

    def create_admin(self, nickname, email, password_hash):
        return self._insert(
            """INSERT INTO users (nickname, email, password_hash, role)
               VALUES (?, ?, ?, 'admin')""",
            (nickname, email, password_hash),
        )

    def get_categories(self):
        return self._all(
            """SELECT id, name
               FROM categories
               ORDER BY id"""
        )

    def get_category_id(self, category_id):
        return self._one(
            """SELECT id
               FROM categories
               WHERE id = ?""",
            (category_id,),
        )

    def create_video(self, user_id, category_id, title, filename, description=""):
        return self._insert(
            """INSERT INTO videos (user_id, category_id, title, filename, description)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, category_id, title, filename, description),
        )

    VIDEO_QUERY = """
        SELECT v.*, u.nickname AS author_name, c.name AS category_name
        FROM videos AS v
        JOIN users AS u ON u.id = v.user_id
        JOIN categories AS c ON c.id = v.category_id
    """

    def get_latest_videos(self):
        return self._all(
            self.VIDEO_QUERY + """
                ORDER BY v.created_at DESC, v.id DESC
            """
        )

    def get_user_videos(self, user_id):
        return self._all(
            self.VIDEO_QUERY + """
                WHERE v.user_id = ?
                ORDER BY v.created_at DESC, v.id DESC
            """,
            (user_id,),
        )

    def get_video_id(self, video_id):
        return self._one(
            self.VIDEO_QUERY + """
                WHERE v.id = ?
            """,
            (video_id,),
        )

    def get_admin_videos(self):
        return self.get_latest_videos()
