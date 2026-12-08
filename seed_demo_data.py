"""
seed_demo_data.py
-----------------
Adds a few example customers and bookings so there is something to show
when demonstrating the system. Safe to run more than once: it skips any
customer that already exists.

Run with:  python seed_demo_data.py
"""

from datetime import datetime, timedelta

import config
from taxi_system import TaxiSystem
from validation import ValidationError

DEMO_CUSTOMERS = [
    ("anisha", "anisha123", "Anisha Shrestha", "Baneshwor-10, Kathmandu", "9841234567", "anisha@gmail.com"),
    ("bikash", "bikash123", "Bikash Tamang", "Lakeside-6, Pokhara", "9801234567", "bikash@gmail.com"),
]

# (username, pickup, drop-off, days from today, time)
DEMO_BOOKINGS = [
    ("anisha", "Tribhuvan International Airport", "Thamel", 1, "10:00"),
    ("anisha", "New Road", "Bhaktapur Durbar Square", 2, "14:30"),
    ("bikash", "Patan Durbar Square", "Tribhuvan International Airport", 1, "10:30"),
]


def main():
    system = TaxiSystem()
    customers = {}

    for username, password, name, address, phone, email in DEMO_CUSTOMERS:
        try:
            customers[username] = system.register_customer(
                username, password, name, address, phone, email)
            print("Added customer:", username, "/", password)
        except ValidationError:
            print("Customer already exists, skipping:", username)

    for username, pickup, dropoff, days, time_text in DEMO_BOOKINGS:
        if username not in customers:
            continue   # customer existed already, so their bookings did too
        date_text = (datetime.now() + timedelta(days=days)).strftime(config.DATE_FORMAT)
        booking = system.create_booking(customers[username].user_id, pickup, dropoff,
                                        date_text, time_text)
        print("Added booking:", booking)

    system.close()
    print("Done. Log in as admin / admin123 to assign drivers.")


if __name__ == "__main__":
    main()
