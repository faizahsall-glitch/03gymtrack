def add(conn, kind, text, points, now):
    conn.execute("INSERT INTO activities (kind, text, points, created_at) VALUES (?,?,?,?)", (kind, text, points, now))


def recent(conn, limit=40):
    return conn.execute("SELECT * FROM activities ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
