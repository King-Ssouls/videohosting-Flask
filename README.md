# Frame

Минимальный видеосайт на Flask и SQLite. При первом запуске база данных и категории создаются автоматически.

## Запуск

```powershell
python -m pip install -r requirements.txt
python app.py
```

Откройте http://127.0.0.1:5000. Регистрация, вход, просмотр и загрузка видео доступны через меню. Видео хранятся в `media/videos`, данные — в `frame.sqlite3`.

Создать администратора:

```powershell
python -m flask --app app create-admin
```

После входа администратору доступна страница `/admin`.

Для запуска вне локальной разработки задайте переменную окружения `SECRET_KEY`. При необходимости можно также задать `DATABASE_PATH` и `UPLOAD_FOLDER`.
