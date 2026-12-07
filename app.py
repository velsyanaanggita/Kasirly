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

app = Flask(
    __name__,
    static_folder=str(BASE_DIR / "static"),
    template_folder=str(BASE_DIR / "templates"),
    static_url_path="/static"
)

app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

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

     # Mengedit produk
    # Mengedit produk
    def edit(self, product_id, name, price):

        if not name or price < 0:
            raise ValueError("Data produk tidak valid.")

        with self.connect() as conn:

            result = conn.execute("""
                UPDATE products
                SET name = ?, price = ?
                WHERE id = ? AND active = 1
            """, (name, price, product_id))

            if result.rowcount == 0:
                raise ValueError("Produk tidak ditemukan.")
        
    # Mengganti foto produk
    # Mengganti foto produk
    def set_image(self, product_id, image):

        with self.connect() as conn:
            conn.execute(
            """
            UPDATE products
            SET image = ?
            WHERE id = ? AND active = 1
            """,
            (image, product_id)
        )

    # Menghapus produk
    # Menghapus produk
# Mengarsipkan produk (Soft Delete)
    def remove(self, product_id):

        with self.connect() as conn:

            result = conn.execute("""
            UPDATE products
            SET active = 0
            WHERE id = ? AND active = 1
        """, (product_id,))

        if result.rowcount == 0:
            raise ValueError("Produk tidak ditemukan.")
        
    # Mengatur stok masuk, keluar, dan penjualan
    def change(self, product_id, qty, reason, sale=False):

        if qty == 0:
            raise ValueError("Jumlah tidak boleh nol.")

        if sale and qty >= 0:
            raise ValueError("Jumlah penjualan tidak valid.")

        with self.connect() as conn:

            conn.execute("BEGIN IMMEDIATE")

            product = conn.execute("""
    SELECT * FROM products
    WHERE id = ? AND active = 1
""", (product_id,)).fetchone()

            if product is None:
                raise ValueError("Produk tidak ditemukan.")

            new_stock = product["stock"] + qty

            if new_stock < 0:
                raise ValueError("Stok tidak mencukupi!")

            conn.execute("""
                UPDATE products
                SET stock = ?
                WHERE id = ?
            """, (new_stock, product_id))

            conn.execute("""
                INSERT INTO movements
                (product_id, name, qty, reason)
                VALUES (?, ?, ?, ?)
            """, (
                product_id,
                product["name"],
                qty,
                reason
            ))

            # Jika merupakan transaksi penjualan
            if sale:

                quantity = -qty
                total = quantity * product["price"]

                conn.execute("""
                    INSERT INTO sales
                    (product_id, name, qty, total)
                    VALUES (?, ?, ?, ?)
                """, (
                    product_id,
                    product["name"],
                    quantity,
                    total
                ))

    # Menghitung data dashboard
    # Menghitung data dashboard
    def summary(self):

        with self.connect() as conn:

            return conn.execute("""
            SELECT

            (SELECT COUNT(*) FROM products
            WHERE active = 1)
            AS products,

            (SELECT COUNT(*) FROM products
            WHERE stock <= ? AND active = 1)
            AS low,

            (SELECT COUNT(*) FROM sales
            WHERE date(created) =
            date('now', 'localtime'))
            AS transactions,

            (SELECT COALESCE(SUM(total), 0)
            FROM sales
            WHERE date(created) =
            date('now', 'localtime'))
            AS revenue

        """, (LOW_STOCK,)).fetchone()

    # Menampilkan riwayat
    def history(self, table):

        if table not in ("sales", "movements"):
            raise ValueError("Tabel tidak valid.")

        with self.connect() as conn:

            return conn.execute(
                f"SELECT * FROM {table} ORDER BY id DESC"
            ).fetchall()

    # ------------------------------------------
    # DATA GRAFIK
    # ------------------------------------------

    # Penjualan per hari selama N hari terakhir
    def daily_sales(self, days=7):

        with self.connect() as conn:

            rows = conn.execute("""
                SELECT date(created) AS day,
                       COALESCE(SUM(total), 0) AS revenue,
                       COUNT(*) AS transactions,
                       COALESCE(SUM(qty), 0) AS units
                FROM sales
                WHERE date(created) >=
                      date('now', 'localtime', ?)
                GROUP BY day
            """, (f"-{days - 1} days",)).fetchall()

        by_day = {row["day"]: row for row in rows}
        today = date.today()

        result = {
            "labels": [],
            "revenue": [],
            "transactions": [],
            "units": []
        }

        for offset in range(days - 1, -1, -1):

            day = today - timedelta(days=offset)
            row = by_day.get(day.isoformat())

            result["labels"].append(day.strftime("%d/%m"))
            result["revenue"].append(row["revenue"] if row else 0)
            result["transactions"].append(
                row["transactions"] if row else 0
            )
            result["units"].append(row["units"] if row else 0)

        return result

    # Produk terlaris
    def top_products(self, limit=5):

        with self.connect() as conn:

            rows = conn.execute("""
                SELECT name,
                       SUM(qty) AS units,
                       SUM(total) AS revenue
                FROM sales
                GROUP BY product_id, name
                ORDER BY units DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return {
            "labels": [row["name"] for row in rows],
            "units": [row["units"] for row in rows],
            "revenue": [row["revenue"] for row in rows]
        }

    # Distribusi persediaan barang
    def stock_distribution(self):

        products = self.products()

        status = {"Tersedia": 0, "Menipis": 0, "Habis": 0}

        for product in products:

            if product["stock"] == 0:
                status["Habis"] += 1
            elif product["stock"] <= LOW_STOCK:
                status["Menipis"] += 1
            else:
                status["Tersedia"] += 1

        ordered = sorted(
            products,
            key=lambda p: p["stock"],
            reverse=True
        )

        return {
            "labels": [p["name"] for p in ordered],
            "stock": [p["stock"] for p in ordered],
            "status_labels": list(status.keys()),
            "status_values": list(status.values()),
            "low_limit": LOW_STOCK
        }

# ==========================================
# MEMBUAT OBJECT INVENTORY
# ==========================================


# ==========================================
# INVENTORY SETIAP PENGGUNA
# ==========================================

def get_inventory():

    if "inventory" not in g:

        database = (
            get_user_folder() / "kasirly.db"
        )

        g.inventory = Inventory(database)

        g.inventory.init()

    return g.inventory


inventory = LocalProxy(get_inventory)

# ==========================================
# UPLOAD FOTO PRODUK
# ==========================================

# Tanda awal (magic bytes) file gambar yang diizinkan
IMAGE_SIGNATURES = (
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"GIF87a",
    b"GIF89a",
)

def is_image(header):

    if header.startswith(IMAGE_SIGNATURES):
        return True

    return header[:4] == b"RIFF" and header[8:12] == b"WEBP"


def save_image(file):
    """Menyimpan foto dan mengembalikan nama filenya."""

    if file is None or file.filename == "":
        return None

    ext = (
        file.filename.rsplit(".", 1)[-1].lower()
        if "." in file.filename else ""
    )

    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Format foto harus PNG, JPG, WEBP, atau GIF."
        )

    header = file.stream.read(12)
    file.stream.seek(0)

    if not is_image(header):
        raise ValueError("File yang diunggah bukan gambar.")

    filename = f"{uuid.uuid4().hex}.{ext}"
    file.save(get_upload_folder() / filename)

    return filename
    
def delete_image(filename):

    if not filename:
        return

    folder = get_upload_folder().resolve()

    path = (folder / filename).resolve()

    if path.parent == folder and path.is_file():

        path.unlink()

# ==========================================
# AKSES FOTO PRODUK PRIVAT
# ==========================================

@app.route("/private-image/<filename>")
def private_image(filename):

    return send_from_directory(
        get_upload_folder(),
        filename
    )


@app.errorhandler(RequestEntityTooLarge)
def file_too_large(error):

    flash("Ukuran foto maksimal 2 MB.", "error")

    return redirect(url_for("produk"))


# ==========================================
# FORMAT RUPIAH
# ==========================================

@app.template_filter("rupiah")
def rupiah(value):

    return "Rp" + format(value or 0, ",").replace(",", ".")


@app.context_processor
def globals_for_templates():

    return {"low_stock": LOW_STOCK}


# ==========================================
# HALAMAN DASHBOARD
# ==========================================

@app.route("/")
def home():

    return render_template(
        "index.html",
        page="Dashboard",
        summary=inventory.summary(),
        products=inventory.products(),
        sales=inventory.history("sales")[:5],
        chart_sales=inventory.daily_sales(7),
        chart_stock=inventory.stock_distribution()
    )


# ==========================================
# HALAMAN PRODUK
# ==========================================

@app.route("/produk", methods=["GET", "POST"])
def produk():

    if request.method == "POST":

        new_image = None

        try:

            action = request.form.get("action", "add")

            if action == "delete":

                product_id = int(request.form["id"])

                inventory.remove(product_id)

                flash("Produk berhasil diarsipkan.", "ok")
            
            elif action == "edit":

                product_id = int(request.form["id"])
                product = inventory.get(product_id)

                if product is None:
                    raise ValueError("Produk tidak ditemukan.")

                inventory.edit(
                    product_id,
                    request.form["name"].strip(),
                    int(request.form["price"])
                )

                new_image = save_image(request.files.get("image"))

                if new_image:
                    inventory.set_image(product_id, new_image)
                    delete_image(product["image"])

                elif request.form.get("remove_image"):
                    inventory.set_image(product_id, None)
                    delete_image(product["image"])

                new_image = None
                flash("Produk berhasil diedit.", "ok")

            else:

                uploaded_file = request.files.get("image")

                print("Foto diterima:", uploaded_file)

                new_image = save_image(uploaded_file)

                print("Foto disimpan:", new_image)

                inventory.add(
                    request.form["name"].strip(),
                    int(request.form["price"]),
                    int(request.form["stock"]),
                    new_image
                )

                new_image = None
                flash("Produk berhasil ditambahkan.", "ok")

        except sqlite3.IntegrityError:

            delete_image(new_image)

            flash(
                "Produk memiliki riwayat transaksi "
                "atau data tidak valid.",
                "error"
            )

        except (ValueError, KeyError) as error:

            delete_image(new_image)

            flash(str(error), "error")

        return redirect(url_for("produk"))

    return render_template(
        "index.html",
        page="Produk",
        products=inventory.products()
    )


# ==========================================
# HALAMAN KASIR
# ==========================================

@app.route("/kasir", methods=["GET", "POST"])
def kasir():

    if request.method == "POST":

        try:

            product_id = int(request.form["id"])
            qty = int(request.form["qty"])

            if qty <= 0:
                raise ValueError(
                    "Jumlah pembelian harus positif."
                )

            inventory.change(
                product_id,
                -qty,
                "Penjualan",
                sale=True
            )

            flash("Transaksi berhasil disimpan!", "ok")

        except (ValueError, KeyError) as error:

            flash(str(error), "error")

        return redirect(url_for("kasir"))

    return render_template(
        "index.html",
        page="Kasir",
        products=inventory.products(),
        sales=inventory.history("sales")
    )


# ==========================================
# HALAMAN STOK
# ==========================================

@app.route("/stok", methods=["GET", "POST"])
def stok():

    if request.method == "POST":

        try:

            product_id = int(request.form["id"])
            qty = int(request.form["qty"])
            direction = request.form["direction"]

            if qty <= 0:
                raise ValueError(
                    "Jumlah harus lebih dari nol."
                )

            if direction == "in":

                inventory.change(
                    product_id,
                    qty,
                    "Stok masuk"
                )

            elif direction == "out":

                inventory.change(
                    product_id,
                    -qty,
                    "Stok keluar"
                )

            else:
                raise ValueError("Jenis stok tidak valid.")

            flash("Stok berhasil diperbarui.", "ok")

        except (ValueError, KeyError) as error:

            flash(str(error), "error")

        return redirect(url_for("stok"))

    return render_template(
        "index.html",
        page="Stok",
        products=inventory.products(),
        movements=inventory.history("movements"),
        chart_stock=inventory.stock_distribution()
    )


# ==========================================
# HALAMAN LAPORAN
# ==========================================

@app.route("/laporan")
def laporan():

    sales = inventory.history("sales")

    total = sum(sale["total"] for sale in sales)
    units = sum(sale["qty"] for sale in sales)

    return render_template(
        "index.html",
        page="Laporan",
        sales=sales,
        total=total,
        units=units,
        chart_sales=inventory.daily_sales(30),
        chart_top=inventory.top_products(5)
    )


# ==========================================
# MENJALANKAN WEBSITE
# ==========================================

if __name__ == "__main__":

    print("LOKASI PROJECT:", BASE_DIR)
    print("LOKASI STATIC:", app.static_folder)

    js_path = BASE_DIR / "static" / "js" / "app.js"

    print("LOKASI APP.JS:", js_path)
    print("APP.JS TERSEDIA:", js_path.exists())

    if js_path.exists():
        print(
            "KODE GRAFIK TERSEDIA:",
            "Data grafik:" in js_path.read_text(encoding="utf-8")
        )

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
