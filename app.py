from email import header

from authlib.consts import name
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    g,
    abort,
    send_from_directory
)

from flask_wtf import file
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.local import LocalProxy
from pathlib import Path
from datetime import date, timedelta
from contextlib import contextmanager

from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect
from auth import init_auth

import sqlite3
import secrets
import uuid
import hashlib



BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)

#Halaman utama website
@app.route("/")
def home():
    return render_template("index.html")

# Mengaktifkan login Google
init_auth(app)

# Perlindungan form dari CSRF
csrf = CSRFProtect(app)

# Penyimpanan privat setiap pengguna
PRIVATE_DIR = BASE_DIR / "private_data"

PRIVATE_DIR.mkdir(
    parents=True,
    exist_ok=True
)
    