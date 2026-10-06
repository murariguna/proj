from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os

from security_config import ENCRYPTION_KEY


class MAVLinkEncryptor:

    def __init__(self, key=ENCRYPTION_KEY):
        if len(key) != 32:
            raise ValueError("Key must be exactly 32 bytes for AES-256")

        self.key = key
        self.aes = AESGCM(key)

    def encrypt(self, plaintext):
        nonce = os.urandom(12)

        ciphertext = self.aes.encrypt(
            nonce,
            plaintext,
            None
        )

        return nonce + ciphertext

    def decrypt(self, encrypted_data):
        if len(encrypted_data) < 12:
            raise ValueError("Invalid encrypted data")

        nonce = encrypted_data[:12]
        ciphertext = encrypted_data[12:]

        return self.aes.decrypt(
            nonce,
            ciphertext,
            None
        )


if __name__ == "__main__":

    encryptor = MAVLinkEncryptor()

    original = (
        b"MAVLink telemetry: "
        b"LAT=35.3632621 "
        b"LON=149.1652373 "
        b"ALT=10m"
    )

    encrypted = encryptor.encrypt(original)
    decrypted = encryptor.decrypt(encrypted)

    print("Original :", original)
    print("Encrypted:", encrypted.hex())
    print("Decrypted:", decrypted)

    print(
        "\nEncryption test:",
        "PASS" if decrypted == original else "FAIL"
    )
