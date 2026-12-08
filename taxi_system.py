"""
taxi_system.py
--------------
The "brain" of the program. TaxiSystem contains every action a user can do
(register, login, book, update, cancel, assign a driver, ...).

The text menu (cli.py) and the Tkinter GUI (gui.py) both call these same
methods, so the rules are written only once and both interfaces behave the same.
"""

import hashlib
import secrets
from datetime import datetime

import config
from database import Database
from models import User, Driver, Admin, Booking
from validation import (ValidationError, require_text, validate_username,
                        validate_password, validate_email, validate_phone,
                        validate_code, validate_pickup_datetime, validate_locations)


# ----------------------------------------------------------------------
# Password helpers - we never store the real password, only a salted hash
# ----------------------------------------------------------------------
def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(8)
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return salt + "$" + hashed


def check_password(password, stored_hash):
    salt = stored_hash.split("$")[0]
    return hash_password(password, salt) == stored_hash


# The SELECT used every time we load users. A user's shared details are in
# 'users'; the LEFT JOINs add the customer or driver details if there are any.
USER_SELECT = """
    SELECT u.*, c.address, d.licence_number, d.vehicle_reg
    FROM users u
    LEFT JOIN customers c ON c.customer_id = u.user_id
    LEFT JOIN drivers d   ON d.driver_id   = u.user_id
"""

# The SELECT used every time we load bookings. It adds the assigned driver
# (from driver_assignments, if there is one) and the customer's and driver's names.
BOOKING_SELECT = """
    SELECT b.*, a.driver_id, cu.name AS customer_name, du.name AS driver_name
    FROM bookings b
    JOIN users cu                  ON cu.user_id   = b.customer_id
    LEFT JOIN driver_assignments a ON a.booking_id = b.booking_id
    LEFT JOIN users du             ON du.user_id   = a.driver_id
"""


