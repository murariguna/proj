from flood_protection import FloodProtection
import time

LIMIT = 200
TEST_PACKETS = 1000

protection = FloodProtection(
    max_packets_per_second=LIMIT
)

print("=" * 60)
print("        FLOOD PROTECTION FUNCTIONAL TEST")
print("=" * 60)
print(f"Rate limit       : {LIMIT} packets/second")
print(f"Test packets     : {TEST_PACKETS}")
print("-" * 60)

start = time.monotonic()

for _ in range(TEST_PACKETS):
    protection.allow_packet()

elapsed = time.monotonic() - start

print(f"Elapsed time     : {elapsed:.4f} seconds")
print(f"Packets allowed  : {protection.allowed}")
print(f"Packets dropped  : {protection.dropped}")
print("-" * 60)

if protection.dropped > 0 and protection.allowed <= LIMIT:
    print("RESULT           : PASS")
    print("Flood traffic was rate-limited.")
else:
    print("RESULT           : FAIL")

print("=" * 60)
