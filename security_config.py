
import os
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent

SECRETS_DIR = Path(
    os.getenv("UAV_SECRETS_DIR", str(BASE_DIR / ".secrets"))
)


# Secure key loading
def load_key(filename):
    path = SECRETS_DIR / filename

    if not path.is_file():
        raise RuntimeError(f"Missing key file: {path}")

    if path.stat().st_mode & 0o077:
        raise RuntimeError(
            f"Insecure key permissions: {path}"
        )

    key = path.read_bytes()

    if len(key) != 32:
        raise ValueError(
            f"{filename} must contain exactly 32 bytes"
        )

    return key


SIGNING_KEY = load_key("signing.key")
ENCRYPTION_KEY = load_key("encryption.key")


# Network port validation
def get_port(name, default):
    port = int(os.getenv(name, str(default)))

    if not 1 <= port <= 65535:
        raise ValueError(f"Invalid port: {name}")

    return port


# Gateway configuration
GATEWAY_HOST = os.getenv(
    "UAV_GATEWAY_HOST", "127.0.0.1"
)

INPUT_PORT = get_port("UAV_INPUT_PORT", 14551)


# Encrypted receiver configuration
RECEIVER_HOST = os.getenv(
    "UAV_RECEIVER_HOST", "127.0.0.1"
)

RECEIVER_BIND_HOST = os.getenv(
    "UAV_RECEIVER_BIND_HOST", "127.0.0.1"
)

OUTPUT_PORT = get_port("UAV_OUTPUT_PORT", 14552)


# Dashboard telemetry feed
DASHBOARD_FEED_HOST = os.getenv(
    "UAV_DASHBOARD_FEED_HOST", "127.0.0.1"
)

DASHBOARD_FEED_PORT = get_port(
    "UAV_DASHBOARD_FEED_PORT", 14553
)


# Flask configuration
FLASK_HOST = os.getenv(
    "UAV_FLASK_HOST", "0.0.0.0"
)

FLASK_PORT = get_port("UAV_FLASK_PORT", 5000)


# Telemetry freshness
STALE_TIMEOUT = int(
    os.getenv("UAV_STALE_TIMEOUT", "5")
)

DISCONNECT_TIMEOUT = int(
    os.getenv("UAV_DISCONNECT_TIMEOUT", "15")
)

if not 0 < STALE_TIMEOUT < DISCONNECT_TIMEOUT:
    raise ValueError("Invalid telemetry timeouts")


# MAVLink signing
LINK_ID = int(os.getenv("UAV_LINK_ID", "1"))

if not 0 <= LINK_ID <= 255:
    raise ValueError("Invalid MAVLink link ID")


# Dedicated testing ports
NATIVE_SIGNING_TEST_PORT = get_port(
    "UAV_NATIVE_SIGNING_TEST_PORT", 14601
)

CUSTOM_SIGNING_TEST_PORT = get_port(
    "UAV_CUSTOM_SIGNING_TEST_PORT", 14602
)

ENCRYPTION_TEST_PORT = get_port(
    "UAV_ENCRYPTION_TEST_PORT", 14603
)


# Persistent MAVLink replay protection
REPLAY_DB_PATH = Path(
    os.getenv(
        "UAV_REPLAY_DB_PATH",
        str(BASE_DIR / ".secrets" / "replay_state.db")
    )
)


# Independent encrypted receiver replay protection
RECEIVER_REPLAY_DB_PATH = Path(
    os.getenv(
        "UAV_RECEIVER_REPLAY_DB_PATH",
        str(SECRETS_DIR / "receiver_replay_state.db")
    )
)

if RECEIVER_REPLAY_DB_PATH.resolve() == REPLAY_DB_PATH.resolve():
    raise ValueError("Gateway and receiver replay databases must be separate")