class TaxiSystem:
    def __init__(self, database=None):
        self.db = database or Database()
        self.create_default_accounts()

    def create_default_accounts(self):
        """Make sure there is always an admin (and some drivers) to log in with."""
        if self.db.fetch_one("SELECT user_id FROM users WHERE role = 'admin'") is None:
            a = config.DEFAULT_ADMIN
            with self.db.transaction():
                self._add_user("admin", a["username"], a["password"], a["name"],
                               a["phone"], a["email"])

        if self.db.fetch_one("SELECT user_id FROM users WHERE role = 'driver'") is None:
            for d in config.DEFAULT_DRIVERS:
                self.add_driver(d["username"], d["password"], d["name"], d["phone"],
                                d["email"], d["licence_number"], d["vehicle_reg"])

    # ==================================================================
    # Accounts
    # ==================================================================
    def _add_user(self, role, username, password, name, phone, email):
        """
        Shared code for creating any kind of user (pattern recognition:
        customers, drivers and admins all start with a row in 'users').
        Returns the new user_id. Callers run this inside a transaction and
        then add the role's own row (customers or drivers table).
        """
        username = validate_username(username)
        password = validate_password(password)
        name = require_text(name, "Name", 100)
        phone = validate_phone(phone)
        email = validate_email(email)

        if self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,)):
            raise ValidationError(f"The username '{username}' is already taken.")

        return self.db.execute(
            "INSERT INTO users (username, password_hash, role, name, phone, email) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (username, hash_password(password), role, name, phone, email),
        )

    def register_customer(self, username, password, name, address, phone, email):
        """
        Algorithm for registering a customer:
          1. check every field is valid
          2. save the shared details in 'users'
          3. save the address in 'customers' (same id)
        Steps 2 and 3 are one transaction: both are saved, or neither is.
        """
        address = require_text(address, "Address")
        with self.db.transaction():
            user_id = self._add_user("customer", username, password, name, phone, email)
            self.db.execute("INSERT INTO customers (customer_id, address) VALUES (%s, %s)",
                            (user_id, address))
        return self.get_user(user_id)

    def add_driver(self, username, password, name, phone, email, licence_number, vehicle_reg):
        """Only the admin screens call this. Same steps as register_customer."""
        licence_number = validate_code(licence_number, "Licence number")
        vehicle_reg = validate_code(vehicle_reg, "Vehicle registration")
        if self.db.fetch_one("SELECT driver_id FROM drivers WHERE licence_number = %s",
                             (licence_number,)):
            raise ValidationError(f"Licence number {licence_number} is already registered.")
        if self.db.fetch_one("SELECT driver_id FROM drivers WHERE vehicle_reg = %s",
                             (vehicle_reg,)):
            raise ValidationError(f"Vehicle {vehicle_reg} is already registered.")

        with self.db.transaction():
            user_id = self._add_user("driver", username, password, name, phone, email)
            self.db.execute(
                "INSERT INTO drivers (driver_id, licence_number, vehicle_reg) "
                "VALUES (%s, %s, %s)", (user_id, licence_number, vehicle_reg))
        return self.get_user(user_id)

    def login(self, username, password):
        """
        One login method for all three roles. It returns a Customer, Driver
        or Admin object, and the menu decides what to show from the role.
        """
        row = self.db.fetch_one(USER_SELECT + " WHERE u.username = %s",
                                ((username or "").strip(),))
        if row is None or not check_password(password or "", row["password_hash"]):
            raise ValidationError("Incorrect username or password.")
        return User.from_row(row)

    def get_user(self, user_id):
        row = self.db.fetch_one(USER_SELECT + " WHERE u.user_id = %s", (user_id,))
        if row is None:
            return None
        return User.from_row(row)

    def get_drivers(self):
        rows = self.db.fetch_all(USER_SELECT + " WHERE u.role = 'driver' ORDER BY u.name")
        return [User.from_row(r) for r in rows]

    def get_customers(self):
        rows = self.db.fetch_all(USER_SELECT + " WHERE u.role = 'customer' ORDER BY u.name")
        return [User.from_row(r) for r in rows]

    # ==================================================================
    # Bookings - loading
    # ==================================================================
    def _load_bookings(self, where="", params=()):
        sql = BOOKING_SELECT + " " + where + " ORDER BY b.pickup_datetime"
        return [Booking.from_row(r) for r in self.db.fetch_all(sql, params)]

    def get_booking(self, booking_id):
        bookings = self._load_bookings("WHERE b.booking_id = %s", (booking_id,))
        if bookings:
            return bookings[0]
        return None

    def get_customer_bookings(self, customer_id):
        return self._load_bookings("WHERE b.customer_id = %s", (customer_id,))

    def get_driver_trips(self, driver_id, upcoming_only=True):
        """Upcoming = assigned to this driver and not yet happened."""
        if upcoming_only:
            return self._load_bookings(
                "WHERE a.driver_id = %s AND b.status = 'Assigned' AND b.pickup_datetime >= %s",
                (driver_id, datetime.now()),
            )
        return self._load_bookings("WHERE a.driver_id = %s", (driver_id,))

    def get_all_bookings(self, status=None):
        if status:
            return self._load_bookings("WHERE b.status = %s", (status,))
        return self._load_bookings()

    # ==================================================================
    # Bookings - customer actions
    # ==================================================================
    def create_booking(self, customer_id, pickup, dropoff, date_text, time_text):
        """
        Algorithm for booking a trip:
          1. check the locations are filled in and different
          2. check the date/time is valid and in the future
          3. save the booking with status 'Pending' (waiting for a driver)
        """
        pickup, dropoff = validate_locations(pickup, dropoff)
        pickup_time = validate_pickup_datetime(date_text, time_text)

        booking_id = self.db.execute(
            "INSERT INTO bookings (customer_id, pickup_location, dropoff_location, "
            "pickup_datetime, status) VALUES (%s, %s, %s, %s, %s)",
            (customer_id, pickup, dropoff, pickup_time, Booking.PENDING),
        )
        return self.get_booking(booking_id)

    def _get_own_active_booking(self, customer_id, booking_id):
        """Find a booking that belongs to this customer and can still be changed."""
        booking = self.get_booking(booking_id)
        if booking is None or booking.customer_id != customer_id:
            raise ValidationError(f"You don't have a booking with ID {booking_id}.")
        if not booking.is_active():
            raise ValidationError(f"Booking {booking_id} is {booking.status} "
                                  "and can no longer be changed.")
        return booking

    def update_booking(self, customer_id, booking_id, pickup, dropoff, date_text, time_text):
        """
        Change the details of a booking. If a driver was already assigned and
        the new time clashes with another of their trips, the driver is removed
        so the admin can choose a new one. Returns a message for the user.
        """
        booking = self._get_own_active_booking(customer_id, booking_id)
        pickup, dropoff = validate_locations(pickup, dropoff)
        new_time = validate_pickup_datetime(date_text, time_text)

        remove_driver = False
        if booking.driver_id is not None:
            booking.pickup_datetime = new_time
            remove_driver = self.find_clash(booking.driver_id, booking) is not None

        with self.db.transaction():
            self.db.execute(
                "UPDATE bookings SET pickup_location = %s, dropoff_location = %s, "
                "pickup_datetime = %s WHERE booking_id = %s",
                (pickup, dropoff, new_time, booking_id),
            )
            if remove_driver:
                self.db.execute("DELETE FROM driver_assignments WHERE booking_id = %s",
                                (booking_id,))
                self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                                (Booking.PENDING, booking_id))

        if remove_driver:
            return ("Booking updated. Your driver is busy at the new time, so "
                    "an administrator will assign a new driver.")
        return "Booking updated."

    def cancel_booking(self, customer_id, booking_id):
        self._get_own_active_booking(customer_id, booking_id)
        self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                        (Booking.CANCELLED, booking_id))
        return True

    # ==================================================================
    # Driver actions
    # ==================================================================
    def complete_trip(self, driver_id, booking_id):
        booking = self.get_booking(booking_id)
        if booking is None or booking.driver_id != driver_id:
            raise ValidationError(f"Trip {booking_id} is not assigned to you.")
        if booking.status != Booking.ASSIGNED:
            raise ValidationError(f"Trip {booking_id} is {booking.status}.")
        self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                        (Booking.COMPLETED, booking_id))
        return True

    # ==================================================================
    # Admin actions
    # ==================================================================
    def find_clash(self, driver_id, booking):
        """
        Algorithm to stop double-booking a driver:
          1. get all the driver's trips that are still 'Assigned'
          2. skip the booking we are checking (it may already be one of them)
          3. if any of the others overlap in time, return that trip
          4. otherwise return None (the driver is free)
        """
        driver_trips = self._load_bookings(
            "WHERE a.driver_id = %s AND b.status = 'Assigned'", (driver_id,))
        for trip in driver_trips:
            if trip.booking_id == booking.booking_id:
                continue
            if trip.overlaps(booking):
                return trip
        return None

    def get_available_drivers(self, booking_id):
        """Drivers who are free at the time of this booking."""
        booking = self.get_booking(booking_id)
        if booking is None:
            return []
        return [d for d in self.get_drivers()
                if self.find_clash(d.user_id, booking) is None]

    def assign_driver(self, booking_id, driver_id, admin_id):
        """
        Algorithm for assigning a driver:
          1. check the person assigning really is an administrator
          2. check the booking exists, is still active and is in the future
          3. check the chosen user really is a driver
          4. check the driver has no other trip at an overlapping time
          5. save the assignment (driver, admin, time) and set status to 'Assigned'
        """
        if not isinstance(self.get_user(admin_id), Admin):
            raise ValidationError("Only an administrator can assign drivers.")

        booking = self.get_booking(booking_id)
        if booking is None:
            raise ValidationError(f"There is no booking with ID {booking_id}.")
        if not booking.is_active():
            raise ValidationError(f"Booking {booking_id} is {booking.status}.")
        if booking.pickup_datetime < datetime.now():
            raise ValidationError(f"Booking {booking_id} is in the past.")

        driver = self.get_user(driver_id)
        if not isinstance(driver, Driver):
            raise ValidationError(f"There is no driver with ID {driver_id}.")

        clash = self.find_clash(driver_id, booking)
        if clash is not None:
            raise ValidationError(
                f"{driver.name} already has trip #{clash.booking_id} at "
                f"{clash.time_text()} on {clash.date_text()}. Trips cannot overlap.")

        with self.db.transaction():
            # booking_id is UNIQUE in driver_assignments, so if the booking
            # already had a driver, that row is replaced instead of duplicated.
            self.db.execute(
                "INSERT INTO driver_assignments (booking_id, driver_id, assigned_by) "
                "VALUES (%s, %s, %s) "
                "ON DUPLICATE KEY UPDATE driver_id = VALUES(driver_id), "
                "assigned_by = VALUES(assigned_by), assigned_at = CURRENT_TIMESTAMP",
                (booking_id, driver_id, admin_id),
            )
            self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                            (Booking.ASSIGNED, booking_id))
        return driver

    def get_assignment(self, booking_id):
        """Who assigned the driver to this booking and when (or None)."""
        return self.db.fetch_one(
            "SELECT a.*, u.name AS admin_name FROM driver_assignments a "
            "JOIN users u ON u.user_id = a.assigned_by WHERE a.booking_id = %s",
            (booking_id,))

    def close(self):
        self.db.close()
