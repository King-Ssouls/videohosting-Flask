from pathlib import Path
from uuid import uuid4


class Upload:
    EXTENSIONS = {".mp4"}

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def validate(self, file):
        if not file or not file.filename:
            return "Выберите видеофайл"

        if Path(file.filename).suffix.lower() not in self.EXTENSIONS:
            return "Поддерживается только MP4"

        return None

    def save(self, file):
        name = f"{uuid4().hex}{Path(file.filename).suffix.lower()}"

        file.save(self.folder / name)
        return name

    def delete(self, name):
        (self.folder / name).unlink(missing_ok=True)