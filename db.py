import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gymtrack.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS gyms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    area TEXT NOT NULL DEFAULT '',
    capacity INTEGER NOT NULL DEFAULT 50,
    users INTEGER NOT NULL DEFAULT 0,
    rating REAL NOT NULL DEFAULT 4.0
);
CREATE TABLE IF NOT EXISTS equipment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gym_id INTEGER NOT NULL REFERENCES gyms(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'tersedia'
);
CREATE TABLE IF NOT EXISTS checkins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gym_id INTEGER NOT NULL REFERENCES gyms(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    checked_out_at TEXT
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    premium INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS vouchers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    cost INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS redemptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    voucher_id INTEGER NOT NULL REFERENCES vouchers(id),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eq_reports (
    equipment_id INTEGER NOT NULL REFERENCES equipment(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    PRIMARY KEY (equipment_id, day)
);
"""

DEFAULT_EQUIPMENT = ["Treadmill 01", "Leg Press", "Bench Press", "Lat Pulldown", "Cable Cross", "Smith Machine"]

# Data contoh (bukan data gym sungguhan)
SEED_GYMS = [
    ("Iron Barn Gym", "Jatinangor", 60, 19, 4.6, ["tersedia", "dipakai", "kotor", "tersedia", "tersedia", "dipakai"]),
    ("Kampus Fit", "Jatinangor", 40, 34, 4.2, ["dipakai", "dipakai", "kotor", "tersedia", "dipakai", "tersedia"]),
    ("Pulse 24", "Sumedang Kota", 80, 41, 4.4, ["tersedia", "tersedia", "dipakai", "tersedia", "kotor", "tersedia"]),
    ("Dipati Fitness", "Bandung Timur", 50, 48, 4.0, ["dipakai", "dipakai", "dipakai", "kotor", "dipakai", "kotor"]),
]
SEED_VOUCHERS = [
    ("Day pass Iron Barn Gym", 500),
    ("Diskon 20% member Kampus Fit", 900),
    ("1 bulan gratis Pulse 24", 1500),
    ("Merchandise GYMTRACK", 2000),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM gyms").fetchone()[0] == 0:
        for name, area, cap, users, rating, states in SEED_GYMS:
            cur = conn.execute(
                "INSERT INTO gyms (name, area, capacity, users, rating) VALUES (?,?,?,?,?)",
                (name, area, cap, users, rating),
            )
            for eq_name, st in zip(DEFAULT_EQUIPMENT, states):
                conn.execute("INSERT INTO equipment (gym_id, name, status) VALUES (?,?,?)", (cur.lastrowid, eq_name, st))
    if conn.execute("SELECT COUNT(*) FROM user").fetchone()[0] == 0:
        conn.execute("INSERT INTO user (id, name, points, premium) VALUES (1, 'Gym-goer', 600, 0)")
    if conn.execute("SELECT COUNT(*) FROM vouchers").fetchone()[0] == 0:
        conn.executemany("INSERT INTO vouchers (name, cost) VALUES (?,?)", SEED_VOUCHERS)
    conn.commit()
    conn.close()
