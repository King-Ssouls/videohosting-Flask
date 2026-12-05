import io
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from db import Database


class SiteTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.database = Path(self.temp_dir.name) / "test.sqlite3"
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": self.database,
            "UPLOAD_FOLDER": Path(self.temp_dir.name) / "videos",
        })
        self.client = self.app.test_client()

    def token(self, page):
        self.client.get(page)

        with self.client.session_transaction() as session:
            return session["csrf_token"]

    def register(self):
        return self.client.post("/register", data={
            "csrf_token": self.token("/register"),
            "nickname": "viewer",
            "email": "viewer@example.com",
            "password": "password123",
            "password_repeat": "password123",
        })

    def test_registration(self):
        response = self.register()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_login(self):
        Database(self.database).create_user(
            "viewer", "viewer@example.com", generate_password_hash("password123")
        )
        response = self.client.post("/login", data={
            "csrf_token": self.token("/login"),
            "email": "viewer@example.com",
            "password": "password123",
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_create_video(self):
        self.register()
        response = self.client.post("/upload", data={
            "csrf_token": self.token("/upload"),
            "title": "Первое видео",
            "description": "Описание",
            "category_id": "1",
            "video": (io.BytesIO(b"test video"), "sample.mp4"),
        }, content_type="multipart/form-data")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/video/1")

    def test_open_page(self):
        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Вход".encode(), response.data)


if __name__ == "__main__":
    unittest.main()