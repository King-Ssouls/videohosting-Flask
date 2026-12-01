from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect

from config import Config
from db import Database
from validators import Validator

app = Flask(__name__)
app.config.from_object(Config)
csrf = CSRFProtect(app)

@app.get("/")
def index():
    return jsonify(db.get_categories())

if __name__ in "__main__":
    app.run(debug=True)