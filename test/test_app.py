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