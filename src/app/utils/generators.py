import secrets
import string

_ALPHANUM = string.ascii_uppercase + string.digits


def generate_otp(length: int = 6) -> str:
    """Generate a cryptographically secure numeric OTP."""
    if length <= 0:
        raise ValueError("OTP length must be positive.")
    return "".join(secrets.choice(string.digits) for _ in range(length))


def generate_code(prefix: str = "SKU", length: int = 6) -> str:
    """Generate a readable prefixed code such as SKU-A4K91Z."""
    if length <= 0:
        raise ValueError("Code length must be positive.")
    suffix = "".join(secrets.choice(_ALPHANUM) for _ in range(length))
    return f"{prefix.upper()}-{suffix}"


def generate_referral_id(length: int = 8) -> str:
    """Generate a short uppercase referral code such as REF-9F3A2B1C."""
    return generate_code(prefix="REF", length=length)
