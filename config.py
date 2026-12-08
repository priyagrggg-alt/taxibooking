# Settings for the Taxi Booking System. Change DB_PASSWORD if your MySQL has one.

DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "taxi_booking"

# Every trip is taken to last 60 minutes when checking if a driver is free
TRIP_DURATION_MINUTES = 60

DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"

# Accounts made the first time the program runs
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
