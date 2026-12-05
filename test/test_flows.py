import io
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from werkzeug.security import check_password_hash

from app import create_app


class UserFlowsTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.database = self.root / "test.sqlite3"
        self.uploads = self.root / "videos"
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": self.database,
            "UPLOAD_FOLDER": self.uploads,
        })
        self.client = self.app.test_client()

    def csrf_token(self, page):
        self.client.get(page)

        with self.client.session_transaction() as session:
            return session["csrf_token"]

    def register_user(self):
        return self.client.post("/register", data={
            "csrf_token": self.csrf_token("/register"),
            "nickname": "viewer",
            "email": "viewer@example.com",
            "password": "strong-password",
            "password_repeat": "strong-password",
        })

    def test_registration_creates_user_and_session(self):
        response = self.register_user()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

        with closing(sqlite3.connect(self.database)) as connection:
            user = connection.execute(
                "SELECT id, role, password_hash FROM users WHERE email = ?",
                ("viewer@example.com",),
            ).fetchone()

        self.assertIsNotNone(user)
        self.assertEqual(user[1], "user")
        self.assertTrue(check_password_hash(user[2], "strong-password"))

        with self.client.session_transaction() as session:
            self.assertEqual(session["user_id"], user[0])

    def test_login_rejects_bad_password_and_accepts_good_one(self):
        self.register_user()
        token = self.csrf_token("/")
        self.client.post("/logout", data={"csrf_token": token})

        token = self.csrf_token("/login")
        bad_response = self.client.post("/login", data={
            "csrf_token": token,
            "email": "viewer@example.com",
            "password": "wrong-password",
        })
        self.assertEqual(bad_response.status_code, 200)
        self.assertIn("Неверный email или пароль".encode(), bad_response.data)

        good_response = self.client.post("/login", data={
            "csrf_token": token,
            "email": "viewer@example.com",
            "password": "strong-password",
        })
        self.assertEqual(good_response.status_code, 302)
        self.assertEqual(good_response.headers["Location"], "/")

        with self.client.session_transaction() as session:
            self.assertIn("user_id", session)

    def test_upload_saves_video_and_creates_record(self):
        self.assertEqual(self.client.get("/upload").headers["Location"], "/login")
        self.register_user()
        token = self.csrf_token("/upload")

        response = self.client.post("/upload", data={
            "csrf_token": token,
            "title": "Первое видео",
            "description": "Описание",
            "category_id": "1",
            "video": (io.BytesIO(b"test video bytes"), "sample.mp4"),
        }, content_type="multipart/form-data")

        self.assertEqual(response.status_code, 302)

        with closing(sqlite3.connect(self.database)) as connection:
            video = connection.execute(
                "SELECT id, title, filename, description, created_at FROM videos"
            ).fetchone()

        self.assertIsNotNone(video)
        self.assertEqual(response.headers["Location"], f"/video/{video[0]}")
        self.assertEqual(video[1], "Первое видео")
        self.assertEqual(video[3], "Описание")
        self.assertEqual((self.uploads / video[2]).read_bytes(), b"test video bytes")

        for page in ("/", "/channel/1"):
            with self.subTest(page=page):
                html = self.client.get(page).get_data(as_text=True)
                self.assertIn(f'href="/video/{video[0]}"', html)
                self.assertIn(f'src="/media/{video[0]}#t=0.1"', html)
                self.assertIn("Первое видео", html)
                self.assertIn("viewer", html)
                self.assertIn(video[4][:10], html)


if __name__ == "__main__":
    unittest.main()
