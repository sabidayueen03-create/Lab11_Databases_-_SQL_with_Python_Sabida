import os
import sqlite3
from types import SimpleNamespace
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "tup_ece_lab11_secret_key"

UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_MIMETYPES = {"image/jpeg", "image/png"}

# Simulated logged-in current_user object
current_user = SimpleNamespace(id=1)


def get_db_connection():
    conn = sqlite3.connect("profiles.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                display_name TEXT NOT NULL,
                image_filename TEXT NOT NULL
            )
        """)
        cursor = conn.execute("SELECT COUNT(*) FROM user_profiles")
        if cursor.fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO user_profiles (display_name, image_filename) VALUES (?, ?)",
                ("Student User", "default.png")
            )
        conn.commit()


def is_allowed_file(file_storage):
    filename = file_storage.filename
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS and file_storage.mimetype in ALLOWED_MIMETYPES


@app.route("/", methods=["GET", "POST"])
def dashboard():
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM user_profiles WHERE id = ?", (current_user.id,)
    ).fetchone()

    if request.method == "POST":
        display_name = request.form.get("display_name", "").strip()
        file = request.files.get("profile_pic")

        if not display_name:
            flash("Display name cannot be empty.", "error")
            conn.close()
            return redirect(url_for("dashboard"))

        image_filename = user["image_filename"]

        if file and file.filename != "":
            if not is_allowed_file(file):
                flash("Invalid file type. Only .jpg, .jpeg, and .png images are allowed.", "error")
                conn.close()
                return redirect(url_for("dashboard"))

            safe_name = secure_filename(file.filename)
            image_filename = f"user_{current_user.id}_{safe_name}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], image_filename))

        conn.execute("""
            UPDATE user_profiles
            SET display_name = ?, image_filename = ?
            WHERE id = ?
        """, (display_name, image_filename, current_user.id))
        conn.commit()
        conn.close()

        flash("Profile updated successfully!", "success")
        return redirect(url_for("dashboard"))

    conn.close()
    return render_template("dashboard.html", user=user)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)