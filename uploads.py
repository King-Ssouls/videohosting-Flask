from pathlib import Path
from uuid import uuid4


class Upload:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def save(self, file):
        name = f"{uuid4().hex}{Path(file.filename).suffix.lower()}"

        file.save(self.folder / name)
        return name

    def delete(self, name):
        (self.folder / name).unlink(missing_ok=True)