from pymavlink import mavutil

print("[*] Starting MAVLink receiver...")

connection = mavutil.mavlink_connection(
    "udpin:127.0.0.1:14551"
)

print("[*] Waiting for heartbeat...")
connection.wait_heartbeat()

print("[+] Connected to MAVLink")
print("[*] Listening specifically for STATUSTEXT messages...")
print("-" * 60)

while True:
    msg = connection.recv_match(
        type="STATUSTEXT",
        blocking=True
    )

    if msg:
        print(
            f"[RECEIVED] severity={msg.severity} "
            f"text={msg.text}"
        )
