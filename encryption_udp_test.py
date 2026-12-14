import socket

from encryption import MAVLinkEncryptor


HOST = "127.0.0.1"
from security_config import ENCRYPTION_TEST_PORT

PORT = ENCRYPTION_TEST_PORT

encryptor = MAVLinkEncryptor()


def main():
    original = b"MAVLink UDP encryption test"

    encrypted = encryptor.encrypt(original)

    print("Original :", original)
    print("Encrypted:", encrypted.hex())

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    sock.sendto(encrypted, (HOST, PORT))

    print(f"Sent encrypted packet to {HOST}:{PORT}")

    sock.close()


if __name__ == "__main__":
    main()
