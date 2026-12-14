import hmac
import hashlib

# Shared secret between trusted sender and gateway
from security_config import SIGNING_KEY as SECRET_KEY


def create_tag(message):
    """
    Create an authentication tag for a message.
    """
    return hmac.new(
        SECRET_KEY,
        message.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_tag(message, tag):
    """
    Verify that the message has a valid authentication tag.
    """
    expected_tag = create_tag(message)

    return hmac.compare_digest(
        expected_tag,
        tag
    )
