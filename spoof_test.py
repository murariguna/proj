from pymavlink import mavutil
from auth import create_tag
import time

print("=" * 70)
print("                 AUTHENTICATED TEST SENDER")
print("=" * 70)

master = mavutil.mavlink_connection(
    "udpout:127.0.0.1:14551"
)

print("[+] Connected to gateway input")
print("[*] Sending authenticated test messages...")
print("-" * 70)

for i in range(5):

    text = f"TEST_AUTH_{i}"

    # Create authentication tag
    tag = create_tag(text)

    # Send message + authentication tag
    authenticated_text = f"{text}|TAG:{tag}"

    master.mav.statustext_send(
        mavutil.mavlink.MAV_SEVERITY_WARNING,
        authenticated_text.encode()
    )

    print(f"[+] Sent authenticated message: {text}")

    time.sleep(1)

print("-" * 70)
print("[+] Test completed")
