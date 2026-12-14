import secrets

from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password


def generate_otp():
    return str(secrets.randbelow(900000) + 100000)


def issue_otp(visitor):

    now = timezone.now()

    # Prevent repeated OTP requests within 60 seconds
    if visitor.otp_last_sent_at:
        elapsed = (now - visitor.otp_last_sent_at).total_seconds()

        if elapsed < 60:
            remaining = int(60 - elapsed) + 1
            return False, remaining

    # Generate OTP
    otp = "123456"

    # Store hashed OTP
    visitor.otp_hash = make_password(otp)

    # OTP expires after 5 minutes
    visitor.otp_expires_at = now + timedelta(minutes=5)

    visitor.otp_attempts = 0
    visitor.otp_last_sent_at = now
    visitor.mobile_verified = False

    visitor.save()

    return True, otp


def verify_visitor_otp(visitor, entered_otp):

    now = timezone.now()

    if visitor.mobile_verified:
        return "already_verified"

    if not visitor.otp_hash or not visitor.otp_expires_at:
        return "not_requested"

    if now >= visitor.otp_expires_at:
        visitor.otp_hash = None
        visitor.otp_expires_at = None
        visitor.save()
        return "expired"

    if visitor.otp_attempts >= 5:
        return "locked"

    if not check_password(entered_otp, visitor.otp_hash):

        visitor.otp_attempts += 1

        if visitor.otp_attempts >= 5:
            visitor.otp_hash = None
            visitor.otp_expires_at = None
            visitor.save()
            return "locked"

        visitor.save()
        return "incorrect"

    # Successful verification
    visitor.mobile_verified = True
    visitor.otp_hash = None
    visitor.otp_expires_at = None
    visitor.otp_attempts = 0

    visitor.save()

    return "verified"