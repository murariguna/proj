from pymavlink import mavutil
import time

PORT = 14551
DURATION = 10

connection = mavutil.mavlink_connection(
    f"udpin:127.0.0.1:{PORT}"
)

print("=" * 60)
print("       MAVLINK BASELINE TRAFFIC MEASUREMENT")
print("=" * 60)
print(f"Listening on UDP {PORT}")
print(f"Measuring for {DURATION} seconds...")
print("-" * 60)

start = time.time()
count = 0

while time.time() - start < DURATION:
    msg = connection.recv_match(
        blocking=True,
        timeout=1
    )

    if msg is not None:
        count += 1

elapsed = time.time() - start
rate = count / elapsed

print("-" * 60)
print(f"Packets received : {count}")
print(f"Elapsed time     : {elapsed:.2f} seconds")
print(f"Average rate     : {rate:.2f} packets/second")
print("=" * 60)
