from pymavlink import mavutil
from datetime import datetime
import time
import socket

from audit_logger import AuditLogger
from auth import verify_tag
from encryption import MAVLinkEncryptor
from flood_protection import FloodProtection


from security_config import (
    GATEWAY_HOST,
    INPUT_PORT,
    OUTPUT_PORT,
    RECEIVER_HOST,
)

OUTPUT_ADDRESS = RECEIVER_HOST
ATTACKER_SYSTEM_ID = 99

encryptor = MAVLinkEncryptor()
flood_protection = FloodProtection(max_packets_per_second=200)
audit_logger = AuditLogger()

received_count = 0
forwarded_count = 0
dropped_count = 0

attacker_received = 0
attacker_forwarded = 0
attacker_dropped = 0

summary_time = time.monotonic()


def write_audit(
    event,
    message_type,
    system_id,
    component_id,
    decision,
    details=None
):
    try:
        audit_logger.log_event(
            event=event,
            message_type=message_type,
            system_id=system_id,
            component_id=component_id,
            decision=decision,
            details=details or {}
        )
        return True
    except Exception as exc:
        print(f"[AUDIT ERROR] {event}: {exc}")
        return False


print("=" * 70)
print("                    UAV SECURITY GATEWAY")
print("=" * 70)
print(f"[*] Input UDP port : {INPUT_PORT}")
print(f"[*] Output UDP port: {OUTPUT_PORT}")
print("[*] Authentication : HMAC-SHA256 for tagged STATUSTEXT")
print("[*] Encryption     : AES-256-GCM")
print("[*] Flood limit    : 200 packets/second")
print(f"[*] Test source ID : {ATTACKER_SYSTEM_ID}")
print("[*] Audit logging  : Hash-chained JSONL")
print("-" * 70)

receiver = mavutil.mavlink_connection(
    f"udpin:{GATEWAY_HOST}:{INPUT_PORT}"
)
sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

print("[+] Gateway started; waiting for MAVLink traffic...")


