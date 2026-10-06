import time


class FloodProtection:
    def __init__(self, max_packets_per_second=200):
        self.max_packets_per_second = max_packets_per_second
        self.window_start = time.monotonic()
        self.packet_count = 0
        self.allowed = 0
        self.dropped = 0

    def allow_packet(self):
        now = time.monotonic()

        # Start a new one-second window
        if now - self.window_start >= 1.0:
            self.window_start = now
            self.packet_count = 0

        if self.packet_count < self.max_packets_per_second:
            self.packet_count += 1
            self.allowed += 1
            return True

        self.dropped += 1
        return False


if __name__ == "__main__":
    protection = FloodProtection(
        max_packets_per_second=200
    )

    print("=" * 60)
    print("           FLOOD PROTECTION MODULE")
    print("=" * 60)
    print("Rate limit : 200 packets/second")
    print("Status     : ACTIVE")
    print("=" * 60)
