import math
import os
import random
import sqlite3
import string
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", "awaaz.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS complaints (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tracking_id TEXT UNIQUE NOT NULL,
  category TEXT NOT NULL,
  department TEXT NOT NULL,
  location_text TEXT,
  description TEXT,
  duration TEXT,
  urgency TEXT DEFAULT 'medium',
  lat REAL,
  lng REAL,
  language TEXT,
  transcript TEXT,
  status TEXT DEFAULT 'Received',
  created_at TEXT NOT NULL
);
"""


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init():
    with conn() as c:
        c.executescript(SCHEMA)


def new_tracking_id():
    return "AS-" + "".join(random.choices(string.digits, k=5))


def haversine_m(lat1, lng1, lat2, lng2):
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def count_similar(category, lat, lng, location_text, radius_m=300):
    """Open complaints of the same category nearby (GPS) or with the same place name."""
    with conn() as c:
        rows = c.execute(
            "SELECT * FROM complaints WHERE category=? AND status!='Resolved'", (category,)
        ).fetchall()
    n = 0
    for r in rows:
        if lat is not None and r["lat"] is not None:
            if haversine_m(lat, lng, r["lat"], r["lng"]) <= radius_m:
                n += 1
        elif location_text and r["location_text"] and location_text.lower() == r["location_text"].lower():
            n += 1
    return n


def create(data: dict) -> dict:
    tid = new_tracking_id()
    similar = count_similar(data["category"], data.get("lat"), data.get("lng"), data.get("location_text"))
    with conn() as c:
        while c.execute("SELECT 1 FROM complaints WHERE tracking_id=?", (tid,)).fetchone():
            tid = new_tracking_id()
        c.execute(
            """INSERT INTO complaints (tracking_id,category,department,location_text,description,
               duration,urgency,lat,lng,language,transcript,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (tid, data["category"], data["department"], data.get("location_text"),
             data.get("description"), data.get("duration"), data.get("urgency", "medium"),
             data.get("lat"), data.get("lng"), data.get("language"), data.get("transcript"),
             datetime.now(timezone.utc).isoformat()),
        )
    out = get(tid)
    out["similar_count"] = similar
    return out


def get(tracking_id):
    with conn() as c:
        r = c.execute("SELECT * FROM complaints WHERE tracking_id=?", (tracking_id,)).fetchone()
    return dict(r) if r else None


def list_all():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM complaints ORDER BY id DESC").fetchall()]


def set_status(tracking_id, status):
    with conn() as c:
        c.execute("UPDATE complaints SET status=? WHERE tracking_id=?", (status, tracking_id))
    return get(tracking_id)


def add_details(tracking_id, text):
    with conn() as c:
        c.execute(
            "UPDATE complaints SET description = COALESCE(description,'') || ' | ' || ? WHERE tracking_id=?",
            (text, tracking_id),
        )
    return get(tracking_id)
