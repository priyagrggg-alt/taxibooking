# Functions that check what the user typed before it is saved.

from datetime import datetime

import config


class ValidationError(Exception):
    pass


def check_text(value, field_name, max_length=255):
    if value is None:
        value = ""
    value = value.strip()
    if value == "":
        raise ValidationError(f"{field_name} cannot be empty.")
    if len(value) > max_length:
        raise ValidationError(f"{field_name} must be {max_length} characters or fewer.")
    return value


def check_username(username):
    username = check_text(username, "Username", 50)
    if len(username) < 3 or not username.replace("_", "").isalnum():
        raise ValidationError("Username must be at least 3 characters and only use "
                              "letters, numbers or _.")
    return username


def check_password(password):
    if password is None or len(password) < 6:
        raise ValidationError("Password must be at least 6 characters long.")
    return password


def check_email(email):
    email = check_text(email, "Email", 100)
    parts = email.split("@")
    if len(parts) != 2 or parts[0] == "" or "." not in parts[1] or " " in email:
        raise ValidationError("Please enter a valid email address, e.g. name@gmail.com.")
    return email


def check_phone(phone):
    phone = check_text(phone, "Phone number", 20)
    digits = phone.replace(" ", "").replace("+", "")
    if not digits.isdigit() or len(digits) < 10 or len(digits) > 15:
        raise ValidationError("Phone number must contain 10 to 15 digits.")
    return phone


# Used for licence numbers and vehicle numbers like 'BA 1 PA 2345'
def check_code(value, field_name):
    value = check_text(value, field_name, 20).upper()
    letters_only = value.replace(" ", "").replace("-", "")
    if len(value) < 4 or not letters_only.isalnum():
        raise ValidationError(f"{field_name} must be 4 to 20 letters, numbers, "
                              "spaces or dashes.")
    return value


def check_pickup_time(date_text, time_text):
    if date_text is None or time_text is None:
        raise ValidationError("Date must look like 2026-12-25 and time like 14:30.")
    text = date_text.strip() + " " + time_text.strip()
    try:
        pickup = datetime.strptime(text, config.DATE_FORMAT + " " + config.TIME_FORMAT)
    except ValueError:
        raise ValidationError("Date must look like 2026-12-25 and time like 14:30.")

    if pickup <= datetime.now():
        raise ValidationError("The pickup date and time must be in the future.")
    return pickup


def check_locations(pickup, dropoff):
    pickup = check_text(pickup, "Pickup location")
    dropoff = check_text(dropoff, "Drop-off location")
    if pickup.lower() == dropoff.lower():
        raise ValidationError("Pickup and drop-off locations cannot be the same.")
    return pickup, dropoff
