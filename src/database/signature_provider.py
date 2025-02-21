import hashlib
import hmac


SECRET_KEY = (
    b"gabgabgabagabgabagbagbagbagbag"  # Secret key for HMAC, should be stored securely
)


def generate_hmac(message: str) -> str:
    """Generate HMAC for a given message."""
    return hmac.new(SECRET_KEY, message.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_hmac(message: str, received_hmac: str) -> bool:
    """Verify if the received HMAC was generated with the same secret key."""
    expected_hmac = generate_hmac(message)
    return hmac.compare_digest(expected_hmac, received_hmac)
