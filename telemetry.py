from pymavlink import mavutil
from datetime import datetime

LOG_FILE = "telemetry.txt"

print("[*] Connecting to simulated UAV...")

connection = mavutil.mavlink_connection(
    "udp:127.0.0.1:14550"
)

print("[*] Waiting for UAV heartbeat...")
connection.wait_heartbeat()

print(
    f"[+] Connected!"
    f" System: {connection.target_system}"
    f" Component: {connection.target_component}"
)

print("[*] Reading LIVE UAV telemetry...")
print(f"[*] Saving telemetry to: {LOG_FILE}")
print("-" * 70)


def write_log(message):
    with open(LOG_FILE, "a") as file:
        file.write(message)
        file.write("\n")


while True:

    msg = connection.recv_match(
        type=[
            "GLOBAL_POSITION_INT",
            "ATTITUDE",
            "VFR_HUD",
            "BATTERY_STATUS"
        ],
        blocking=True
    )

    if not msg:
        continue

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

    message_type = msg.get_type()


    if message_type == "GLOBAL_POSITION_INT":

        latitude = msg.lat / 1e7
        longitude = msg.lon / 1e7
        altitude = msg.relative_alt / 1000

        output = (
            "\n"
            + "=" * 70 + "\n"
            + f"TIMESTAMP : {timestamp}\n"
            + "SOURCE    : ArduCopter SITL\n"
            + f"MESSAGE   : {message_type}\n"
            + "-" * 70 + "\n"
            + f"Latitude  : {latitude:.7f}\n"
            + f"Longitude : {longitude:.7f}\n"
            + f"Altitude  : {altitude:.2f} m\n"
            + "=" * 70 + "\n"
        )

    elif message_type == "ATTITUDE":

        roll = msg.roll * 57.2958
        pitch = msg.pitch * 57.2958
        yaw = msg.yaw * 57.2958

        output = (
            "\n"
            + "=" * 70 + "\n"
            + f"TIMESTAMP : {timestamp}\n"
            + "SOURCE    : ArduCopter SITL\n"
            + f"MESSAGE   : {message_type}\n"
            + "-" * 70 + "\n"
            + f"Roll      : {roll:.2f} degrees\n"
            + f"Pitch     : {pitch:.2f} degrees\n"
            + f"Yaw       : {yaw:.2f} degrees\n"
            + "=" * 70 + "\n"
        )

    elif message_type == "VFR_HUD":

        output = (
            "\n"
            + "=" * 70 + "\n"
            + f"TIMESTAMP : {timestamp}\n"
            + "SOURCE    : ArduCopter SITL\n"
            + f"MESSAGE   : {message_type}\n"
            + "-" * 70 + "\n"
            + f"Altitude  : {msg.alt:.2f} m\n"
            + f"Groundspeed : {msg.groundspeed:.2f} m/s\n"
            + f"Climb     : {msg.climb:.2f} m/s\n"
            + f"Heading   : {msg.heading} degrees\n"
            + "=" * 70 + "\n"
        )

    elif message_type == "BATTERY_STATUS":

        voltage = msg.voltages[0] / 1000

        output = (
            "\n"
            + "=" * 70 + "\n"
            + f"TIMESTAMP : {timestamp}\n"
            + "SOURCE    : ArduCopter SITL\n"
            + f"MESSAGE   : {message_type}\n"
            + "-" * 70 + "\n"
            + f"Voltage   : {voltage:.2f} V\n"
            + f"Remaining : {msg.battery_remaining}%\n"
            + "=" * 70 + "\n"
        )

    else:
        continue


    print(output)

    write_log(output)
