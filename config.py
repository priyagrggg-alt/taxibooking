"""
config.py
---------
All the settings for the Taxi Booking System live here so they are easy to change.
Edit DB_USER / DB_PASSWORD to match your own MySQL installation.
"""

import os

# MySQL connection settings (environment variables can override these)
DB_HOST = os.environ.get("TAXI_DB_HOST", "localhost")
DB_PORT = int(os.environ.get("TAXI_DB_PORT", "3306"))
DB_USER = os.environ.get("TAXI_DB_USER", "root")
DB_PASSWORD = os.environ.get("TAXI_DB_PASSWORD", "")
DB_NAME = os.environ.get("TAXI_DB_NAME", "taxi_booking")

# How long we assume every trip takes. Used to stop a driver
# being given two trips at the same time.
TRIP_DURATION_MINUTES = 60

# Date and time formats the user must type in
DATE_FORMAT = "%Y-%m-%d"   # e.g. 2026-12-25
TIME_FORMAT = "%H:%M"      # e.g. 14:30

# Default accounts created the first time the system runs
DEFAULT_ADMIN = {
    "username": "admin",
    "password": "admin123",
    "name": "System Administrator",
    "phone": "9800000000",
    "email": "admin@nepaltaxi.com.np",
}

DEFAULT_DRIVERS = [
    {"username": "driver1", "password": "driver123", "name": "Ram Bahadur Thapa",
     "phone": "9851111111", "email": "ram@nepaltaxi.com.np",
     "licence_number": "01-06-00012345", "vehicle_reg": "BA 1 PA 2345"},
    {"username": "driver2", "password": "driver123", "name": "Sita Gurung",
     "phone": "9862222222", "email": "sita@nepaltaxi.com.np",
     "licence_number": "03-01-00067890", "vehicle_reg": "GA 2 PA 6789"},
]
