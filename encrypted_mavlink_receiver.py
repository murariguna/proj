import socket

from pymavlink import mavutil
from encryption import MAVLinkEncryptor


HOST = "127.0.0.1"
PORT = 14552

encryptor = MAVLinkEncryptor()

# MAVLink 2 parser
parser = mavutil.mavlink.MAVLink(None)
parser.robust_parsing = True


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))

    print("=" * 70)
    print("             ENCRYPTED MAVLINK RECEIVER")
    print("=" * 70)
    print(f"[*] Listening on UDP {PORT}")
    print("[*] Waiting for encrypted MAVLink traffic...")
    print("-" * 70)

    while True:
        encrypted_data, address = sock.recvfrom(4096)

        try:
            raw_mavlink = encryptor.decrypt(encrypted_data)

            print()
            print(f"[+] Encrypted packet received from {address}")
            print(f"[+] Encrypted size : {len(encrypted_data)} bytes")
            print(f"[+] Decrypted size : {len(raw_mavlink)} bytes")
            print(f"[+] MAVLink header : {hex(raw_mavlink[0])}")

            messages = parser.parse_buffer(raw_mavlink)

            if not messages:
                print("[!] No MAVLink message parsed")
                continue

            for msg in messages:
                print("-" * 70)
                print(f"Message     : {msg.get_type()}")
                print(f"System ID   : {msg.get_srcSystem()}")
                print(f"Component ID: {msg.get_srcComponent()}")

                if msg.get_type() == "GLOBAL_POSITION_INT":
                    print(f"Latitude    : {msg.lat / 1e7:.7f}")
                    print(f"Longitude   : {msg.lon / 1e7:.7f}")
                    print(f"Altitude    : {msg.relative_alt / 1000:.2f} m")

                elif msg.get_type() == "ATTITUDE":
                    print(f"Roll        : {msg.roll * 57.2958:.2f} degrees")
                    print(f"Pitch       : {msg.pitch * 57.2958:.2f} degrees")
                    print(f"Yaw         : {msg.yaw * 57.2958:.2f} degrees")

                print("Status      : DECRYPTED + PARSED")

        except Exception as e:
            print(f"[!] Decryption/parsing failed: {e}")


if __name__ == "__main__":
    main()
