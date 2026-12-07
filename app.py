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

# ==========================================
# FOLDER DATA PRIBADI PENGGUNA
# ==========================================

def get_user_folder():

    user = session.get("user")

    if not user:
        abort(401)

    google_id = str(user["id"])

    folder_name = hashlib.sha256(
        google_id.encode("utf-8")
    ).hexdigest()

    user_folder = PRIVATE_DIR / folder_name

    user_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    return user_folder


# ==========================================
# FOLDER FOTO PRIBADI
# ==========================================

def get_upload_folder():

    folder = get_user_folder() / "uploads"

    folder.mkdir(
        parents=True,
        exist_ok=True
    )

    return folder


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # maksimal 2 MB

LOW_STOCK = 5

# ==========================================
# CLASS INVENTORY (OOP)
# ==========================================

class Inventory:

    def __init__(self, database):
        self.database = database

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    # Membuat database dan tabel
    def init(self):
        with self.connect() as conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    price INTEGER NOT NULL CHECK(price >= 0),
                    stock INTEGER NOT NULL CHECK(stock >= 0),
                    image TEXT
                )
            """)

             # Migrasi: tambahkan kolom foto pada database lama
            columns = [
                row["name"] for row in
                conn.execute("PRAGMA table_info(products)")
            ]

            if "image" not in columns:
                conn.execute(
                    "ALTER TABLE products ADD COLUMN image TEXT"
                )

            if "active" not in columns:
                conn.execute(
                "ALTER TABLE products ADD COLUMN active INTEGER NOT NULL DEFAULT 1"
            )
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER REFERENCES products(id),
                    name TEXT,
                    qty INTEGER,
                    total INTEGER,
                    created TEXT DEFAULT (
                        datetime('now', 'localtime')
                    )
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER REFERENCES products(id),
                    name TEXT,
                    qty INTEGER,
                    reason TEXT,
                    created TEXT DEFAULT (
                        datetime('now', 'localtime')
                    )
                )
            """)

     # Menampilkan semua produk
   # Menampilkan semua produk aktif
    def products(self):

        with self.connect() as conn:
            return conn.execute("""
            SELECT * FROM products
            WHERE active = 1
            ORDER BY name
        """).fetchall()

   # Mengambil satu produk aktif
    def get(self, product_id):

        with self.connect() as conn:
            return conn.execute(
            "SELECT * FROM products WHERE id = ? AND active = 1",
            (product_id,)
        ).fetchone()

    # Menambahkan produk
    def add(self, name, price, stock, image=None):

        if not name or price < 0 or stock < 0:
            raise ValueError("Data produk tidak valid.")

        with self.connect() as conn:

            product = conn.execute("""
                INSERT INTO products (name, price, stock, image)
                VALUES (?, ?, ?, ?)
            """, (name, price, stock, image))

            if stock > 0:
                conn.execute("""
                    INSERT INTO movements
                    (product_id, name, qty, reason)
                    VALUES (?, ?, ?, ?)
                """, (
                    product.lastrowid,
                    name,
                    stock,
                    "Stok awal"
                ))