import os
import secrets
import sqlite3
import time
from pathlib import Path

from flask import Flask, abort, g, jsonify, request, send_file
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder="public", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 51 * 1024**2
app.config["STORE"] = Path(app.instance_path)


def db():
    if "db" not in g:
        root = app.config["STORE"]
        root.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(root / "rooms.sqlite")
        g.db.row_factory = sqlite3.Row
        g.db.executescript("""
            CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, owner TEXT, expires INTEGER);
            CREATE TABLE IF NOT EXISTS files(id TEXT PRIMARY KEY, code TEXT, name TEXT, size INTEGER);
        """)
    return g.db


@app.teardown_appcontext
def close(error):
    if "db" in g:
        g.db.close()


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/api/rooms")
def create():
    code = secrets.token_hex(6)
    owner = secrets.token_urlsafe(32)
    with db() as conn:
        conn.execute("INSERT INTO rooms VALUES(?,?,?)", (code, owner, int(time.time()) + 3600))
    return jsonify(code=code, owner=owner), 201


def check(code, write=False):
    room = db().execute("SELECT * FROM rooms WHERE code=?", (code,)).fetchone()
    if not room or room["expires"] <= time.time():
        abort(404)
    if write and not secrets.compare_digest(room["owner"], request.headers.get("X-Owner", "")):
        abort(403)
    return room


@app.get("/api/rooms/<code>")
def listing(code):
    room = check(code)
    rows = db().execute("SELECT id,name,size FROM files WHERE code=?", (code,))
    return jsonify(files=[dict(row) for row in rows], expires=room["expires"])


@app.post("/api/rooms/<code>")
def upload(code):
    check(code, True)
    item = request.files.get("file")
    if not item or not item.filename:
        abort(400)
    name = secure_filename(item.filename) or "download"
    uid = secrets.token_hex(16)
    path = app.config["STORE"] / uid
    try:
        item.save(path)
        size = path.stat().st_size
        if size > 50 * 1024**2:
            abort(413)
        with db() as conn:
            conn.execute("INSERT INTO files VALUES(?,?,?,?)", (uid, code, name, size))
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return jsonify(id=uid), 201


@app.get("/api/rooms/<code>/<uid>")
def download(code, uid):
    check(code)
    row = db().execute("SELECT * FROM files WHERE code=? AND id=?", (code, uid)).fetchone()
    if not row:
        abort(404)
    return send_file(app.config["STORE"] / row["id"], as_attachment=True,
                     download_name=row["name"], mimetype="application/octet-stream")


@app.cli.command("cleanup")
def cleanup():
    with db() as conn:
        for room in conn.execute("SELECT code FROM rooms WHERE expires<=?", (time.time(),)).fetchall():
            for row in conn.execute("SELECT id FROM files WHERE code=?", room):
                (app.config["STORE"] / row["id"]).unlink(missing_ok=True)
            conn.execute("DELETE FROM files WHERE code=?", room)
            conn.execute("DELETE FROM rooms WHERE code=?", room)


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=3300)
