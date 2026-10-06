from pymavlink.dialects.v20 import ardupilotmega as mavlink2
import socket
import time

HOST = "127.0.0.1"
PORT = 14551

PACKETS = 1000
RATE = 1000

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

mav = mavlink2.MAVLink(None)
mav.srcSystem = 99
mav.srcComponent = 1

heartbeat = mav.heartbeat_encode(
    6,      # MAV_TYPE_GCS
    8,      # MAV_AUTOPILOT_INVALID
    0,      # base_mode
    0,      # custom_mode
    0       # system_status
)

raw_packet = bytes(heartbeat.pack(mav))

print("=" * 60)
print("       CONTROLLED MAVLINK FLOOD TEST")
print("=" * 60)
print(f"Target       : {HOST}:{PORT}")
print(f"MAVLink      : {len(raw_packet)} bytes/packet")
print(f"Packets      : {PACKETS}")
print(f"Target rate  : {RATE} packets/second")
print("-" * 60)

interval = 1.0 / RATE
start = time.monotonic()

for _ in range(PACKETS):
    sock.sendto(raw_packet, (HOST, PORT))
    time.sleep(interval)

elapsed = time.monotonic() - start

sock.close()

print(f"Sent         : {PACKETS} packets")
print(f"Elapsed      : {elapsed:.2f} seconds")
print(f"Actual rate  : {PACKETS / elapsed:.2f} packets/second")
print("=" * 60)
