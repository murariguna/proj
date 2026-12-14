
from flask import Flask, jsonify, send_from_directory
from pymavlink import mavutil
from datetime import datetime, timezone
import threading
import time
import os

app = Flask(__name__)

from security_config import (
    DASHBOARD_FEED_HOST,
    DASHBOARD_FEED_PORT,
    FLASK_HOST,
    FLASK_PORT,
    STALE_TIMEOUT,
    DISCONNECT_TIMEOUT,
)

# Thread-safe telemetry access
telemetry_lock = threading.Lock()

last_received = None

# Latest UAV telemetry
latest_telemetry = {
    "lat": None,
    "lon": None,
    "alt": None,
    "relative_alt": None,
    "heading": None,
    "battery": None,
    "last_received": None,
    "packets_received": 0
}


def telemetry_loop():
    global last_received

    print("Connecting to secure MAVLink feed...")

    master = mavutil.mavlink_connection(
        f"udpin:{DASHBOARD_FEED_HOST}:{DASHBOARD_FEED_PORT}"
    )

    print(f"Listening on UDP {DASHBOARD_FEED_HOST}:{DASHBOARD_FEED_PORT}")
    print("Waiting for decrypted MAVLink telemetry...")

    while True:
        msg = master.recv_match(
            type=[
                "GLOBAL_POSITION_INT",
                "VFR_HUD",
                "BATTERY_STATUS"
            ],
            blocking=True,
            timeout=1
        )

        if msg is None:
            continue

        msg_type = msg.get_type()

        with telemetry_lock:

            # Position and altitude
            if msg_type == "GLOBAL_POSITION_INT":
                latest_telemetry["lat"] = msg.lat / 1e7
                latest_telemetry["lon"] = msg.lon / 1e7
                latest_telemetry["alt"] = msg.alt / 1000.0

                latest_telemetry["relative_alt"] = (
                    msg.relative_alt / 1000.0
                )

                latest_telemetry["heading"] = (
                    msg.hdg / 100.0
                )

            # Flight information
            elif msg_type == "VFR_HUD":
                latest_telemetry["alt"] = msg.alt
                latest_telemetry["heading"] = msg.heading

            # Battery information
            elif msg_type == "BATTERY_STATUS":
                latest_telemetry["battery"] = (
                    msg.battery_remaining
                )

            # Update telemetry freshness information
            last_received = time.monotonic()

            latest_telemetry["last_received"] = (
                datetime.now(timezone.utc).isoformat()
            )

            latest_telemetry["packets_received"] += 1


# Start MAVLink receiver in background
telemetry_thread = threading.Thread(
    target=telemetry_loop,
    daemon=True
)

telemetry_thread.start()


# Dashboard
@app.route("/")
def home():
    web_folder = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "web"
    )

    return send_from_directory(
        web_folder,
        "index.html"
    )


# Telemetry API
@app.route("/telemetry")
def telemetry():

    with telemetry_lock:
        data = latest_telemetry.copy()

        if last_received is None:
            data["status"] = "DISCONNECTED"
            data["telemetry_age"] = None

        else:
            age = time.monotonic() - last_received

            data["telemetry_age"] = round(age, 2)

            if age >= DISCONNECT_TIMEOUT:
                data["status"] = "DISCONNECTED"

            elif age >= STALE_TIMEOUT:
                data["status"] = "STALE"

            else:
                data["status"] = "LIVE"

    return jsonify(data)


if __name__ == "__main__":
    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=False
    )
