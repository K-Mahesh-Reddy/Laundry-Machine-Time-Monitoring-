import os
import time
from datetime import datetime, timezone
import cv2
import numpy as np
from flask import Flask, request, Response, jsonify, render_template, send_file

import json
import threading
from queue import Queue, Empty

from cv_processor import process_frame

app = Flask(__name__)

SAVE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "captured_frames")
)
HISTORY_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "saved_crops")
)
os.makedirs(SAVE_DIR, exist_ok=True)
os.makedirs(HISTORY_DIR, exist_ok=True)


# =====================================================================
# --- STATE MANAGEMENT & ROUTES ---
# =====================================================================
CONNECTED_THRESHOLD  = 25.0
OFF_CLEAR_PHONE_SECS = 30.0
SSE_TICK_SECONDS     = 2.0
OFF_STREAK_REQUIRED  = 3          # consecutive "off" frames before acting

MACHINES = [
    {"id": 1, "name": "Washer #1", "floor": "Ground floor", "wing": "Left wing",  "live": True },
    {"id": 2, "name": "Washer #2", "floor": "Ground floor", "wing": "Right wing", "live": False},

    {"id": 3, "name": "Washer #3", "floor": "First floor",  "wing": "Left wing",  "live": False},
    {"id": 4, "name": "Washer #4", "floor": "First floor",  "wing": "Right wing", "live": False},

    {"id": 5, "name": "Washer #5", "floor": "Second floor", "wing": "Left wing",  "live": False},
    {"id": 6, "name": "Washer #6", "floor": "Second floor", "wing": "Right wing", "live": False},
]

state_lock = threading.Lock()
web_state = {
    "display_status":      "off",     # off | running | idle | ready
    "display_minutes":     None,
    "last_reading_status": "off",
    "last_valid_iso":      None,
    "last_upload_iso":     None,
    "phone":               None,
    "phone_iso":           None,
    "off_since_iso":       None,
    "off_streak":          0,
}

sse_clients = []
sse_lock    = threading.Lock()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def public_state():
    with state_lock:
        now = datetime.now(timezone.utc)
        connected = False
        if web_state["last_upload_iso"]:
            try:
                dt = now - datetime.fromisoformat(web_state["last_upload_iso"])
                connected = dt.total_seconds() < CONNECTED_THRESHOLD
            except Exception:
                connected = False
        snap = dict(web_state)
        snap.update({
            "connected":      connected,
            "server_now_iso": now.isoformat(),
            "machine_id":     1,
        })
        return snap


def broadcast():
    msg = "event: state\ndata: " + json.dumps(public_state()) + "\n\n"
    with sse_lock:
        dead = []
        for q in sse_clients:
            try: q.put_nowait(msg)
            except Exception: dead.append(q)
        for q in dead:
            try: sse_clients.remove(q)
            except ValueError: pass


def ticker():
    while True:
        time.sleep(SSE_TICK_SECONDS)
        try: broadcast()
        except Exception as exc: print("ticker error:", exc)

threading.Thread(target=ticker, daemon=True).start()


# ----- shared action handlers (used by both POST endpoints) -----
def _handle_register(data):
    phone = str(data.get("phone", "")).strip()
    if not (len(phone) == 10 and phone.isdigit()):
        return jsonify({"ok": False, "error": "phone must be 10 digits"}), 400
    with state_lock:
        web_state["phone"]     = phone
        web_state["phone_iso"] = now_iso()
    broadcast()
    return jsonify({"ok": True, "phone": phone}), 200


def _handle_collect(data):
    """Keypad 'A': only valid while status == 'ready' (clothes waiting)."""
    with state_lock:
        if web_state["display_status"] != "ready":
            return jsonify({
                "ok": False,
                "error": "machine is not waiting for collection"
            }), 409
        web_state["display_status"]  = "off"
        web_state["display_minutes"] = None
        web_state["phone"]           = None
        web_state["phone_iso"]       = None
        web_state["off_streak"]      = 0
        web_state["off_since_iso"]   = now_iso()
    broadcast()
    return jsonify({"ok": True}), 200


@app.route("/")
def index():
    return render_template("index.html", machines=MACHINES)


