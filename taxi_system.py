# All the main actions of the system. Both cli.py and gui.py use this class.

import hashlib
from datetime import datetime

import config
from database import Database, DatabaseError
from models import Driver, Admin, Booking, make_user, make_booking
from validation import (ValidationError, check_text, check_username, check_password,
                        check_email, check_phone, check_code, check_pickup_time,
                        check_locations)


# We only save the hash of a password, never the real password
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# Gets a user with their customer or driver details joined on
USER_SQL = """
SELECT u.*, c.address, d.licence_number, d.vehicle_reg
FROM users u
LEFT JOIN customers c ON c.customer_id = u.user_id
LEFT JOIN drivers d ON d.driver_id = u.user_id
"""

# Gets a booking with the customer name and the driver (if one is assigned)
BOOKING_SQL = """
SELECT b.*, a.driver_id, cu.name AS customer_name, du.name AS driver_name
FROM bookings b
JOIN users cu ON cu.user_id = b.customer_id
LEFT JOIN driver_assignments a ON a.booking_id = b.booking_id
LEFT JOIN users du ON du.user_id = a.driver_id
"""


class TaxiSystem:
    def __init__(self, database=None):
        if database is None:
            database = Database()
        self.db = database
        self.create_default_accounts()

    # Makes sure there is an admin and some drivers to log in with
    def create_default_accounts(self):
        admin = self.db.fetch_one("SELECT user_id FROM users WHERE role = 'admin'")
        if admin is None:
            a = config.DEFAULT_ADMIN
            self.add_user("admin", a["username"], a["password"], a["name"], a["phone"], a["email"])

        driver = self.db.fetch_one("SELECT user_id FROM users WHERE role = 'driver'")
        if driver is None:
            for d in config.DEFAULT_DRIVERS:
                self.add_driver(d["username"], d["password"], d["name"], d["phone"],
                                d["email"], d["licence_number"], d["vehicle_reg"])

    # Saves a row in the users table and gives back the new user_id
    def add_user(self, role, username, password, name, phone, email):
        username = check_username(username)
        password = check_password(password)
        name = check_text(name, "Name", 100)
        phone = check_phone(phone)
        email = check_email(email)

        old = self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,))
        if old is not None:
            raise ValidationError(f"The username '{username}' is already taken.")

        sql = ("INSERT INTO users (username, password_hash, role, name, phone, email) "
               "VALUES (%s, %s, %s, %s, %s, %s)")
        return self.db.execute(sql, (username, hash_password(password), role, name, phone, email))

    def register_customer(self, username, password, name, address, phone, email):
        address = check_text(address, "Address")

        # users and customers are saved together, or not at all
        self.db.begin()
        try:
            user_id = self.add_user("customer", username, password, name, phone, email)
            self.db.execute("INSERT INTO customers (customer_id, address) VALUES (%s, %s)",
                            (user_id, address))
            self.db.commit()
        except (ValidationError, DatabaseError):
            self.db.rollback()
            raise
        return self.get_user(user_id)

    def add_driver(self, username, password, name, phone, email, licence_number, vehicle_reg):
        licence_number = check_code(licence_number, "Licence number")
        vehicle_reg = check_code(vehicle_reg, "Vehicle registration")

        old = self.db.fetch_one("SELECT driver_id FROM drivers WHERE licence_number = %s",
                                (licence_number,))
        if old is not None:
            raise ValidationError(f"Licence number {licence_number} is already registered.")
        old = self.db.fetch_one("SELECT driver_id FROM drivers WHERE vehicle_reg = %s",
                                (vehicle_reg,))
        if old is not None:
            raise ValidationError(f"Vehicle {vehicle_reg} is already registered.")

        self.db.begin()
        try:
            user_id = self.add_user("driver", username, password, name, phone, email)
            self.db.execute("INSERT INTO drivers (driver_id, licence_number, vehicle_reg) "
                            "VALUES (%s, %s, %s)", (user_id, licence_number, vehicle_reg))
            self.db.commit()
        except (ValidationError, DatabaseError):
            self.db.rollback()
            raise
        return self.get_user(user_id)

    # One login for everyone. The role decides which menu opens.
    def login(self, username, password):
        if username is None:
            username = ""
        if password is None:
            password = ""
        row = self.db.fetch_one(USER_SQL + " WHERE u.username = %s", (username.strip(),))
        if row is None or row["password_hash"] != hash_password(password):
            raise ValidationError("Incorrect username or password.")
        return make_user(row)

    def get_user(self, user_id):
        row = self.db.fetch_one(USER_SQL + " WHERE u.user_id = %s", (user_id,))
        if row is None:
            return None
        return make_user(row)

    def get_users_by_role(self, role):
        rows = self.db.fetch_all(USER_SQL + " WHERE u.role = %s ORDER BY u.name", (role,))
        users = []
        for row in rows:
            users.append(make_user(row))
        return users

    def get_drivers(self):
        return self.get_users_by_role("driver")

    def get_customers(self):
        return self.get_users_by_role("customer")

    # Loads bookings using BOOKING_SQL plus an optional WHERE part
    def load_bookings(self, where, values):
        sql = BOOKING_SQL + " " + where + " ORDER BY b.pickup_datetime"
        bookings = []
        for row in self.db.fetch_all(sql, values):
            bookings.append(make_booking(row))
        return bookings

    def get_booking(self, booking_id):
        bookings = self.load_bookings("WHERE b.booking_id = %s", (booking_id,))
        if len(bookings) == 0:
            return None
        return bookings[0]

    def get_customer_bookings(self, customer_id):
        return self.load_bookings("WHERE b.customer_id = %s", (customer_id,))

    def get_driver_trips(self, driver_id, upcoming_only=True):
        if upcoming_only:
            return self.load_bookings("WHERE a.driver_id = %s AND b.status = 'Assigned' "
                                      "AND b.pickup_datetime >= %s", (driver_id, datetime.now()))
        return self.load_bookings("WHERE a.driver_id = %s", (driver_id,))

    def get_all_bookings(self, status=None):
        if status is None:
            return self.load_bookings("", ())
        return self.load_bookings("WHERE b.status = %s", (status,))

    def create_booking(self, customer_id, pickup, dropoff, date_text, time_text):
        pickup, dropoff = check_locations(pickup, dropoff)
        pickup_time = check_pickup_time(date_text, time_text)

        sql = ("INSERT INTO bookings (customer_id, pickup_location, dropoff_location, "
               "pickup_datetime, status) VALUES (%s, %s, %s, %s, %s)")
        booking_id = self.db.execute(sql, (customer_id, pickup, dropoff, pickup_time,
                                           Booking.PENDING))
        return self.get_booking(booking_id)

    # Finds a booking of this customer that can still be changed
    def get_active_booking(self, customer_id, booking_id):
        booking = self.get_booking(booking_id)
        if booking is None or booking.customer_id != customer_id:
            raise ValidationError(f"You don't have a booking with ID {booking_id}.")
        if not booking.is_active():
            raise ValidationError(f"Booking {booking_id} is {booking.status} "
                                  "and can no longer be changed.")
        return booking

    def update_booking(self, customer_id, booking_id, pickup, dropoff, date_text, time_text):
        booking = self.get_active_booking(customer_id, booking_id)
        pickup, dropoff = check_locations(pickup, dropoff)
        new_time = check_pickup_time(date_text, time_text)

        # If the driver is busy at the new time, the driver is taken off
        remove_driver = False
        if booking.driver_id is not None:
            booking.pickup_datetime = new_time
            if self.find_clash(booking.driver_id, booking) is not None:
                remove_driver = True

        self.db.begin()
        try:
            self.db.execute("UPDATE bookings SET pickup_location = %s, dropoff_location = %s, "
                            "pickup_datetime = %s WHERE booking_id = %s",
                            (pickup, dropoff, new_time, booking_id))
            if remove_driver:
                self.db.execute("DELETE FROM driver_assignments WHERE booking_id = %s",
                                (booking_id,))
                self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                                (Booking.PENDING, booking_id))
            self.db.commit()
        except DatabaseError:
            self.db.rollback()
            raise

        if remove_driver:
            return ("Booking updated. Your driver is busy at the new time, so "
                    "an administrator will assign a new driver.")
        return "Booking updated."

    def cancel_booking(self, customer_id, booking_id):
        self.get_active_booking(customer_id, booking_id)
        self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                        (Booking.CANCELLED, booking_id))
        return True

    def complete_trip(self, driver_id, booking_id):
        booking = self.get_booking(booking_id)
        if booking is None or booking.driver_id != driver_id:
            raise ValidationError(f"Trip {booking_id} is not assigned to you.")
        if booking.status != Booking.ASSIGNED:
            raise ValidationError(f"Trip {booking_id} is {booking.status}.")
        self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                        (Booking.COMPLETED, booking_id))
        return True

    # Gives back the driver's trip that overlaps with this booking, or None
    def find_clash(self, driver_id, booking):
        trips = self.load_bookings("WHERE a.driver_id = %s AND b.status = 'Assigned'",
                                   (driver_id,))
        for trip in trips:
            if trip.booking_id == booking.booking_id:
                continue
            if trip.overlaps(booking):
                return trip
        return None

    # Drivers who are free at the time of this booking
    def get_available_drivers(self, booking_id):
        booking = self.get_booking(booking_id)
        if booking is None:
            return []
        free_drivers = []
        for driver in self.get_drivers():
            if self.find_clash(driver.user_id, booking) is None:
                free_drivers.append(driver)
        return free_drivers

    def assign_driver(self, booking_id, driver_id, admin_id):
        admin = self.get_user(admin_id)
        if not isinstance(admin, Admin):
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
            raise ValidationError(f"{driver.name} already has trip #{clash.booking_id} at "
                                  f"{clash.time_text()} on {clash.date_text()}. "
                                  "Trips cannot overlap.")

        # Remove the old driver first (if any) and then save the new one
        self.db.begin()
        try:
            self.db.execute("DELETE FROM driver_assignments WHERE booking_id = %s", (booking_id,))
            self.db.execute("INSERT INTO driver_assignments (booking_id, driver_id, assigned_by) "
                            "VALUES (%s, %s, %s)", (booking_id, driver_id, admin_id))
            self.db.execute("UPDATE bookings SET status = %s WHERE booking_id = %s",
                            (Booking.ASSIGNED, booking_id))
            self.db.commit()
        except DatabaseError:
            self.db.rollback()
            raise
        return driver

    # Shows which admin assigned the driver and when
    def get_assignment(self, booking_id):
        sql = ("SELECT a.*, u.name AS admin_name FROM driver_assignments a "
               "JOIN users u ON u.user_id = a.assigned_by WHERE a.booking_id = %s")
        return self.db.fetch_one(sql, (booking_id,))

    def close(self):
        self.db.close()
