import datetime
import random

from models import activity as act_m
from models import checkin as ci_m
from models import equipment as eq_m
from models import gym as gym_m
from models import user as user_m

# Pola keramaian per jam (0-1), data contoh
PROFILE = {6: .25, 7: .35, 8: .30, 9: .25, 10: .20, 11: .25, 12: .35, 13: .30, 14: .25, 15: .35,
           16: .60, 17: .85, 18: 1.0, 19: .95, 20: .55, 21: .30, 22: .20}
CHECKIN_POINTS = 10
REPORT_POINTS = 5


class ServiceError(ValueError):
    pass


def now_str():
    return datetime.datetime.now().isoformat(timespec="seconds")


def today_str():
    return datetime.date.today().isoformat()


def now_hour():
    return min(22, max(6, datetime.datetime.now().hour))


def level(users, capacity):
    r = users / capacity if capacity else 0
    if r < 0.4:
        return "LOW", "low"
    if r < 0.7:
        return "MEDIUM", "med"
    return "HIGH", "high"


def best_hour():
    h = now_hour()
    return min(range(h, 23), key=lambda x: (PROFILE[x], x))


def tomorrow_best_hours():
    return sorted(sorted(PROFILE, key=lambda h: (PROFILE[h], h))[:3])


def _stats(equipment):
    n = len(equipment)
    if not n:
        return 100, 0
    clean = round(100 * sum(1 for e in equipment if e["status"] != "kotor") / n)
    avail = round(100 * sum(1 for e in equipment if e["status"] == "tersedia") / n)
    return clean, avail


def gym_dict(conn, g, with_equipment=False):
    eq = eq_m.by_gym(conn, g["id"])
    clean, avail = _stats(eq)
    label, cls = level(g["users"], g["capacity"])
    d = {
        "id": g["id"], "name": g["name"], "area": g["area"], "capacity": g["capacity"], "users": g["users"],
        "rating": g["rating"], "level": label, "level_class": cls, "clean": clean, "avail": avail,
        "checked_in": ci_m.active_for(conn, g["id"]) is not None,
    }
    if with_equipment:
        d["equipment"] = [dict(e) for e in eq]
        d["profile"] = [{"hour": h, "value": v} for h, v in PROFILE.items() if h >= 14]
        d["now_hour"] = now_hour()
        d["best_hour"] = best_hour()
        d["ai_tomorrow"] = tomorrow_best_hours()
        d["premium"] = bool(user_m.get(conn)["premium"])
    return d


def list_gyms(conn):
    return [gym_dict(conn, g) for g in gym_m.all_gyms(conn)]


def get_gym(conn, gym_id):
    g = gym_m.get(conn, gym_id)
    if not g:
        raise ServiceError("Gym tidak ditemukan")
    return gym_dict(conn, g, with_equipment=True)


def _clean_form(data):
    name = str(data.get("name", "")).strip()
    area = str(data.get("area", "")).strip()
    try:
        capacity = int(data.get("capacity", 0))
    except (TypeError, ValueError):
        capacity = 0
    if not name or len(name) > 60:
        raise ServiceError("Nama gym wajib diisi (maksimal 60 karakter)")
    if not 5 <= capacity <= 500:
        raise ServiceError("Kapasitas harus antara 5 dan 500 orang")
    return name, area[:60], capacity


def create_gym(conn, data):
    name, area, cap = _clean_form(data)
    gid = gym_m.create(conn, name, area, cap)
    act_m.add(conn, "gym", f"Menambahkan gym {name}", 0, now_str())
    return get_gym(conn, gid)


def update_gym(conn, gym_id, data):
    if not gym_m.get(conn, gym_id):
        raise ServiceError("Gym tidak ditemukan")
    name, area, cap = _clean_form(data)
    gym_m.update(conn, gym_id, name, area, cap)
    return get_gym(conn, gym_id)


def delete_gym(conn, gym_id):
    g = gym_m.get(conn, gym_id)
    if not g:
        raise ServiceError("Gym tidak ditemukan")
    gym_m.delete(conn, gym_id)
    act_m.add(conn, "gym", f"Menghapus gym {g['name']}", 0, now_str())


def check_in(conn, gym_id):
    g = gym_m.get(conn, gym_id)
    if not g:
        raise ServiceError("Gym tidak ditemukan")
    if ci_m.active_for(conn, gym_id):
        raise ServiceError("Kamu sudah check-in di gym ini")
    ci_m.create(conn, gym_id, now_str())
    gym_m.set_users(conn, gym_id, min(g["capacity"], g["users"] + 1))
    user_m.add_points(conn, CHECKIN_POINTS)
    act_m.add(conn, "checkin", f"Check-in di {g['name']}", CHECKIN_POINTS, now_str())
    return get_gym(conn, gym_id)


