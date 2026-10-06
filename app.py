from flask import Flask, jsonify, send_from_directory
from pymavlink import mavutil
import threading
import os

app = Flask(__name__)

# Latest UAV telemetry
latest_telemetry = {
    "lat": None,
    "lon": None,
    "alt": None,
    "relative_alt": None,
    "heading": None,
    "battery": None
}


def telemetry_loop():
    print("Connecting to MAVLink...")

    master = mavutil.mavlink_connection(
        "udp:127.0.0.1:14550"
    )

    print("Waiting for MAVLink telemetry...")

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

        # Position and altitude
        if msg_type == "GLOBAL_POSITION_INT":
            latest_telemetry["lat"] = msg.lat / 1e7
            latest_telemetry["lon"] = msg.lon / 1e7
            latest_telemetry["alt"] = msg.alt / 1000.0
            latest_telemetry["relative_alt"] = msg.relative_alt / 1000.0
            latest_telemetry["heading"] = msg.hdg / 100.0

        # Flight information
        elif msg_type == "VFR_HUD":
            latest_telemetry["alt"] = msg.alt
            latest_telemetry["heading"] = msg.heading

        # Battery information
        elif msg_type == "BATTERY_STATUS":
            latest_telemetry["battery"] = msg.battery_remaining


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
    return jsonify(latest_telemetry)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
