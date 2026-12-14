import socket

from encryption import MAVLinkEncryptor


HOST = "127.0.0.1"
from security_config import ENCRYPTION_TEST_PORT

PORT = ENCRYPTION_TEST_PORT

encryptor = MAVLinkEncryptor()


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))

    print(f"Listening on UDP {PORT}...")
    print("Waiting for encrypted packet...")

    encrypted, address = sock.recvfrom(4096)

    print(f"Received {len(encrypted)} encrypted bytes from {address}")
    print("Encrypted:", encrypted.hex())

    decrypted = encryptor.decrypt(encrypted)

    print("Decrypted:", decrypted)

    print(
        "\nDecryption test:",
        "PASS" if decrypted == b"MAVLink UDP encryption test" else "FAIL"
    )

    sock.close()


if __name__ == "__main__":
    main()
