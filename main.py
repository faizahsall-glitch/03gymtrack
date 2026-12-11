import os

from flask import Flask, jsonify, render_template, request

from database.db import get_conn, init_db
from services import gym_service as svc

app = Flask(__name__)
init_db()


def run(fn, *args, status=200):
    """Jalankan fungsi service dalam satu transaksi dan kembalikan JSON."""
    conn = get_conn()
    try:
        result = fn(conn, *args)
        conn.commit()
        return jsonify(result if result is not None else {"ok": True}), status
    except svc.ServiceError as exc:
        conn.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/api/summary")
def api_summary():
    return run(svc.summary)


@app.get("/api/gyms")
def api_gyms():
    return run(svc.list_gyms)


@app.post("/api/gyms")
def api_gym_create():
    return run(svc.create_gym, request.get_json(silent=True) or {}, status=201)


@app.get("/api/gyms/<int:gym_id>")
def api_gym_detail(gym_id):
    return run(svc.get_gym, gym_id)


@app.put("/api/gyms/<int:gym_id>")
def api_gym_update(gym_id):
    return run(svc.update_gym, gym_id, request.get_json(silent=True) or {})


@app.delete("/api/gyms/<int:gym_id>")
def api_gym_delete(gym_id):
    return run(svc.delete_gym, gym_id)


@app.post("/api/gyms/<int:gym_id>/checkin")
def api_checkin(gym_id):
    return run(svc.check_in, gym_id)


@app.post("/api/gyms/<int:gym_id>/checkout")
def api_checkout(gym_id):
    return run(svc.check_out, gym_id)


@app.post("/api/equipment/<int:eq_id>/<action>")
def api_equipment(eq_id, action):
    return run(svc.equipment_action, eq_id, action)


@app.post("/api/tick")
def api_tick():
    return run(svc.tick)


@app.get("/api/activities")
def api_activities():
    return run(svc.activities)


@app.get("/api/rewards")
def api_rewards():
    return run(svc.rewards)


@app.post("/api/rewards/<int:voucher_id>/redeem")
def api_redeem(voucher_id):
    return run(svc.redeem, voucher_id)


@app.post("/api/premium")
def api_premium():
    return run(lambda conn: {"premium": svc.toggle_premium(conn)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("DEBUG", "1") == "1")