try:
    while True:
        msg = receiver.recv_match(blocking=True)

        if msg is None:
            continue

        received_count += 1

        message_type = msg.get_type()
        system_id = msg.get_srcSystem()
        component_id = msg.get_srcComponent()

        if system_id == ATTACKER_SYSTEM_ID:
            attacker_received += 1

        # Global flood protection
        if not flood_protection.allow_packet():
            dropped_count += 1

            if system_id == ATTACKER_SYSTEM_ID:
                attacker_dropped += 1

            audit_ok = write_audit(
                event="FLOOD_PACKET_DROPPED",
                message_type=message_type,
                system_id=system_id,
                component_id=component_id,
                decision="DROP",
                details={"reason": "Rate limit exceeded"}
            )

            print(
                f"[FLOOD DROP] {message_type}, "
                f"system={system_id}"
            )

            if not audit_ok:
                print("[WARNING] Drop event was not audited")
            now = time.monotonic()
            if now - summary_time >= 1.0:
                print()
                print("=" * 70)
                print("             GATEWAY FLOOD STATISTICS")
                print("=" * 70)
                print(f"Total received : {received_count}")
                print(f"Total forwarded: {forwarded_count}")
                print(f"Total dropped  : {dropped_count}")
                print(f"Limiter allowed: {flood_protection.allowed}")
                print(f"Limiter dropped: {flood_protection.dropped}")
                print(f"Attacker received : {attacker_received}")
                print(f"Attacker forwarded: {attacker_forwarded}")
                print(f"Attacker dropped  : {attacker_dropped}")
                print("=" * 70)
                summary_time = now
            continue

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )[:-3]

        try:
            sequence = msg.get_seq()
        except Exception:
            sequence = "N/A"

        print()
        print("=" * 70)
        print("                 MAVLINK SECURITY INSPECTION")
        print("=" * 70)
        print(f"Timestamp   : {timestamp}")
        print(f"Message     : {message_type}")
        print(f"System ID   : {system_id}")
        print(f"Component ID: {component_id}")
        print(f"Sequence    : {sequence}")

        allowed = True

        # HMAC verification for tagged STATUSTEXT
        if message_type == "STATUSTEXT":
            text = msg.text

            if "|TAG:" in text:
                message, received_tag = text.rsplit("|TAG:", 1)

                if verify_tag(message, received_tag):
                    print("Authentication: VALID")
                    print("Decision      : ALLOW")
                else:
                    print("Authentication: INVALID")
                    print("Decision      : DROP")
                    allowed = False

                    write_audit(
                        event="AUTHENTICATION_FAILED",
                        message_type=message_type,
                        system_id=system_id,
                        component_id=component_id,
                        decision="DROP",
                        details={"reason": "Invalid HMAC tag"}
                    )
            else:
                print("Authentication: MISSING")
                print("Decision      : DROP")
                allowed = False

                write_audit(
                    event="AUTHENTICATION_MISSING",
                    message_type=message_type,
                    system_id=system_id,
                    component_id=component_id,
                    decision="DROP",
                    details={
                        "reason": "STATUSTEXT missing HMAC tag"
                    }
                )
        else:
            print("Authentication: NOT APPLIED")
            print("Decision      : ALLOW")

        # Encrypt and forward allowed messages
        if allowed:
            try:
                raw_mavlink = bytes(msg.get_msgbuf())
                encrypted_data = encryptor.encrypt(raw_mavlink)

                sender.sendto(
                    encrypted_data,
                    (OUTPUT_ADDRESS, OUTPUT_PORT)
                )

                forwarded_count += 1

                if system_id == ATTACKER_SYSTEM_ID:
                    attacker_forwarded += 1

                audit_ok = write_audit(
                    event="PACKET_ENCRYPTED_AND_FORWARDED",
                    message_type=message_type,
                    system_id=system_id,
                    component_id=component_id,
                    decision="ALLOW",
                    details={
                        "encryption": "AES-256-GCM",
                        "original_size": len(raw_mavlink),
                        "encrypted_size": len(encrypted_data)
                    }
                )

                print("Encryption    : AES-256-GCM")
                print(f"MAVLink size  : {len(raw_mavlink)} bytes")
                print(f"Encrypted size: {len(encrypted_data)} bytes")
                print("Action        : ENCRYPT + FORWARD")

                if not audit_ok:
                    print("[WARNING] Forwarded packet was not audited")

            except Exception as exc:
                dropped_count += 1

                if system_id == ATTACKER_SYSTEM_ID:
                    attacker_dropped += 1

                print(f"[GATEWAY ERROR] {exc}")

                write_audit(
                    event="PACKET_PROCESSING_ERROR",
                    message_type=message_type,
                    system_id=system_id,
                    component_id=component_id,
                    decision="ERROR",
                    details={"error": str(exc)}
                )
        else:
            dropped_count += 1

            if system_id == ATTACKER_SYSTEM_ID:
                attacker_dropped += 1

            print("Encryption    : SKIPPED")
            print("Action        : DROP")

        # Periodic statistics
        now = time.monotonic()

        if now - summary_time >= 1.0:
            drop_rate = (
                dropped_count / received_count * 100
                if received_count else 0
            )

            print()
            print("=" * 70)
            print("                 GATEWAY STATISTICS")
            print("=" * 70)
            print(f"Total received : {received_count}")
            print(f"Total forwarded: {forwarded_count}")
            print(f"Total dropped  : {dropped_count}")
            print(f"Total drop rate: {drop_rate:.2f}%")
            print(f"Limiter allowed: {flood_protection.allowed}")
            print(f"Limiter dropped: {flood_protection.dropped}")
            print("-" * 70)
            print(f"Attacker ID       : {ATTACKER_SYSTEM_ID}")
            print(f"Attacker received : {attacker_received}")
            print(f"Attacker forwarded: {attacker_forwarded}")
            print(f"Attacker dropped  : {attacker_dropped}")
            print("=" * 70)

            summary_time = now

except KeyboardInterrupt:
    print("\n[*] Gateway stopped by user.")

finally:
    print("\n" + "=" * 60)
    print("             FINAL GATEWAY STATISTICS")
    print("=" * 60)
    print(f"Total received       : {received_count}")
    print(f"Total forwarded      : {forwarded_count}")
    print(f"Total dropped        : {dropped_count}")
    print(f"Flood limiter allowed: {flood_protection.allowed}")
    print(f"Flood limiter dropped: {flood_protection.dropped}")
    print("-" * 60)
    print(f"Attacker ID          : {ATTACKER_SYSTEM_ID}")
    print(f"Attacker received    : {attacker_received}")
    print(f"Attacker forwarded   : {attacker_forwarded}")
    print(f"Attacker dropped     : {attacker_dropped}")
    if attacker_received:
        rate = attacker_dropped / attacker_received * 100
        print(f"Attacker drop rate   : {rate:.2f}%")
    print("=" * 60)

    receiver.close()
    sender.close()
    print("[*] Gateway sockets closed.")
