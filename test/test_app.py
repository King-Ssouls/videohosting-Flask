from io import BytesIO
from unittest.mock import Mock
from werkzeug.datastructures import FileStorage
from validators import Validator
from uploads import Upload
from permissions import Permissions

def registration():
    return {
        "nickname": "test_user",
        "email": "test@nail.com",
        "password": "password123",
        "password_repeat": "password123"
    }
    
def validator():
    db = Mock()
    db.get_user_nickname.return_value = None
    db.get_user_email.return_value = None
    return Validator(db)


def test_valid_registration():
    data, errors = validator().validate_registration(registration())
    assert errors == {}
    
def test_invalid_email():
    form = registration()
    form["email"] = "invalid"
    data, errors = validator().validate_registration(form)
    assert "email" in errors
    
def test_short_password():
    form = registration()
    form["password"] = "123"
    data, errors = validator().validate_registration(form)
    assert "password" in errors
    
def test_password_mismatch():
    form = registration()
    form["password_repeat"] = "otherpassword"
    data, errors = validator().validate_registration(form)
    assert "password_repeat" in errors
    
def test_duplicate_email():
    db = Mock()
    db.get_user_nickname.return_value = None
    db.get_user_email.return_value = {"id": 1}
    data, errors = Validator(db).validate_registration(registration())
    assert "email" in errors

def test_guest_cannot_view_flagged_video():
    video = {"moderation_status": "violation", "user_id": 1}
    assert not Permissions().can_view_video(video, None)


def test_owner_can_view_flagged_video():
    video = {"moderation_status": "violation", "user_id": 1}
    user = {"id": 1, "role": "user"}
    assert Permissions().can_view_video(video, user)


def test_upload_rejects_wrong_extension():
    file = FileStorage(filename="test_error.txt")
    assert Validator(Mock()).validate_video_file(file) is not None


def test_upload_saves_video(tmp_path):
    file = FileStorage(stream=BytesIO(b"test video"), filename="test.mp4")
    upload = Upload(tmp_path)
    assert Validator(Mock()).validate_video_file(file) is None
    name = upload.save(file)
    assert (tmp_path / name).read_bytes() == b"test video"