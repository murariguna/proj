import socket
import time

HOST = "127.0.0.1"
PORT = 14551

PACKETS = 1000
RATE = 1000

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

payload = b"UAV_FLOOD_TEST"

print("=" * 60)
print("          CONTROLLED UAV FLOOD TEST")
print("=" * 60)
print(f"Target       : {HOST}:{PORT}")
print(f"Packets      : {PACKETS}")
print(f"Target rate  : {RATE} packets/second")
print("-" * 60)

interval = 1.0 / RATE

start = time.monotonic()

for _ in range(PACKETS):
    sock.sendto(payload, (HOST, PORT))
    time.sleep(interval)

elapsed = time.monotonic() - start

sock.close()

print(f"Sent         : {PACKETS} packets")
print(f"Elapsed      : {elapsed:.2f} seconds")
print(f"Actual rate  : {PACKETS / elapsed:.2f} packets/second")
print("=" * 60)
