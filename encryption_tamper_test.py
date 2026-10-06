from encryption import MAVLinkEncryptor

encryptor = MAVLinkEncryptor()

original = b"MAVLink security test packet"

# Encrypt the original data
encrypted = encryptor.encrypt(original)

print("=" * 60)
print("        AES-256-GCM TAMPER TEST")
print("=" * 60)

print(f"Original data    : {original}")
print(f"Encrypted length : {len(encrypted)} bytes")

# Tamper with one byte of the ciphertext
tampered = bytearray(encrypted)
tampered[-1] ^= 1
tampered = bytes(tampered)

print("Tampering        : ONE BYTE MODIFIED")
print("-" * 60)

try:
    decrypted = encryptor.decrypt(tampered)

    print("RESULT           : FAILED")
    print(f"Decrypted data   : {decrypted}")

except Exception as e:

    print("RESULT           : PASS")
    print("Tampered packet  : REJECTED")
    print("Reason           : AES-GCM authentication failed")

print("=" * 60)