def check_out(conn, gym_id):
    g = gym_m.get(conn, gym_id)
    if not g:
        raise ServiceError("Gym tidak ditemukan")
    active = ci_m.active_for(conn, gym_id)
    if not active:
        raise ServiceError("Kamu belum check-in di gym ini")
    ci_m.close(conn, active["id"], now_str())
    gym_m.set_users(conn, gym_id, max(0, g["users"] - 1))
    act_m.add(conn, "checkout", f"Check-out dari {g['name']}", 0, now_str())
    return get_gym(conn, gym_id)


def equipment_action(conn, eq_id, action):
    e = eq_m.get(conn, eq_id)
    if not e:
        raise ServiceError("Alat tidak ditemukan")
    g = gym_m.get(conn, e["gym_id"])
    status, label = e["status"], f"{e['name']} ({g['name']})"
    if action == "use" and status == "tersedia":
        eq_m.set_status(conn, eq_id, "dipakai")
        act_m.add(conn, "alat", f"Mulai pakai {label}", 0, now_str())
    elif action == "done" and status == "dipakai":
        eq_m.set_status(conn, eq_id, "kotor")
        act_m.add(conn, "alat", f"Selesai pakai {label}, status Needs Cleaning", 0, now_str())
    elif action == "report" and status == "tersedia":
        eq_m.set_status(conn, eq_id, "kotor")
        user_m.add_points(conn, REPORT_POINTS)
        act_m.add(conn, "lapor", f"Melaporkan {label} perlu dibersihkan", REPORT_POINTS, now_str())
    elif action == "confirm" and status == "kotor":
        if eq_m.reported_today(conn, eq_id, today_str()):
            raise ServiceError("Alat ini sudah kamu konfirmasi hari ini")
        eq_m.mark_reported(conn, eq_id, today_str())
        user_m.add_points(conn, REPORT_POINTS)
        act_m.add(conn, "lapor", f"Mengonfirmasi {label} belum bersih", REPORT_POINTS, now_str())
    elif action == "clean" and status == "kotor":
        eq_m.set_status(conn, eq_id, "tersedia")
        act_m.add(conn, "bersih", f"Scan QR: {label} sudah bersih", 0, now_str())
    else:
        raise ServiceError("Aksi tidak bisa dilakukan pada status alat saat ini")
    return get_gym(conn, e["gym_id"])


def tick(conn):
    """Simulasi data sensor: jumlah pengunjung satu gym berubah +/-1."""
    gyms = gym_m.all_gyms(conn)
    if not gyms:
        return
    g = random.choice(gyms)
    users = max(0, min(g["capacity"], g["users"] + random.choice([-1, 1])))
    gym_m.set_users(conn, g["id"], users)


def summary(conn):
    u = user_m.get(conn)
    gyms = gym_m.all_gyms(conn)
    low = sum(1 for g in gyms if level(g["users"], g["capacity"])[1] == "low")
    costs = sorted(r["cost"] for r in conn.execute("SELECT cost FROM vouchers"))
    goal = next((c for c in costs if c > u["points"]), costs[-1] if costs else 1)
    return {
        "name": u["name"], "points": u["points"], "premium": bool(u["premium"]),
        "total_gyms": len(gyms), "low_gyms": low,
        "checkins_today": ci_m.count_today(conn, today_str()),
        "goal": goal, "progress": round(min(1, u["points"] / goal), 3) if goal else 0,
    }


def activities(conn):
    return [dict(a) for a in act_m.recent(conn)]


def rewards(conn):
    vouchers = [dict(v) for v in conn.execute("SELECT * FROM vouchers ORDER BY cost")]
    mine = [dict(r) for r in conn.execute(
        "SELECT r.id, r.created_at, v.name FROM redemptions r JOIN vouchers v ON v.id=r.voucher_id ORDER BY r.id DESC")]
    return {"vouchers": vouchers, "redeemed": mine}


def redeem(conn, voucher_id):
    v = conn.execute("SELECT * FROM vouchers WHERE id=?", (voucher_id,)).fetchone()
    if not v:
        raise ServiceError("Voucher tidak ditemukan")
    u = user_m.get(conn)
    if u["points"] < v["cost"]:
        raise ServiceError("Poin belum cukup")
    user_m.add_points(conn, -v["cost"])
    conn.execute("INSERT INTO redemptions (voucher_id, created_at) VALUES (?,?)", (voucher_id, now_str()))
    act_m.add(conn, "voucher", f"Menukar voucher {v['name']}", -v["cost"], now_str())


def toggle_premium(conn):
    u = user_m.get(conn)
    user_m.set_premium(conn, not u["premium"])
    return not bool(u["premium"])