@app.route("/api/state", methods=["GET"])
def api_state():
    return jsonify(public_state())


@app.route("/api/state", methods=["POST"])
def api_state_post():
    """Single endpoint the ESP32 posts to; dispatches on 'action'."""
    data   = request.get_json(silent=True) or {}
    action = data.get("action")
    if action == "register":
        return _handle_register(data)
    if action == "collect":
        return _handle_collect(data)
    return jsonify({"ok": False, "error": "unknown action"}), 400


@app.route("/api/register", methods=["POST"])
def api_register():
    return _handle_register(request.get_json(silent=True) or {})


@app.route("/api/collect", methods=["POST"])
def api_collect():
    return _handle_collect(request.get_json(silent=True) or {})


@app.route("/api/stream")
def api_stream():
    q = Queue()
    with sse_lock: sse_clients.append(q)

    def gen():
        try:
            yield "event: state\ndata: " + json.dumps(public_state()) + "\n\n"
            while True:
                try: yield q.get(timeout=15)
                except Empty: yield ": keepalive\n\n"
        finally:
            with sse_lock:
                if q in sse_clients: sse_clients.remove(q)

    return Response(gen(), mimetype="text/event-stream", headers={
        "Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"
    })


@app.route("/crop/latest")
def crop_latest():
    path = os.path.join(SAVE_DIR, "debug_crop.jpg")
    if not os.path.exists(path):
        return "No crop yet", 404
    return send_file(path, mimetype="image/jpeg", max_age=0)


@app.route("/upload", methods=["POST"])
def upload_image():
    img_bytes = request.data
    if not img_bytes:
        return "No image data received", 400

    frame = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        return "Failed to decode JPEG", 400

    cv2.imwrite(os.path.join(SAVE_DIR, "latest.jpg"), frame)

    result = process_frame(frame)

    if result["crop"] is not None:
        cv2.imwrite(os.path.join(SAVE_DIR, "debug_crop.jpg"), result["crop"])
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        status_label = result["minutes"] if result["minutes"] is not None else result["status"]
        filename = f"{timestamp}_{status_label}.jpg"
        cv2.imwrite(os.path.join(HISTORY_DIR, filename), result["crop"])

    # ---------- STATE MACHINE ----------
    with state_lock:
        web_state["last_upload_iso"]     = now_iso()
        web_state["last_reading_status"] = result["status"]

        if result["status"] == "unreadable":
            # Camera glitch: do NOT let it wipe the "ready" state.
            web_state["off_streak"] = 0

        elif result["status"] == "off":
            web_state["off_streak"] += 1

            if web_state["off_streak"] >= OFF_STREAK_REQUIRED:
                prev = web_state["display_status"]

                # --- Cycle ended AND a phone was registered -> clothes waiting ---
                if prev in ("running", "idle") and web_state["phone"]:
                    web_state["display_status"]  = "ready"
                    web_state["display_minutes"] = None
                    web_state["off_since_iso"]   = None   # no 30s auto-clear here

                # --- Already waiting; keep phone until 'A' is pressed ---
                elif prev == "ready":
                    pass

                # --- Genuinely available ---
                else:
                    web_state["display_status"]  = "off"
                    web_state["display_minutes"] = None
                    if web_state["off_since_iso"] is None:
                        web_state["off_since_iso"] = now_iso()
                    else:
                        try:
                            off_dt = datetime.fromisoformat(web_state["off_since_iso"])
                            if (datetime.now(timezone.utc) - off_dt).total_seconds() > OFF_CLEAR_PHONE_SECS:
                                web_state["phone"]     = None
                                web_state["phone_iso"] = None
                        except Exception:
                            pass

        else:  # running / idle
            web_state["off_streak"]      = 0
            web_state["display_status"]  = result["status"]
            web_state["display_minutes"] = result["minutes"]
            web_state["last_valid_iso"]  = now_iso()
            web_state["off_since_iso"]   = None
            # NOTE: phone is intentionally NOT cleared here.
            #  - If this was a new cycle started by the same person, keep it.
            #  - If someone else started a cycle, their # will overwrite it.

    broadcast()
    return "OK", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)