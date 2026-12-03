import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, request, send_from_directory

BASE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(BASE, "public")
DB_NAME = os.environ.get("DB_NAME", "vinyl")
PORT = int(os.environ.get("PORT", "4123"))
DISCOGS_TOKEN = os.environ.get("DISCOGS_TOKEN", "")

FIELDS = ["artist", "album", "year", "genre", "format", "condition",
          "notes", "barcode", "cover_url", "discogs_id"]

DEMO = [
    ("Miles Davis", "Kind of Blue", "1959", "Jazz"),
    ("Kraftwerk", "Autobahn", "1974", "Electronic"),
    ("Fleetwood Mac", "Rumours", "1977", "Rock"),
    ("Radiohead", "OK Computer", "1997", "Rock"),
    ("Daft Punk", "Discovery", "2001", "Electronic"),
]

app = Flask(__name__, static_folder=PUBLIC, static_url_path="")


def run(sql, args=()):
    # No host given: psycopg2 uses the local socket and PostgreSQL identifies
    # us by the OS user (peer authentication). No password is needed.
    conn = psycopg2.connect(dbname=DB_NAME)
    try:
        with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, args)
            return [dict(r) for r in cur.fetchall()] if cur.description else []
    finally:
        conn.close()


def insert(rec):
    run("""INSERT INTO records (id, artist, album, year, genre, format, condition,
           notes, barcode, cover_url, discogs_id, added)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (rec["id"], rec["artist"], rec["album"], rec["year"], rec["genre"],
         rec["format"], rec["condition"], rec["notes"], rec["barcode"],
         rec["cover_url"], rec["discogs_id"], rec["added"]))


def init():
    fresh = run("SELECT to_regclass('public.records') AS t")[0]["t"] is None
    run("""CREATE TABLE IF NOT EXISTS records (
        id TEXT PRIMARY KEY, artist TEXT NOT NULL, album TEXT NOT NULL,
        year TEXT, genre TEXT, format TEXT, condition TEXT, notes TEXT,
        barcode TEXT, cover_url TEXT, discogs_id TEXT, added BIGINT NOT NULL)""")
    if fresh:  # demo data only when the table is created
        for artist, album, year, genre in DEMO:
            insert({"id": str(uuid.uuid4()), "artist": artist, "album": album,
                    "year": year, "genre": genre, "format": "LP",
                    "condition": "Near Mint", "notes": "", "barcode": "",
                    "cover_url": "", "discogs_id": "",
                    "added": int(time.time() * 1000)})


@app.get("/")
def index():
    return send_from_directory(PUBLIC, "index.html")


@app.get("/api/records")
def list_records():
    return jsonify(run("SELECT * FROM records ORDER BY lower(artist)"))


@app.post("/api/records")
def add_record():
    b = request.get_json(silent=True) or {}
    if not b.get("artist") or not b.get("album"):
        return jsonify(error="artist and album are required"), 400
    rec = {f: b.get(f) or "" for f in FIELDS}
    rec["format"] = rec["format"] or "LP"
    rec["condition"] = rec["condition"] or "Near Mint"
    rec["id"] = str(uuid.uuid4())
    rec["added"] = int(time.time() * 1000)
    insert(rec)
    return jsonify(run("SELECT * FROM records WHERE id = %s", (rec["id"],))[0]), 201


@app.put("/api/records/<rid>")
def update_record(rid):
    rows = run("SELECT * FROM records WHERE id = %s", (rid,))
    if not rows:
        return jsonify(error="not found"), 404
    b = request.get_json(silent=True) or {}
    merged = {**rows[0], **{f: b[f] for f in FIELDS if f in b}}
    run("""UPDATE records SET artist=%s, album=%s, year=%s, genre=%s, format=%s,
           condition=%s, notes=%s, barcode=%s, cover_url=%s, discogs_id=%s WHERE id=%s""",
        (*[merged[f] for f in FIELDS], rid))
    return jsonify(run("SELECT * FROM records WHERE id = %s", (rid,))[0])


@app.delete("/api/records/<rid>")
def delete_record(rid):
    run("DELETE FROM records WHERE id = %s", (rid,))
    return "", 204


def split_title(title):
    # Discogs formats a search result title as "Artist - Album Title"
    if " - " in title:
        artist, album = title.split(" - ", 1)
        return artist, album
    return "", title


@app.get("/api/lookup/<barcode>")
def lookup(barcode):
    if not DISCOGS_TOKEN:
        return jsonify(error="DISCOGS_TOKEN is not set on the server"), 500
    barcode = barcode.strip()
    if not barcode:
        return jsonify(error="barcode is required"), 400
    url = "https://api.discogs.com/database/search?" + urllib.parse.urlencode({"barcode": barcode})
    req = urllib.request.Request(url, headers={
        "User-Agent": "VinylLibraryApp/1.0",
        "Authorization": "Discogs token=" + DISCOGS_TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        return jsonify(error="Discogs API error (%d)" % e.code), e.code
    except Exception as e:
        return jsonify(error="Failed to reach Discogs: " + str(e)), 502
    results = []
    for item in data.get("results", []):
        artist, album = split_title(item.get("title", ""))
        results.append({
            "artist": artist, "album": album, "year": item.get("year", ""),
            "genre": ", ".join(item.get("genre", [])),
            "style": ", ".join(item.get("style", [])),
            "cover_url": item.get("cover_image", ""),
            "format": ", ".join(item.get("format", [])),
            "discogs_id": item.get("id", ""), "barcode": barcode})
    return jsonify(results=results)


if __name__ == "__main__":
    init()
    app.run(host="0.0.0.0", port=PORT)
