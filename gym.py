from database.db import DEFAULT_EQUIPMENT


def all_gyms(conn):
    return conn.execute("SELECT * FROM gyms ORDER BY id").fetchall()


def get(conn, gym_id):
    return conn.execute("SELECT * FROM gyms WHERE id = ?", (gym_id,)).fetchone()


def create(conn, name, area, capacity):
    cur = conn.execute(
        "INSERT INTO gyms (name, area, capacity, users, rating) VALUES (?,?,?,0,4.0)", (name, area, capacity)
    )
    for eq in DEFAULT_EQUIPMENT:
        conn.execute("INSERT INTO equipment (gym_id, name, status) VALUES (?,?, 'tersedia')", (cur.lastrowid, eq))
    return cur.lastrowid


def update(conn, gym_id, name, area, capacity):
    conn.execute("UPDATE gyms SET name=?, area=?, capacity=?, users=MIN(users, ?) WHERE id=?",
                 (name, area, capacity, capacity, gym_id))


def delete(conn, gym_id):
    conn.execute("DELETE FROM gyms WHERE id = ?", (gym_id,))


def set_users(conn, gym_id, users):
    conn.execute("UPDATE gyms SET users = ? WHERE id = ?", (users, gym_id))
