def get(conn):
    return conn.execute("SELECT * FROM user WHERE id = 1").fetchone()


def add_points(conn, delta):
    conn.execute("UPDATE user SET points = points + ? WHERE id = 1", (delta,))


def set_premium(conn, flag):
    conn.execute("UPDATE user SET premium = ? WHERE id = 1", (1 if flag else 0,))
