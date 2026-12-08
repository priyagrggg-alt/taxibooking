"""
validation.py
-------------
Small functions that check what the user typed. Each one either returns a
clean value or raises ValidationError with a message we can show the user.
Both the text menu and the GUI use these, so the rules are only written once.
"""

import re
from datetime import datetime

import config


class ValidationError(Exception):
    """Raised when the user enters something that is not allowed."""


def require_text(value, field_name, max_length=255):
    value = (value or "").strip()
    if value == "":
        raise ValidationError(f"{field_name} cannot be empty.")
    if len(value) > max_length:
        raise ValidationError(f"{field_name} must be {max_length} characters or fewer.")
    return value


def validate_username(username):
    username = require_text(username, "Username", 50)
    if not re.fullmatch(r"[A-Za-z0-9_]{3,50}", username):
        raise ValidationError("Username must be at least 3 characters and only use "
                              "letters, numbers or _.")
    return username


def validate_password(password):
    if password is None or len(password) < 6:
        raise ValidationError("Password must be at least 6 characters long.")
    return password


def validate_email(email):
    email = require_text(email, "Email", 100)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError("Please enter a valid email address, e.g. name@gmail.com.")
    return email


def validate_phone(phone):
    phone = require_text(phone, "Phone number", 20)
    # Allow spaces and a leading +, but the rest must be digits
    digits = phone.replace(" ", "").lstrip("+")
    if not digits.isdigit() or not 10 <= len(digits) <= 15:
        raise ValidationError("Phone number must contain 10 to 15 digits.")
    return phone


def validate_code(value, field_name):
    """
    Used for a driver's licence number and vehicle registration: 4 to 20
    letters, numbers, spaces or dashes, e.g. '01-06-00012345' or 'BA 1 PA 2345'.
    """
    value = require_text(value, field_name, 20).upper()
    if not re.fullmatch(r"[A-Z0-9 -]{4,20}", value):
        raise ValidationError(f"{field_name} must be 4 to 20 letters, numbers, "
                              "spaces or dashes.")
    return value


def validate_pickup_datetime(date_text, time_text):
    """Turn 'YYYY-MM-DD' and 'HH:MM' into a datetime that is in the future."""
    date_text = (date_text or "").strip()
    time_text = (time_text or "").strip()
    try:
        pickup = datetime.strptime(date_text + " " + time_text,
                                   config.DATE_FORMAT + " " + config.TIME_FORMAT)
    except ValueError:
        raise ValidationError("Date must look like 2026-12-25 and time like 14:30.")

    if pickup <= datetime.now():
        raise ValidationError("The pickup date and time must be in the future.")
    return pickup


def validate_locations(pickup, dropoff):
    pickup = require_text(pickup, "Pickup location")
    dropoff = require_text(dropoff, "Drop-off location")
    if pickup.lower() == dropoff.lower():
        raise ValidationError("Pickup and drop-off locations cannot be the same.")
    return pickup, dropoff
