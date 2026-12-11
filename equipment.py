def by_gym(conn, gym_id):
    return conn.execute("SELECT * FROM equipment WHERE gym_id = ? ORDER BY id", (gym_id,)).fetchall()


def get(conn, eq_id):
    return conn.execute("SELECT * FROM equipment WHERE id = ?", (eq_id,)).fetchone()


def set_status(conn, eq_id, status):
    conn.execute("UPDATE equipment SET status = ? WHERE id = ?", (status, eq_id))


def reported_today(conn, eq_id, day):
    return conn.execute("SELECT 1 FROM eq_reports WHERE equipment_id=? AND day=?", (eq_id, day)).fetchone() is not None


def mark_reported(conn, eq_id, day):
    conn.execute("INSERT OR IGNORE INTO eq_reports (equipment_id, day) VALUES (?,?)", (eq_id, day))
