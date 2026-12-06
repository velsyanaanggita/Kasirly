
from flask import (
    Blueprint,
    session,
    redirect,
    url_for,
    render_template,
    request,
    flash
)

from authlib.integrations.flask_client import OAuth
from datetime import timedelta
import os


auth = Blueprint("auth", __name__)

oauth = OAuth()


# ==========================================
# KONFIGURASI AUTENTIKASI
# ==========================================

def init_auth(app):

    production = os.getenv("APP_ENV") == "production"

    app.config.update(
        SECRET_KEY=os.environ["FLASK_SECRET_KEY"],
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8)
    )

    oauth.init_app(app)

    oauth.register(
        name="google",
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],

        server_metadata_url=(
            "https://accounts.google.com/"
            ".well-known/openid-configuration"
        ),

        client_kwargs={
            "scope": "openid email profile"
        }
    )

    app.register_blueprint(auth)


    # Melindungi seluruh halaman aplikasi

    @app.before_request
    def require_login():

        public_routes = {
            "auth.login",
            "auth.google_login",
            "auth.callback"
        }

        if request.endpoint in public_routes:
            return None

        if request.endpoint == "static":
            return None

        if not session.get("user"):
            return redirect(url_for("auth.login"))

        return None


    # Mencegah penyimpanan halaman privat di cache

    @app.after_request
    def protect_response(response):

        if request.endpoint != "static":

            response.headers["Cache-Control"] = (
                "no-store, private"
            )

        response.headers["X-Content-Type-Options"] = (
            "nosniff"
        )

        response.headers["X-Frame-Options"] = "DENY"

        return response


# ==========================================
# HALAMAN LOGIN
# ==========================================

@auth.route("/login")
def login():

    if session.get("user"):
        return redirect(url_for("home"))

    return render_template("login.html")


# ==========================================
# LOGIN GOOGLE
# ==========================================

@auth.route("/auth/google")
def google_login():

    redirect_uri = os.environ["GOOGLE_REDIRECT_URI"]

    return oauth.google.authorize_redirect(
        redirect_uri,
        prompt="select_account"
    )


# ==========================================
# GOOGLE CALLBACK
# ==========================================

@auth.route("/auth/callback")
def callback():

    try:

        token = oauth.google.authorize_access_token()

        user = token.get("userinfo")

        if not user:
            raise ValueError("Identitas tidak ditemukan.")

        if not user.get("sub"):
            raise ValueError("ID pengguna tidak valid.")

        if not user.get("email_verified"):
            raise ValueError("Email belum terverifikasi.")

        # Menghapus session sebelumnya

        session.clear()

        # Menyimpan identitas pengguna

        session["user"] = {
            "id": user["sub"],
            "name": user.get("name", "Pengguna"),
            "email": user.get("email", ""),
            "picture": user.get("picture", "")
        }

        session.permanent = True

        return redirect(url_for("home"))

    except Exception:

        session.clear()

        flash(
            "Login Google gagal. Silakan coba kembali.",
            "error"
        )

        return redirect(url_for("auth.login"))


# ==========================================
# LOGOUT
# ==========================================

@auth.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("auth.login"))
