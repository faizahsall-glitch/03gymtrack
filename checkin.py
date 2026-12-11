def active_for(conn, gym_id):
    return conn.execute(
        "SELECT * FROM checkins WHERE gym_id=? AND checked_out_at IS NULL ORDER BY id DESC LIMIT 1", (gym_id,)
    ).fetchone()


def create(conn, gym_id, now):
    conn.execute("INSERT INTO checkins (gym_id, created_at) VALUES (?,?)", (gym_id, now))


def close(conn, checkin_id, now):
    conn.execute("UPDATE checkins SET checked_out_at=? WHERE id=?", (now, checkin_id))


def count_today(conn, day):
    return conn.execute("SELECT COUNT(*) FROM checkins WHERE substr(created_at,1,10)=?", (day,)).fetchone()[0]
